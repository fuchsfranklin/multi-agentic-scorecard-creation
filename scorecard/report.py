"""Write the evaluation as markdown plus a flat CSV of every run."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .gold import GOLD

SHORT = {"enzalutamide_affirm": "Enzalutamide", "trastuzumab_b31_n9831": "Trastuzumab",
         "ipilimumab_eortc18071": "Ipilimumab", "ibrutinib_resonate2": "Ibrutinib"}


def write(result: dict, run_dir: Path) -> Path:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    rows, summary = result["rows"], result["summary"]
    trials = [t for t in SHORT if any(r["trial"] == t for r in rows)]

    lines = [f"# Evaluation: {run_dir.name}", ""]
    if manifest.get("mock"):
        lines += ["This is a MOCK run. The mock model only copies the first hazard ratio it sees, so these",
                  "numbers test the plumbing and say nothing about any real model.", ""]
    lines += [f"Extractor `{manifest['extractor_model']}`, reviewer `{manifest['reviewer_model']}`, "
              f"{manifest['repeats']} repeat(s), {manifest.get('llm_calls', '?')} calls, "
              f"${manifest.get('spent_usd', 0):.4f} spent.", ""]
    if manifest.get("stopped_early"):
        lines += [f"Run stopped early: {manifest['stopped_early']}", ""]

    lines += ["## Summary", "",
              "NHB error is our score minus the published one, in NHB points. MAE is the mean absolute error "
              "over every trial and repeat.", "",
              "| Approach | Runs (failed) | NHB MAE | within 5 | within 10 | HR exact | measure right | "
              "bonus flags right | quotes verbatim | cost |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for ap, s in summary.items():
        ok = s["runs"] - s["failed"]
        lines.append(f"| {ap} | {s['runs']} ({s['failed']}) | {s['nhb_mae']} | {s['within_5']}/{ok} | "
                     f"{s['within_10']}/{ok} | {s['hr_correct']}/{ok} | {s['measure_correct']}/{ok} | "
                     f"{s['bonus_flags_correct']}/{ok} | {s['quotes_verbatim']} | ${s['cost_usd']:.4f} |")

    lines += ["", "## Mean NHB error by trial (spread across repeats in brackets)", "",
              "| Approach | " + " | ".join(f"{SHORT[t]} (gold {GOLD[t]['net_health_benefit']})" for t in trials) + " |",
              "|---|" + "---|" * len(trials)]
    for ap, s in summary.items():
        cells = []
        for t in trials:
            bt = s["by_trial"].get(t)
            cells.append(f"{bt['mean_error']:+.1f} ({bt['spread']:.1f})" if bt else "n/a")
        lines.append(f"| {ap} | " + " | ".join(cells) + " |")

    lines += ["", "## Where the error came from (each run)", "",
              "| Trial | Approach | Rep | NHB | error | HR | CB err | tox err | bonus err |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["trial"], r["approach"], r["repeat"])):
        if "error" in r:
            lines.append(f"| {SHORT[r['trial']]} | {r['approach']} | {r['repeat']} | failed: {r['error'][:60]} "
                         "| | | | | |")
            continue
        lines.append(f"| {SHORT[r['trial']]} | {r['approach']} | {r['repeat']} | {r['nhb']} | {r['nhb_error']:+.1f} "
                     f"| {r['hr']} | {r['cb_error']:+.1f} | {r['tox_error']:+.1f} | {r['bonus_error']:+.1f} |")

    lines += ["", "Four trials is a very small test set. Read these as case studies, not as a ranking.", ""]
    md = run_dir / "evaluation.md"
    md.write_text("\n".join(lines), encoding="utf-8")

    keys = sorted({k for r in rows for k in r})
    with open(run_dir / "evaluation_rows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (run_dir / "evaluation_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return md
