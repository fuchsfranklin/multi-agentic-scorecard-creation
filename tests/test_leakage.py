"""The old pipeline put the answers in its prompts. These tests make sure that cannot happen again."""
import ast
import re
from pathlib import Path

import pytest

from scorecard import prompts
from scorecard.gold import GOLD
from scorecard.trials import TRIALS

PKG = Path(__file__).resolve().parent.parent / "scorecard"
ALLOWED_GOLD_IMPORTERS = {"evaluate.py", "gold.py", "report.py"}


def _imports(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
    return names


@pytest.mark.parametrize("path", sorted(PKG.glob("*.py")), ids=lambda p: p.name)
def test_only_evaluator_reads_gold(path):
    if path.name in ALLOWED_GOLD_IMPORTERS:
        return
    names = _imports(path)
    assert not any(n == "gold" or n.endswith(".gold") for n in names), f"{path.name} imports the gold standard"


def _gold_numbers() -> set[str]:
    nums = set()
    for g in GOLD.values():
        for k in ("hazard_ratio", "net_health_benefit", "toxicity", "tox_points_experimental", "tox_points_control"):
            v = g.get(k)
            if v not in (None, 0, 0.0):
                nums.add(f"{v:g}")
    return nums


@pytest.mark.parametrize("trial", TRIALS, ids=lambda t: t.id)
def test_rendered_prompts_hold_no_published_numbers(trial):
    text = "\n".join([prompts.SYSTEM, prompts.REVIEW_SYSTEM, prompts.extraction_prompt(trial, None),
                      prompts.review_prompt(trial, "", "{}"), " ".join(prompts.RAG_QUERIES)])
    found = {n for n in _gold_numbers() if re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", text)}
    assert not found, f"published values in prompt: {found}"


def test_trial_descriptions_hold_no_results():
    for t in TRIALS:
        blob = " ".join([t.name, t.acronym, t.experimental, t.control, t.population])
        assert not re.search(r"hazard|HR\b|\d+(\.\d+)?\s*%|net health", blob, re.I), t.id
