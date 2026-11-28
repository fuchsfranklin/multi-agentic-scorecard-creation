"""The one output schema every approach fills in, plus conversion into calculator inputs."""
from __future__ import annotations

from .asco import Efficacy, Toxicity, Bonus

MEASURES = ["hr_death", "median_os", "hr_progression", "median_pfs", "response_rate",
            "hr_dfs", "median_dfs", "none"]

_num = {"type": ["number", "null"]}
_quote = {"type": "string", "description": "Verbatim sentence or table row from the evidence, or empty."}

EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["efficacy", "toxicity_not_assessable", "toxicities", "unresolved_toxicity_at_1_year",
                 "bonus", "notes"],
    "properties": {
        "efficacy": {
            "type": "object",
            "additionalProperties": False,
            "required": ["measure", "hazard_ratio", "experimental_value", "control_value", "quote", "source_id"],
            "properties": {
                "measure": {"type": "string", "enum": MEASURES},
                "hazard_ratio": _num,
                "experimental_value": _num,
                "control_value": _num,
                "quote": _quote,
                "source_id": {"type": "string"},
            },
        },
        "toxicity_not_assessable": {"type": "boolean"},
        "toxicities": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "arm", "grade_band", "frequency_pct", "source_id"],
                "properties": {
                    "name": {"type": "string"},
                    "arm": {"type": "string", "enum": ["experimental", "control"]},
                    "grade_band": {"type": "string", "enum": ["1-2", "3-4"]},
                    "frequency_pct": {"type": "number"},
                    "source_id": {"type": "string"},
                },
            },
        },
        "unresolved_toxicity_at_1_year": {"type": "boolean"},
        "bonus": {
            "type": "object",
            "additionalProperties": False,
            "required": ["tail_of_curve", "tail_endpoint", "tail_quote", "palliation", "palliation_quote",
                         "qol", "qol_quote", "tfi_improvement_pct", "tfi_quote"],
            "properties": {
                "tail_of_curve": {"type": "boolean"},
                "tail_endpoint": {"type": "string", "enum": ["OS", "PFS", "DFS", "none"]},
                "tail_quote": _quote,
                "palliation": {"type": "boolean"},
                "palliation_quote": _quote,
                "qol": {"type": "boolean"},
                "qol_quote": _quote,
                "tfi_improvement_pct": _num,
                "tfi_quote": _quote,
            },
        },
        "notes": {"type": "string"},
    },
}

RESPONSE_FORMAT = {"type": "json_schema",
                   "json_schema": {"name": "asco_inputs", "strict": True, "schema": EXTRACTION_SCHEMA}}


class SchemaError(ValueError):
    pass


def validate(x: dict) -> dict:
    """Light check of what strict mode should already guarantee. Providers do not always honour it."""
    if not isinstance(x, dict):
        raise SchemaError("extraction is not an object")
    for key in EXTRACTION_SCHEMA["required"]:
        if key not in x:
            raise SchemaError(f"missing {key}")
    eff = x["efficacy"]
    if eff.get("measure") not in MEASURES:
        raise SchemaError(f"bad measure {eff.get('measure')!r}")
    hr = eff.get("hazard_ratio")
    if hr is not None and not (0 < float(hr) < 5):
        raise SchemaError(f"implausible hazard ratio {hr}")
    for t in x.get("toxicities", []):
        if t.get("arm") not in ("experimental", "control") or t.get("grade_band") not in ("1-2", "3-4"):
            raise SchemaError(f"bad toxicity row {t}")
        if not 0 <= float(t.get("frequency_pct", -1)) <= 100:
            raise SchemaError(f"bad frequency in {t}")
    return x


def to_inputs(x: dict) -> dict:
    eff = x["efficacy"]
    b = x["bonus"]
    tox = [] if x["toxicity_not_assessable"] else [
        Toxicity(t["name"], t["arm"], t["grade_band"], float(t["frequency_pct"])) for t in x["toxicities"]]
    return {
        "efficacy": Efficacy(eff["measure"], eff["hazard_ratio"], eff["experimental_value"], eff["control_value"]),
        "toxicities": tox,
        "bonus": Bonus(bool(b["tail_of_curve"]), b["tail_endpoint"], bool(b["palliation"]), bool(b["qol"]),
                       b["tfi_improvement_pct"]),
        "unresolved_at_1_year": bool(x["unresolved_toxicity_at_1_year"]),
    }
