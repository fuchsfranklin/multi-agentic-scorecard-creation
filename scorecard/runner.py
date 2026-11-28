"""Run approaches over trials and repeats, saving every raw output so evaluation can be redone offline."""
from __future__ import annotations

import datetime as dt
import json
import platform
import subprocess
import traceback
from pathlib import Path

from . import config, approaches, evidence, prompts, __version__
from .llm import Ledger, OpenRouter, MockLLM, BudgetExceeded, fetch_models
from .trials import get_trials


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.ROOT, capture_output=True,
                              text=True, timeout=10).stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def estimate_cost(trial_ids, approach_names, repeats, model_info) -> float:
    """Rough upper bound from prompt sizes and list prices; reasoning tokens make the real figure vary."""
    total = 0.0
    for t in get_trials(trial_ids):
        ctx = evidence.as_context(evidence.load(t.id))
        sizes = {"closed_book": 1500, "rag": 6000 * 3, "full_context": len(ctx) / 4 + 1500}
        sizes["multi_agent"] = sizes["full_context"]
        for ap in approach_names:
            steps = [(config.EXTRACTOR_MODEL, sizes[ap])]
            if ap == "multi_agent":
                steps.append((config.REVIEWER_MODEL, sizes[ap] + 2000))
            for model, prompt_tok in steps:
                p = model_info.get(model, {}).get("pricing", {})
                total += repeats * (prompt_tok * float(p.get("prompt", 0)) + 4000 * float(p.get("completion", 0)))
    return total


def run(trial_ids=None, approach_names=None, repeats=None, mock=False, out_dir: Path | None = None) -> Path:
    trials = get_trials(trial_ids)
    approach_names = approach_names or approaches.APPROACHES
    repeats = repeats or config.REPEATS
    for t in trials:  # fail before creating anything if evidence is missing
        evidence.path_for(t.id).exists() or evidence.load(t.id)
    ledger = Ledger(config.MAX_SPEND_USD)
    model_info = {} if mock else fetch_models()
    llm = MockLLM(ledger) if mock else OpenRouter(ledger, model_info)

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = out_dir or (config.RUNS_DIR / f"{stamp}{'_mock' if mock else ''}")
    (run_dir / "outputs").mkdir(parents=True, exist_ok=True)
    manifest = {
        "started": dt.datetime.now().isoformat(timespec="seconds"), "package_version": __version__,
        "git_commit": _git_commit(), "python": platform.python_version(), "mock": mock,
        "extractor_model": config.EXTRACTOR_MODEL, "reviewer_model": config.REVIEWER_MODEL,
        "reasoning_effort": config.REASONING_EFFORT, "embedding_model": config.EMBEDDING_MODEL,
        "repeats": repeats, "trials": [t.id for t in trials], "approaches": approach_names,
        "max_spend_usd": config.MAX_SPEND_USD, "rag_queries": prompts.RAG_QUERIES,
        "evidence": {t.id: evidence.save_hash(t.id) for t in trials},
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    stopped = None
    for t in trials:
        docs = evidence.load(t.id)
        index = None
        if "rag" in approach_names:
            from .retrieval import Index
            index = Index(docs)
        try:
            for ap in approach_names:
                for rep in range(repeats):
                    out_file = run_dir / "outputs" / f"{t.id}__{ap}__r{rep}.json"
                    rec = {"trial": t.id, "approach": ap, "repeat": rep, "seed": 1000 + rep}
                    try:
                        rec.update(approaches.run(ap, t, docs, llm, seed=1000 + rep, rag_index=index))
                    except BudgetExceeded as e:
                        stopped = str(e)
                        break
                    except Exception as e:  # keep going; a failed call is a result too
                        rec["error"] = f"{type(e).__name__}: {e}"
                        rec["traceback"] = traceback.format_exc(limit=4)
                    out_file.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
                    status = "ERROR " + rec["error"][:80] if "error" in rec else "ok"
                    print(f"  {t.id:24s} {ap:13s} r{rep}  {status}   spent ${ledger.spent:.4f}")
                if stopped:
                    break
        finally:
            if index:
                index.close()
        if stopped:
            break

    manifest.update(finished=dt.datetime.now().isoformat(timespec="seconds"), llm_calls=ledger.calls,
                    spent_usd=round(ledger.spent, 4), stopped_early=stopped)
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    if stopped:
        print(f"\nStopped early: {stopped}")
    return run_dir
