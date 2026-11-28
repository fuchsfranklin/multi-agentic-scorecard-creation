"""Settings come from environment variables, optionally loaded from a .env file in the repo root."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:  # python-dotenv is optional; plain env vars still work
    pass


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


OPENROUTER_API_KEY = _get("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = _get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# Model IDs checked against https://openrouter.ai/api/v1/models on 17 Nov 2026. `python run.py check`
# re-checks them every time, so a retired model fails fast instead of halfway through a run.
EXTRACTOR_MODEL = _get("EXTRACTOR_MODEL", "google/gemini-3.8-flash")
# The multi-agent reviewer is a different model family on purpose: models are known to go easy on
# their own output (Panickssery et al. 2024).
REVIEWER_MODEL = _get("REVIEWER_MODEL", "anthropic/claude-haiku-5.5")
REASONING_EFFORT = _get("REASONING_EFFORT", "low")
MAX_OUTPUT_TOKENS = int(_get("MAX_OUTPUT_TOKENS", "8000"))

MAX_SPEND_USD = float(_get("MAX_SPEND_USD", "5"))
REPEATS = int(_get("REPEATS", "3"))
REQUEST_TIMEOUT_S = int(_get("REQUEST_TIMEOUT_S", "180"))

NCBI_EMAIL = _get("NCBI_EMAIL") or _get("ENTREZ_EMAIL")
NCBI_API_KEY = _get("NCBI_API_KEY")

EMBEDDING_MODEL = _get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
RAG_CHUNKS_PER_QUERY = int(_get("RAG_CHUNKS_PER_QUERY", "6"))

DATA_DIR = ROOT / "data"
EVIDENCE_DIR = DATA_DIR / "evidence"
RUNS_DIR = ROOT / "runs"
RESULTS_DIR = ROOT / "results"
