"""Compare run outputs with the published scorecards. Deterministic; no LLM judge.

A model grading model output tends to favour text like its own (Zheng et al. 2023; Panickssery
et al. 2024), and every field here has a right answer, so plain comparison is the better test.
With four trials, a single accuracy percentage hides almost everything, so the report shows
per-trial errors, their spread over repeats, and which ingredient caused each miss.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from . import asco, gold as gold_mod, schema
from .evidence import load as load_evidence

GOLD = gold_mod.GOLD


def score_extraction(ex: dict, setting: str) -> asco.Scorecard:
    return asco.score(setting, **schema.to_inputs(ex))


def quotes_found(ex: dict, trial_id: str) -> tuple[int, int]:
    """How many non-empty quotes appear verbatim (whitespace-normalised) in the evidence pool."""
    try:
        pool = " ".join(" ".join(d.text.split()) for d in load_evidence(trial_id)).lower()
    except FileNotFoundError:
        return 0, 0
    qs = [ex["efficacy"]["quote"]] + [ex["bonus"][k] for k in ("tail_quote", "palliation_quote", "qol_quote",
                                                               "tfi_quote")]
    qs = [" ".join(q.replace("\u00b7", ".").split()).lower() for q in qs if q and q.strip()]
    return sum(q in pool for q in qs), len(qs)


def compare(sc: asco.Scorecard, ex: dict, g: dict) -> dict:
    eff = ex["efficacy"]
    b = ex["bonus"]
    adv = g["setting"] == asco.ADVANCED
    return {
        "nhb": sc.net_health_benefit,
        "nhb_error": round(sc.net_health_benefit - g["net_health_benefit"], 1),
        "measure_ok": eff["measure"] == g["measure"],
        "hr": eff["hazard_ratio"],
        "hr_ok": eff["hazard_ratio"] is not None and abs(eff["hazard_ratio"] - g["hazard_ratio"]) < 0.005,
        "cb_error": round(sc.clinical_benefit - g["clinical_benefit"], 1),
        "tox_error": round(sc.toxicity - g["toxicity"], 1),
        "bonus_error": round(sc.total_bonus - g["total_bonus"], 1),
        "tail_ok": bool(b["tail_of_curve"]) == g["tail_of_curve"],
        "palliation_ok": (not adv) or bool(b["palliation"]) == g["palliation"],
        "qol_ok": (not adv) or bool(b["qol"]) == g["qol"],
    }


def load_runs(run_dir: Path) -> list[dict]:
    rows = []
    for f in sorted((run_dir / "outputs").glob("*.json")):
        rows.append(json.loads(f.read_text(encoding="utf-8")))
    if not rows:
        raise SystemExit(f"No outputs in {run_dir / 'outputs'}. Nothing to evaluate.")
    return rows


def evaluate(run_dir: Path) -> dict:
    rows = load_runs(run_dir)
    per = []
    for r in rows:
        g = GOLD[r["trial"]]
        if r.get("error"):
            per.append({"trial": r["trial"], "approach": r["approach"], "repeat": r["repeat"], "error": r["error"]})
            continue
        sc = score_extraction(r["extraction"], g["setting"])
        found, total = quotes_found(r["extraction"], r["trial"])
        per.append({"trial": r["trial"], "approach": r["approach"], "repeat": r["repeat"],
                    "cost_usd": sum(c["cost_usd"] for c in r["calls"]),
                    "quotes_found": found, "quotes_total": total, **compare(sc, r["extraction"], g)})
    return {"rows": per, "summary": summarise(per)}


def summarise(per: list[dict]) -> dict:
    out = {}
    for ap in sorted({p["approach"] for p in per}):
        mine = [p for p in per if p["approach"] == ap]
        ok = [p for p in mine if "error" not in p]
        by_trial = {}
        for t in sorted({p["trial"] for p in ok}):
            errs = [p["nhb_error"] for p in ok if p["trial"] == t]
            by_trial[t] = {"mean_error": round(statistics.mean(errs), 1),
                           "spread": round(max(errs) - min(errs), 1), "n": len(errs)}
        abs_err = [abs(p["nhb_error"]) for p in ok]
        out[ap] = {
            "runs": len(mine), "failed": len(mine) - len(ok),
            "nhb_mae": round(statistics.mean(abs_err), 1) if abs_err else None,
            "within_5": sum(e <= 5 for e in abs_err), "within_10": sum(e <= 10 for e in abs_err),
            "hr_correct": sum(p["hr_ok"] for p in ok), "measure_correct": sum(p["measure_ok"] for p in ok),
            "bonus_flags_correct": sum(p["tail_ok"] and p["palliation_ok"] and p["qol_ok"] for p in ok),
            "quotes_verbatim": f"{sum(p['quotes_found'] for p in ok)}/{sum(p['quotes_total'] for p in ok)}",
            "cost_usd": round(sum(p.get("cost_usd", 0) for p in ok), 4),
            "by_trial": by_trial,
        }
    return out
