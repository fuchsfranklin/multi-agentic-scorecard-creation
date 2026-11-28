"""A frozen evidence pool per trial, shared by every approach.

Holding the inputs fixed means the approaches differ only in method, not in what each one
happened to download that day. PubMed records stop at the Schnipper et al. publication date.
Anything that talks about value frameworks is dropped so published scorecards cannot leak in.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict
from pathlib import Path

from . import config
from .sources import Doc, search_pubmed_by_nct, fetch_pubmed, fetch_pmc_fulltext, fetch_ctgov
from .trials import Trial, EVIDENCE_CUTOFF

EXCLUDED_PMIDS = {"26101248", "27247218"}  # Schnipper 2015 and 2016
LEAK_PATTERNS = re.compile(
    r"net health benefit|value framework|ASCO framework|ESMO-MCBS|magnitude of clinical benefit", re.I)


def build(trial: Trial, include_ctgov: bool = True) -> list[Doc]:
    pmids = list(trial.reference_pmids)
    for nct in trial.nct_ids:
        pmids += search_pubmed_by_nct(nct, EVIDENCE_CUTOFF)
    pmids = [p for p in dict.fromkeys(pmids) if p not in EXCLUDED_PMIDS]
    docs = fetch_pubmed(pmids) + fetch_pmc_fulltext(pmids)
    if include_ctgov:
        docs += [d for d in (fetch_ctgov(n) for n in trial.nct_ids) if d]
    return [d for d in docs if not LEAK_PATTERNS.search(d.text)]


def path_for(trial_id: str) -> Path:
    return config.EVIDENCE_DIR / f"{trial_id}.json"


def save(trial_id: str, docs: list[Doc]) -> dict:
    config.EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.dumps([asdict(d) for d in docs], indent=1, ensure_ascii=False).encode("utf-8")
    path_for(trial_id).write_bytes(payload)  # bytes, so Windows line endings cannot change the hash
    return {"trial": trial_id, "docs": [d.id for d in docs], "chars": sum(len(d.text) for d in docs),
            "sha256": hashlib.sha256(payload).hexdigest()}


def load(trial_id: str) -> list[Doc]:
    p = path_for(trial_id)
    if not p.exists():
        raise FileNotFoundError(f"no evidence for {trial_id}. Run: python run.py evidence")
    return [Doc(**d) for d in json.loads(p.read_text(encoding="utf-8"))]


def save_hash(trial_id: str) -> str:
    return hashlib.sha256(path_for(trial_id).read_bytes()).hexdigest()


def as_context(docs: list[Doc], max_chars: int | None = None) -> str:
    text = "\n\n".join(f'<document id="{d.id}" source="{d.source}" date="{d.date}">\n{d.text}\n</document>'
                       for d in docs)
    return text if max_chars is None else text[:max_chars]
