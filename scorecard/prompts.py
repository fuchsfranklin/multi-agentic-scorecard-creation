"""Prompt text. The rules are paraphrased from the framework; no trial results appear here.

tests/test_leakage.py renders every prompt with an empty evidence pool and checks that none of
the published hazard ratios, toxicity points or NHB values show up.
"""
from __future__ import annotations

from .trials import Trial

SYSTEM = (
    "You extract trial facts for the ASCO Value Framework (2016 revision). You do not compute scores. "
    "Report only what the provided documents state, quote the sentence or table row you used, and give "
    "the document id. If the documents do not support a field, leave it null, false or empty."
)

RULES = """\
What to report

Efficacy. Pick one measure, using the first that the documents report:
  advanced disease: hr_death, median_os, hr_progression, median_pfs, response_rate
  adjuvant setting: hr_death, median_os, hr_dfs, median_dfs
Recurrence-free or event-free survival in the adjuvant setting counts as hr_dfs / median_dfs.
For a hazard ratio, give the ratio for the experimental arm versus control. For medians, give
months for each arm. For response rate, give the CR+PR percentage for each arm.

Toxicity. List each clinically meaningful toxicity (skip lab-only findings) once per arm, with
its grade band ("1-2" or "3-4") and the percentage of patients. Use the overall incidence for
the grade band, from adverse-event tables where available. If the documents give no per-arm
toxicity data, set toxicity_not_assessable to true and leave the list empty. Set
unresolved_toxicity_at_1_year only if the documents describe symptomatic treatment-related
toxicity still unresolved a year after treatment ended.

Bonus evidence (each needs a quote, otherwise false):
  tail_of_curve: at twice the control arm's median OS (or PFS / DFS), the experimental arm has at
    least 50% more patients alive or free of the event, with more than 20% still alive or free
    of the event on control. Name the endpoint used.
  palliation (advanced only): a statistically significant improvement in cancer-related symptoms.
  qol (advanced only): a statistically significant improvement in quality of life.
  tfi_improvement_pct (advanced only): the percentage improvement in treatment-free interval, if
    statistically significant.
"""

CLOSED_BOOK = (
    "No documents are provided. Answer from what you know about the published trial, and say in notes "
    "that the values are from memory. Use source_id \"memory\" and leave quotes empty."
)


def trial_header(t: Trial) -> str:
    return (f"Trial: {t.name}\nAlso known as: {t.acronym}\nSetting: {t.setting}\n"
            f"Experimental arm: {t.experimental}\nControl arm: {t.control}\nPopulation: {t.population}\n"
            f"Registry ids: {', '.join(t.nct_ids) or 'none'}")


def extraction_prompt(t: Trial, context: str | None) -> str:
    docs = CLOSED_BOOK if context is None else f"Documents:\n{context}"
    return f"{trial_header(t)}\n\n{RULES}\n{docs}\n\nReturn JSON that matches the schema."


REVIEW_SYSTEM = (
    "You check another model's extraction of trial facts against source documents. Correct any value the "
    "documents contradict, remove anything they do not support, and add what was missed. Keep quotes verbatim."
)


def review_prompt(t: Trial, context: str, extraction_json: str) -> str:
    return (f"{trial_header(t)}\n\n{RULES}\nDocuments:\n{context}\n\nExtraction to check:\n{extraction_json}\n\n"
            "Return the corrected extraction and a list of the changes you made, as JSON.")


RAG_QUERIES = [
    "hazard ratio for death overall survival",
    "disease-free or recurrence-free survival hazard ratio",
    "progression-free survival median months",
    "grade 3 or 4 adverse events by treatment group",
    "adverse events any grade incidence table",
    "quality of life patient-reported outcomes",
    "pain palliation symptom improvement",
    "survival rate at 2 or 3 years Kaplan-Meier",
]
