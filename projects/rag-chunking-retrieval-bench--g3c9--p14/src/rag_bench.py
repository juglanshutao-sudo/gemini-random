#!/usr/bin/env python3
"""Offline RAG Chunking & Hybrid Retrieval (BM25 + Dense SVD Cosine + RRF) Benchmark (V2)."""
from __future__ import annotations
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np

# Preserve technical identifiers like PG-55P03, fold=1, Recall@10, .env.example
TOKEN_RE = re.compile(r"[a-z0-9_.\-@=]+")


def tokenize(text: str) -> List[str]:
    raw = [t.strip(".-") for t in TOKEN_RE.findall(text.lower())]
    return [t for t in raw if t]


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str


def chunk_fixed(doc_id: str, text: str, size: int = 160, overlap: int = 30) -> List[Chunk]:
    out = []
    step = max(1, size - overlap)
    for i, start in enumerate(range(0, len(text), step)):
        seg = text[start:start + size].strip()
        if seg:
            out.append(Chunk(f"{doc_id}#f{i}", doc_id, seg))
        if start + size >= len(text):
            break
    return out


def chunk_sentence(doc_id: str, text: str, max_chars: int = 180) -> List[Chunk]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    out, buf, idx = [], "", 0
    for s in sents:
        if buf and len(buf) + len(s) + 1 > max_chars:
            out.append(Chunk(f"{doc_id}#s{idx}", doc_id, buf))
            idx += 1; buf = s
        else:
            buf = f"{buf} {s}".strip()
    if buf:
        out.append(Chunk(f"{doc_id}#s{idx}", doc_id, buf))
    return out


def chunk_markdown(doc_id: str, text: str, max_chars: int = 200) -> List[Chunk]:
    sections = [p.strip() for p in re.split(r"\n\n+", text.strip()) if p.strip()]
    out, idx = [], 0
    for sec in sections:
        if len(sec) <= max_chars:
            out.append(Chunk(f"{doc_id}#m{idx}", doc_id, sec)); idx += 1
        else:
            for c in chunk_sentence(doc_id, sec, max_chars=max_chars):
                out.append(Chunk(f"{doc_id}#m{idx}", doc_id, c.text)); idx += 1
    return out


class BM25Index:
    def __init__(self, chunks: List[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks; self.k1 = k1; self.b = b
        self.toks = [tokenize(c.text) for c in chunks]
        self.lens = [len(t) for t in self.toks]
        self.avgdl = sum(self.lens) / max(1, len(self.lens))
        self.df: Counter = Counter()
        for t in self.toks:
            for w in set(t):
                self.df[w] += 1
        self.n = len(chunks)

    def search(self, query: str) -> List[Tuple[int, float]]:
        q_toks = tokenize(query)
        scores = []
        for idx, doc_toks in enumerate(self.toks):
            tf = Counter(doc_toks)
            dl = self.lens[idx]
            s = 0.0
            for w in q_toks:
                if w not in tf:
                    continue
                df = self.df[w]
                idf = math.log(1.0 + (self.n - df + 0.5) / (df + 0.5))
                f = tf[w]
                s += idf * (f * (self.k1 + 1.0)) / (f + self.k1 * (1.0 - self.b + self.b * dl / max(1e-9, self.avgdl)))
            if s > 0.0:
                scores.append((idx, s))
        scores.sort(key=lambda x: (-x[1], self.chunks[x[0]].chunk_id))
        return scores


class DenseLSAIndex:
    def __init__(self, chunks: List[Chunk], dim: int = 6):
        self.chunks = chunks
        toks = [tokenize(c.text) for c in chunks]
        vocab = sorted({w for t in toks for w in t})
        self.w2i = {w: i for i, w in enumerate(vocab)}
        mat = np.zeros((len(chunks), len(vocab)), dtype=np.float64)
        df = np.zeros(len(vocab), dtype=np.float64)
        for r, t in enumerate(toks):
            c = Counter(t)
            for w, cnt in c.items():
                mat[r, self.w2i[w]] = 1.0 + math.log(cnt)
            for w in c:
                df[self.w2i[w]] += 1.0
        self.idf = np.log((len(chunks) + 1.0) / (df + 1.0)) + 1.0
        tfidf = mat * self.idf
        _, s, vt = np.linalg.svd(tfidf, full_matrices=False)
        k = max(1, min(dim, len(s) - 1 if len(s) > 1 else 1))
        self.proj = vt[:k].T
        emb = tfidf @ self.proj
        self.emb = emb / (np.linalg.norm(emb, axis=1, keepdims=True) + 1e-12)

    def search(self, query: str) -> List[Tuple[int, float]]:
        q_vec = np.zeros(len(self.w2i), dtype=np.float64)
        for w, cnt in Counter(tokenize(query)).items():
            if w in self.w2i:
                q_vec[self.w2i[w]] = (1.0 + math.log(cnt)) * self.idf[self.w2i[w]]
        q_emb = q_vec @ self.proj
        q_norm = np.linalg.norm(q_emb)
        if q_norm < 1e-12:
            return []
        sims = self.emb @ (q_emb / q_norm)
        scored = [(int(i), float(sims[i])) for i in range(len(self.chunks)) if sims[i] > 0.0]
        scored.sort(key=lambda x: (-x[1], self.chunks[x[0]].chunk_id))
        return scored


def rrf_fuse(rank_lists: List[List[Tuple[int, float]]], chunks: List[Chunk], k_rrf: int = 60, dedup_doc: bool = True) -> List[str]:
    scores: Dict[str, float] = {}
    for rlist in rank_lists:
        seen_doc = set()
        rank = 0
        for c_idx, sc in rlist:
            if sc <= 0.0:
                continue
            doc_id = chunks[c_idx].doc_id
            if dedup_doc:
                if doc_id in seen_doc:
                    continue
                seen_doc.add(doc_id)
            rank += 1
            key = doc_id if dedup_doc else chunks[c_idx].chunk_id
            scores[key] = scores.get(key, 0.0) + 1.0 / (k_rrf + rank)
    return [k for k, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))]


