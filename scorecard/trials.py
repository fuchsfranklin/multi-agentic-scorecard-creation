"""The four trials scored in Schnipper et al. 2016, described without any of their results.

The reference PMIDs are the papers that article cites for each trial. NCT IDs come from those
papers too (the old pipeline used NCT01212991 for AFFIRM, which is actually PREVAIL).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .asco import ADVANCED, ADJUVANT

# Schnipper et al. was published online on 31 May 2016; nothing newer goes into the evidence pool.
EVIDENCE_CUTOFF = "2016/05/31"


@dataclass(frozen=True)
class Trial:
    id: str
    name: str
    acronym: str
    setting: str
    experimental: str
    control: str
    population: str
    nct_ids: tuple[str, ...] = ()
    reference_pmids: tuple[str, ...] = ()
    search_terms: tuple[str, ...] = field(default=())


TRIALS = [
    Trial(
        id="enzalutamide_affirm",
        name="Enzalutamide versus placebo after chemotherapy in metastatic castration-resistant prostate cancer",
        acronym="AFFIRM",
        setting=ADVANCED,
        experimental="enzalutamide 160 mg daily",
        control="placebo",
        population="men with metastatic castration-resistant prostate cancer previously treated with docetaxel",
        nct_ids=("NCT00974311",),
        reference_pmids=("22894553", "25104109"),
    ),
    Trial(
        id="trastuzumab_b31_n9831",
        name="Doxorubicin and cyclophosphamide followed by paclitaxel plus trastuzumab versus the same "
             "chemotherapy without trastuzumab as adjuvant therapy for HER2-positive breast cancer",
        acronym="NSABP B-31 / NCCTG N9831 joint analysis",
        setting=ADJUVANT,
        experimental="AC followed by paclitaxel plus one year of trastuzumab",
        control="AC followed by paclitaxel",
        population="women with operable HER2-positive breast cancer",
        nct_ids=("NCT00004067", "NCT00005970"),
        reference_pmids=("16236738", "21768458"),
    ),
    Trial(
        id="ipilimumab_eortc18071",
        name="Adjuvant ipilimumab versus placebo after complete resection of high-risk stage III melanoma",
        acronym="EORTC 18071",
        setting=ADJUVANT,
        experimental="ipilimumab 10 mg/kg",
        control="placebo",
        population="patients with completely resected high-risk stage III melanoma",
        nct_ids=("NCT00636168",),
        reference_pmids=("25840693",),
    ),
    Trial(
        id="ibrutinib_resonate2",
        name="Ibrutinib versus chlorambucil as initial therapy for chronic lymphocytic leukemia",
        acronym="RESONATE-2",
        setting=ADVANCED,
        experimental="ibrutinib 420 mg daily",
        control="chlorambucil",
        population="previously untreated patients aged 65 or older with chronic lymphocytic leukemia",
        nct_ids=("NCT01722487",),
        reference_pmids=("26639149",),
    ),
]

TRIALS_BY_ID = {t.id: t for t in TRIALS}


def get_trials(ids: list[str] | None = None) -> list[Trial]:
    if not ids:
        return list(TRIALS)
    unknown = [i for i in ids if i not in TRIALS_BY_ID]
    if unknown:
        raise KeyError(f"unknown trial id(s): {', '.join(unknown)}. Known: {', '.join(TRIALS_BY_ID)}")
    return [TRIALS_BY_ID[i] for i in ids]
