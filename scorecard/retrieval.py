"""Hybrid (BM25 + vector) retrieval over one trial's evidence pool with LanceDB.

Kept deliberately plain: fixed-size overlapping chunks, a small local embedding model, and
reciprocal-rank fusion. The question this answers is whether retrieval helps against simply
handing the model all the evidence, so it should not be tuned to the four test trials.
"""
from __future__ import annotations

import tempfile

from . import config
from .sources import Doc

CHUNK_CHARS = 1500
OVERLAP = 200

_model = None


def _embedder():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _model


def chunk(docs: list[Doc]) -> list[dict]:
    out = []
    for d in docs:
        step = CHUNK_CHARS - OVERLAP
        for i, start in enumerate(range(0, max(len(d.text), 1), step)):
            piece = d.text[start:start + CHUNK_CHARS]
            if piece.strip():
                out.append({"id": f"{d.id}#{i}", "doc_id": d.id, "source": d.source, "text": piece})
    return out


class Index:
    def __init__(self, docs: list[Doc]):
        import lancedb
        from lancedb.index import FTS
        self.chunks = chunk(docs)
        vecs = _embedder().encode([c["text"] for c in self.chunks], normalize_embeddings=True,
                                  show_progress_bar=False)
        self._dir = tempfile.TemporaryDirectory()
        db = lancedb.connect(self._dir.name)
        rows = [{**c, "vector": v.tolist()} for c, v in zip(self.chunks, vecs)]
        self.table = db.create_table("chunks", data=rows, mode="overwrite")
        self.table.create_index("text", config=FTS(), replace=True)

    def search(self, query: str, k: int) -> list[dict]:
        from lancedb.rerankers import RRFReranker
        q = _embedder().encode([query], normalize_embeddings=True, show_progress_bar=False)[0].tolist()
        return (self.table.search(query_type="hybrid").vector(q).text(query)
                .rerank(RRFReranker()).limit(k).to_list())

    def context(self, queries: list[str], k: int) -> tuple[str, list[str]]:
        seen, picked = set(), []
        for q in queries:
            for hit in self.search(q, k):
                if hit["id"] not in seen:
                    seen.add(hit["id"])
                    picked.append(hit)
        picked.sort(key=lambda h: h["id"])  # keep chunks of one document together and in order
        text = "\n\n".join(f'<document id="{h["doc_id"]}" chunk="{h["id"]}" source="{h["source"]}">\n'
                           f'{h["text"]}\n</document>' for h in picked)
        return text, [h["id"] for h in picked]

    def close(self):
        self._dir.cleanup()