def eval_metrics(ranked_docs: List[str], relevant: str, k: int = 5) -> Tuple[float, float, float]:
    top = ranked_docs[:k]
    if relevant not in top:
        return 0.0, 0.0, 0.0
    pos = top.index(relevant) + 1
    return 1.0 / pos, 1.0, 1.0 / math.log2(pos + 1.0)


CORPUS = {
    "doc_pg_lock": "# PostgreSQL Lock Timeouts\n\nError code PG-55P03 occurs when lock_timeout expires during ALTER TABLE.\n\nAlways create indexes CONCURRENTLY outside transactions to avoid blocking writes.",
    "doc_raft_fig8": "# Raft Consensus Commitment\n\nRaft Figure 8 warns that a leader must never commit previous-term log entries by counting replicas alone.\n\nOnly current-term entries replicated to a majority may advance commitIndex.",
    "doc_gha_pin": "# GitHub Actions SHA Pinning\n\nSupply chain rule GHA-001 requires pinning third-party actions to full 40-character commit SHAs.\n\nAvoid interpolating github.event.pull_request.title inside run blocks.",
    "doc_dst_cron": "# Daylight Saving Cron Hazards\n\nDuring spring forward in America/New_York, 02:30 local time is skipped.\n\nDuring fall back, fold=1 indicates the second occurrence of an ambiguous hour.",
    "doc_hnsw_ann": "# HNSW Vector Search\n\nHierarchical Navigable Small World graphs trade build memory for logarithmic query hops.\n\nIncreasing ef_search improves Recall@10 at the cost of extra distance computations.",
    "doc_xor_filter": "# Static Xor8 Filters\n\nXor8 filters achieve roughly 9.8 bits per key at 0.39% false positive rate via 3-way graph peeling.\n\nUnlike Cuckoo or Counting Bloom filters, Xor8 is strictly immutable after construction.",
    "doc_symplectic": "# Symplectic Orbital Integrators\n\nVelocity Verlet and 4th-order Yoshida preserve a shadow Hamiltonian without secular energy drift.\n\nClassic RK4 accumulates monotonic energy error over long eccentric Kepler horizons.",
    "doc_dotenv": "# Dotenv Secret Scanning\n\nRule SEC-002 flags high-entropy tokens while redacting raw values before printing to CI logs.\n\nCompare .env against .env.example to catch missing configuration keys.",
}

QUERIES = [
    ("PG-55P03 lock_timeout error", "doc_pg_lock"),
    ("prevent blocking writes during index creation", "doc_pg_lock"),
    ("Raft Figure 8 previous-term commit rule", "doc_raft_fig8"),
    ("GHA-001 commit SHA pinning supply chain", "doc_gha_pin"),
    ("spring forward skipped hour fold=1 cron", "doc_dst_cron"),
    ("ef_search Recall@10 logarithmic graph hops", "doc_hnsw_ann"),
    ("immutable 9.8 bits per key graph peeling filter", "doc_xor_filter"),
    ("shadow Hamiltonian secular energy drift Yoshida", "doc_symplectic"),
    ("SEC-002 high-entropy .env.example CI logs", "doc_dotenv"),
]


def run_benchmark() -> Dict:
    chunkers = {"fixed_window": chunk_fixed, "sentence_aware": chunk_sentence, "recursive_markdown": chunk_markdown}
    results = []
    for cname, fn in chunkers.items():
        chunks = [c for did, txt in CORPUS.items() for c in fn(did, txt)]
        bm25 = BM25Index(chunks)
        dense = DenseLSAIndex(chunks, dim=6)
        for mode in ("bm25", "dense", "hybrid_rrf"):
            mrrs, recs, ndcgs = [], [], []
            for q, rel in QUERIES:
                if mode == "bm25":
                    ranked = rrf_fuse([bm25.search(q)], chunks, dedup_doc=True)
                elif mode == "dense":
                    ranked = rrf_fuse([dense.search(q)], chunks, dedup_doc=True)
                else:
                    ranked = rrf_fuse([bm25.search(q), dense.search(q)], chunks, k_rrf=60, dedup_doc=True)
                m, r, n = eval_metrics(ranked, rel, k=5)
                mrrs.append(m); recs.append(r); ndcgs.append(n)
            results.append({
                "chunker": cname, "num_chunks": len(chunks), "retriever": mode,
                "mrr_at_5": round(sum(mrrs) / len(mrrs), 4),
                "recall_at_5": round(sum(recs) / len(recs), 4),
                "ndcg_at_5": round(sum(ndcgs) / len(ndcgs), 4),
            })
    return {"results": results}


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = run_benchmark()
    (out_dir / "metrics.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"P14 V2 RAG benchmark complete: {len(rep['results'])} rows.")
