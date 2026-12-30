"""Multi-vector late interaction (ColBERT MaxSim) vs Dense Bi-Encoder vs BM25 retrieval lab."""
from __future__ import annotations
import json, math, pathlib
import numpy as np


def l2_norm(v: np.ndarray, axis: int = -1) -> np.ndarray:
    return v / np.clip(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12, None)


def score_bm25(query_tokens: list[str], docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    N = len(docs)
    avgdl = sum(len(d) for d in docs) / max(1, N)
    df: dict[str, int] = {}
    for d in docs:
        for tok in set(d):
            df[tok] = df.get(tok, 0) + 1
    scores = np.zeros(N, dtype=float)
    for i, d in enumerate(docs):
        dl = len(d)
        tf: dict[str, int] = {}
        for tok in d:
            tf[tok] = tf.get(tok, 0) + 1
        s = 0.0
        for q in query_tokens:
            if q not in tf:
                continue
            idf = math.log(1.0 + (N - df.get(q, 0) + 0.5) / (df.get(q, 0) + 0.5))
            f = tf[q]
            s += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / avgdl))
        scores[i] = s
    return scores


def score_biencoder(q_vecs: np.ndarray, doc_vecs_list: list[np.ndarray]) -> np.ndarray:
    q_mean = l2_norm(np.mean(q_vecs, axis=0))
    scores = np.zeros(len(doc_vecs_list), dtype=float)
    for i, d_vecs in enumerate(doc_vecs_list):
        d_mean = l2_norm(np.mean(d_vecs, axis=0))
        scores[i] = float(np.dot(q_mean, d_mean))
    return scores


def score_colbert_maxsim(q_vecs: np.ndarray, doc_vecs_list: list[np.ndarray]) -> np.ndarray:
    qn = l2_norm(q_vecs, axis=1)
    scores = np.zeros(len(doc_vecs_list), dtype=float)
    for i, d_vecs in enumerate(doc_vecs_list):
        dn = l2_norm(d_vecs, axis=1)
        sim_mat = qn @ dn.T
        scores[i] = float(np.sum(np.max(sim_mat, axis=1)))
    return scores


def run_experiment(n_docs: int = 80, n_queries: int = 40, dim: int = 32, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    # Build semantic clusters (synonym pairs) + filler background tokens so long docs dilute mean-pooling
    n_concepts = 60
    concept_vecs = l2_norm(rng.normal(size=(n_concepts, dim)), axis=1)
    bg_vecs = l2_norm(rng.normal(size=(40, dim)), axis=1)

    docs_toks: list[list[str]] = []
    docs_vecs: list[np.ndarray] = []
    doc_concepts: list[tuple[int, int]] = []

    for d_id in range(n_docs):
        c1, c2 = int(rng.integers(0, n_concepts)), int(rng.integers(0, n_concepts))
        while c2 == c1:
            c2 = int(rng.integers(0, n_concepts))
        doc_concepts.append((c1, c2))
        toks = [f"c{c1}_doc", f"c{c2}_doc"]
        vecs = [concept_vecs[c1] + 0.08 * rng.normal(size=dim), concept_vecs[c2] + 0.08 * rng.normal(size=dim)]
        # Add 18 noisy background tokens that dilute bi-encoder mean pooling
        for _ in range(18):
            bi = int(rng.integers(0, 40))
            toks.append(f"bg{bi}")
            vecs.append(bg_vecs[bi] + 0.05 * rng.normal(size=dim))
        docs_toks.append(toks)
        docs_vecs.append(np.asarray(vecs, dtype=float))

    mrr = {"BM25": [], "Bi-Encoder": [], "ColBERT-MaxSim": []}
    rec3 = {"BM25": [], "Bi-Encoder": [], "ColBERT-MaxSim": []}
    for q_idx in range(n_queries):
        target_doc = q_idx % n_docs
        c1, c2 = doc_concepts[target_doc]
        # Query uses synonym token strings (lexical mismatch for BM25) for 50% of concepts
        q_toks = [f"c{c1}_syn", f"c{c2}_doc"]
        q_vecs = np.asarray([
            concept_vecs[c1] + 0.08 * rng.normal(size=dim),
            concept_vecs[c2] + 0.08 * rng.normal(size=dim),
        ], dtype=float)
        for name, sc in [
            ("BM25", score_bm25(q_toks, docs_toks)),
            ("Bi-Encoder", score_biencoder(q_vecs, docs_vecs)),
            ("ColBERT-MaxSim", score_colbert_maxsim(q_vecs, docs_vecs)),
        ]:
            order = np.argsort(-sc)
            rank = int(np.where(order == target_doc)[0][0]) + 1
            mrr[name].append(1.0 / rank)
            rec3[name].append(1.0 if rank <= 3 else 0.0)

    return {
        name: {"mrr": float(np.mean(mrr[name])), "recall_at_3": float(np.mean(rec3[name]))}
        for name in ["BM25", "Bi-Encoder", "ColBERT-MaxSim"]
    }


if __name__ == "__main__":
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_experiment()
    (out_dir / "retrieval_metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print("P14 Retrieval metrics:", res)
