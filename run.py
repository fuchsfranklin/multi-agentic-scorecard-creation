#!/usr/bin/env python3
"""Command-line entry point.

    python run.py check                 # environment, data sources, model ids, key (free)
    python run.py evidence              # build the frozen evidence pools (free, about a minute)
    python run.py prompts               # write every prompt to prompts_preview/ for reading (free)
    python run.py run --mock            # whole pipeline with a fake model (free)
    python run.py run                   # the real run; stops at MAX_SPEND_USD
    python run.py evaluate runs/<dir>   # re-score a saved run (free)
    python run.py all                   # check, build evidence if missing, run, evaluate
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scorecard import config, evidence, prompts, approaches, preflight
from scorecard.trials import get_trials


def cmd_evidence(args) -> int:
    manifest_path = config.DATA_DIR / "evidence_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    for t in get_trials(args.trials):
        docs = evidence.build(t, include_ctgov=not args.no_ctgov)
        info = evidence.save(t.id, docs)
        kinds = {s: sum(d.source == s for d in docs) for s in ("pubmed", "pmc", "ctgov")}
        print(f"  {t.id:24s} {len(docs):3d} docs {kinds}  {info['chars']:,} chars  sha256 {info['sha256'][:12]}")
        manifest[t.id] = info
    # The text itself is not committed (publisher abstracts); the ids and hashes are, so a rebuild can be checked.
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return 0


def cmd_prompts(args) -> int:
    out = config.ROOT / "prompts_preview"
    out.mkdir(exist_ok=True)
    for t in get_trials(args.trials):
        built = evidence.path_for(t.id).exists()
        ctx = evidence.as_context(evidence.load(t.id)) if built else "[evidence not built yet]"
        for name, c in (("closed_book", None), ("full_context", ctx)):
            (out / f"{t.id}__{name}.txt").write_text(prompts.SYSTEM + "\n\n" + prompts.extraction_prompt(t, c),
                                                     encoding="utf-8")
    print(f"Wrote prompts to {out}")
    return 0


def cmd_evaluate(args) -> int:
    from scorecard.evaluate import evaluate
    from scorecard.report import write
    run_dir = Path(args.run_dir)
    md = write(evaluate(run_dir), run_dir)
    print(f"Evaluation written to {md}")
    summ = json.loads((run_dir / "evaluation_summary.json").read_text(encoding="utf-8"))
    for ap, s in summ.items():
        print(f"  {ap:13s} NHB MAE {s['nhb_mae']}  HR exact {s['hr_correct']}/{s['runs'] - s['failed']}  "
              f"failed {s['failed']}")
    return 0


def cmd_run(args) -> int:
    from scorecard.runner import run
    from scorecard.llm import LLMError
    try:
        run_dir = run(args.trials, args.approaches, args.repeats, mock=args.mock)
    except (LLMError, FileNotFoundError) as e:
        print(f"Cannot start: {e}")
        return 1
    print(f"\nSaved to {run_dir}")
    return cmd_evaluate(argparse.Namespace(run_dir=str(run_dir)))


def cmd_all(args) -> int:
    if preflight.run() and not args.mock:
        print("Fix the problems above first.")
        return 1
    missing = [t.id for t in get_trials(args.trials) if not evidence.path_for(t.id).exists()]
    if missing:
        cmd_evidence(argparse.Namespace(trials=missing, no_ctgov=False))
    return cmd_run(args)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    for name in ("evidence", "prompts", "run", "all"):
        s = sub.add_parser(name)
        s.add_argument("--trials", nargs="*", help="trial ids (default: all four)")
        if name in ("run", "all"):
            s.add_argument("--approaches", nargs="*", choices=approaches.APPROACHES)
            s.add_argument("--repeats", type=int)
            s.add_argument("--mock", action="store_true", help="fake model, no API calls, no cost")
        if name == "evidence":
            s.add_argument("--no-ctgov", action="store_true", help="PubMed and PMC only")
    sub.add_parser("evaluate").add_argument("run_dir")
    args = p.parse_args(argv)
    handlers = {"check": lambda a: preflight.run(), "evidence": cmd_evidence, "prompts": cmd_prompts,
                "run": cmd_run, "evaluate": cmd_evaluate, "all": cmd_all}
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
