"""The four approaches. All return the same extraction schema; only how they get there differs.

closed_book   no documents, model memory only (a floor, and a check on contamination)
rag           hybrid retrieval over the evidence pool, then one extraction
full_context  the whole evidence pool in one prompt (pools are 10-60k tokens, well within context)
multi_agent   full-context extraction by one model, then review against the documents by a model
              from a different family
"""
from __future__ import annotations

import copy
import json

from . import config, prompts
from .evidence import as_context
from .schema import RESPONSE_FORMAT, EXTRACTION_SCHEMA, validate
from .llm import parse_json, LLMError

APPROACHES = ["closed_book", "rag", "full_context", "multi_agent"]

REVIEW_FORMAT = {"type": "json_schema", "json_schema": {"name": "asco_review", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": ["extraction", "changes"],
    "properties": {"extraction": EXTRACTION_SCHEMA,
                   "changes": {"type": "array", "items": {"type": "string"}}}}}}


def _call(llm, model, system, user, fmt, seed):
    try:
        reply = llm.complete(model, system, user, response_format=fmt, seed=seed)
    except LLMError as e:
        if "HTTP 400" not in str(e):
            raise
        # Some providers reject parts of strict JSON Schema. Fall back to JSON mode with the schema in the prompt;
        # validate() still checks the result.
        schema_text = json.dumps(fmt["json_schema"]["schema"])
        reply = llm.complete(model, system, f"{user}\n\nJSON Schema to follow exactly:\n{schema_text}",
                             response_format={"type": "json_object"}, seed=seed)
    return parse_json(reply.text), reply


def _record(reply, step):
    return {"step": step, "model": reply.model, "prompt_tokens": reply.prompt_tokens,
            "completion_tokens": reply.completion_tokens, "reasoning_tokens": reply.reasoning_tokens,
            "cost_usd": reply.cost_usd, "latency_s": reply.latency_s, "generation_id": reply.generation_id}


def run(approach: str, trial, docs, llm, seed: int, rag_index=None) -> dict:
    calls, retrieved, changes = [], None, None
    if approach == "closed_book":
        out, r = _call(llm, config.EXTRACTOR_MODEL, prompts.SYSTEM, prompts.extraction_prompt(trial, None),
                       RESPONSE_FORMAT, seed)
        calls.append(_record(r, "extract"))
    elif approach == "rag":
        context, retrieved = rag_index.context(prompts.RAG_QUERIES, config.RAG_CHUNKS_PER_QUERY)
        out, r = _call(llm, config.EXTRACTOR_MODEL, prompts.SYSTEM, prompts.extraction_prompt(trial, context),
                       RESPONSE_FORMAT, seed)
        calls.append(_record(r, "extract"))
    elif approach in ("full_context", "multi_agent"):
        context = as_context(docs)
        out, r = _call(llm, config.EXTRACTOR_MODEL, prompts.SYSTEM, prompts.extraction_prompt(trial, context),
                       RESPONSE_FORMAT, seed)
        calls.append(_record(r, "extract"))
        if approach == "multi_agent":
            first = copy.deepcopy(validate(out))
            rev, r2 = _call(llm, config.REVIEWER_MODEL, prompts.REVIEW_SYSTEM,
                            prompts.review_prompt(trial, context, json.dumps(first, indent=1)), REVIEW_FORMAT, seed)
            calls.append(_record(r2, "review"))
            out, changes = rev["extraction"], rev.get("changes", [])
    else:
        raise ValueError(f"unknown approach {approach!r}")
    return {"extraction": validate(out), "calls": calls, "retrieved_chunks": retrieved, "review_changes": changes}
