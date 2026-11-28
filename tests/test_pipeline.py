"""End-to-end with the mock model and a tiny fake evidence pool: no network, no key, no cost."""
import json

import pytest

from scorecard import config, evidence, schema
from scorecard.sources import Doc
from scorecard.evaluate import evaluate
from scorecard.report import write
from scorecard import runner


@pytest.fixture
def fake_pool(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EVIDENCE_DIR", tmp_path / "evidence")
    doc = Doc("PMID:1", "pubmed", "t", "2015",
              "Overall survival was longer (hazard ratio for death, 0.70; P<0.001). Grade 3 fatigue 6% vs 4%.")
    evidence.save("ibrutinib_resonate2", [doc])
    return tmp_path


def test_mock_run_end_to_end(fake_pool):
    run_dir = runner.run(["ibrutinib_resonate2"], ["closed_book", "full_context", "multi_agent"], repeats=2,
                         mock=True, out_dir=fake_pool / "run")
    outs = list((run_dir / "outputs").glob("*.json"))
    assert len(outs) == 6
    for f in outs:
        rec = json.loads(f.read_text(encoding="utf-8"))
        assert "error" not in rec, rec.get("error")
        schema.validate(rec["extraction"])
    res = evaluate(run_dir)
    full = [r for r in res["rows"] if r["approach"] == "full_context"]
    assert all(r["hr"] == 0.70 for r in full)  # the mock read it from the evidence, not from the gold
    closed = [r for r in res["rows"] if r["approach"] == "closed_book"]
    assert all(r["hr"] is None for r in closed)  # no evidence, nothing to copy
    md = write(res, run_dir)
    assert "MOCK run" in md.read_text(encoding="utf-8")
    assert all(r["quotes_found"] == r["quotes_total"] for r in full)


def test_evaluate_refuses_empty_run(tmp_path):
    (tmp_path / "outputs").mkdir()
    with pytest.raises(SystemExit):
        evaluate(tmp_path)


def test_schema_rejects_garbage():
    with pytest.raises(schema.SchemaError):
        schema.validate({"efficacy": {}})


def test_lancet_decimal_point_normalised():
    import xml.etree.ElementTree as ET
    from scorecard.sources import _text
    assert _text(ET.fromstring("<a>hazard ratio 0\u00b775; 95% CI 0\u00b764-0\u00b790</a>")) == \
        "hazard ratio 0.75; 95% CI 0.64-0.90"


def test_falls_back_to_json_mode_on_schema_rejection():
    from scorecard import approaches
    from scorecard.llm import LLMError, MockLLM, Ledger

    class Picky(MockLLM):
        def complete(self, model, system, user, response_format=None, **kw):
            if response_format and response_format.get("type") == "json_schema":
                raise LLMError("HTTP 400 from x: schema not supported")
            return super().complete(model, system, user, response_format={"type": "json_object"}, **kw)

    out, _ = approaches._call(Picky(Ledger(1)), "m", "s", "hazard ratio, 0.5", approaches.RESPONSE_FORMAT, 1)
    assert out["efficacy"]["hazard_ratio"] == 0.5


def test_budget_cap_stops_calls():
    from scorecard.llm import Ledger, BudgetExceeded
    ledger = Ledger(0.01)
    ledger.add(0.02)
    with pytest.raises(BudgetExceeded):
        ledger.check()
