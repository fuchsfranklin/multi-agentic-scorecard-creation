"""`python run.py check`: everything that can be verified without spending money."""
from __future__ import annotations

import sys

import requests

from . import config, evidence
from .approaches import APPROACHES
from .llm import fetch_models, check_key
from .trials import TRIALS


def _check_models(problems: list, notes: list) -> dict:
    try:
        models = fetch_models()
    except requests.RequestException as e:
        problems.append(f"could not read the OpenRouter model list: {e}")
        return {}
    for role, mid in (("extractor", config.EXTRACTOR_MODEL), ("reviewer", config.REVIEWER_MODEL)):
        m = models.get(mid)
        if not m:
            same = sorted(k for k in models if k.split("/")[0] == mid.split("/")[0] and ":" not in k)[-8:]
            problems.append(f"{role} model {mid} is not on OpenRouter. Current ids from that provider: "
                            f"{', '.join(same)}")
            continue
        sp = m.get("supported_parameters", [])
        if "structured_outputs" not in sp and "response_format" not in sp:
            problems.append(f"{mid} does not support structured outputs")
        p = m["pricing"]
        print(f"  {role}: {mid}  ${float(p['prompt']) * 1e6:.2f} in / ${float(p['completion']) * 1e6:.2f} out "
              f"per million tokens")
    if config.EXTRACTOR_MODEL.split("/")[0] == config.REVIEWER_MODEL.split("/")[0]:
        notes.append("extractor and reviewer are from the same provider, which weakens the multi-agent check")
    return models


def run() -> int:
    problems, notes = [], []
    print(f"Python {sys.version.split()[0]}")
    if sys.version_info < (3, 10):
        problems.append("Python 3.10 or newer is needed")
    for mod in ("lancedb", "sentence_transformers", "pyarrow", "dotenv"):
        try:
            __import__(mod)
        except ImportError:
            problems.append(f"missing package {mod} (pip install -r requirements.txt)")
    for name, url in (("PubMed", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi?retmode=json"),
                      ("ClinicalTrials.gov", "https://clinicaltrials.gov/api/v2/version")):
        try:
            requests.get(url, timeout=20).raise_for_status()
            print(f"  {name}: reachable")
        except requests.RequestException as e:
            problems.append(f"{name} unreachable: {e}")
    models = _check_models(problems, notes)
    if config.OPENROUTER_API_KEY:
        try:
            k = check_key()
            print(f"  OpenRouter key: valid, limit remaining {k.get('limit_remaining', 'not set')}")
        except requests.RequestException as e:
            problems.append(f"OpenRouter key rejected: {e}")
    else:
        notes.append("OPENROUTER_API_KEY is not set. Everything except a real `run` works without it.")
    missing = [t.id for t in TRIALS if not evidence.path_for(t.id).exists()]
    if missing:
        notes.append(f"no evidence yet for {', '.join(missing)}. Run `python run.py evidence`.")
    elif models:
        from .runner import estimate_cost
        est = estimate_cost(None, APPROACHES, config.REPEATS, models)
        print(f"  Rough cost of a full run with {config.REPEATS} repeats: ${est:.2f} "
              f"(hard cap MAX_SPEND_USD=${config.MAX_SPEND_USD:.2f})")
    if not config.NCBI_EMAIL:
        notes.append("NCBI_EMAIL is not set. NCBI asks for one; it is optional.")
    for n in notes:
        print(f"  note: {n}")
    for p in problems:
        print(f"  PROBLEM: {p}")
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0
