"""Multi-vector late interaction (ColBERT MaxSim) vs HyDE vs Dense Bi-Encoder vs BM25 (V2)."""
from __future__ import annotations
import json, math, pathlib
import numpy as np


def l2_norm(v: np.ndarray, axis: int = -1) -> np.ndarray:
    return v / np.clip(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12, None)


def score_bm25(query_tokens: list[str], docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    N = len(docs)
    if N == 0:
        return np.zeros(0, dtype=float)
    avgdl = sum(len(d) for d in docs) / N
    df: dict[str, int] = {}
    for d in docs:
        for tok in set(d):
            df[tok] = df.get(tok, 0) + 1
    scores = np.zeros(N, dtype=float)
    for i, d in enumerate(docs):
        dl = len(d)
        if dl == 0:
            continue
        tf: dict[str, int] = {}
        for tok in d:
            tf[tok] = tf.get(tok, 0) + 1
        s = 0.0
        for q in query_tokens:
            if q not in tf:
                continue
            idf = math.log(1.0 + (N - df.get(q, 0) + 0.5) / (df.get(q, 0) + 0.5))
            f = tf[q]
            s += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / max(avgdl, 1e-9)))
        scores[i] = s
    return scores


def score_biencoder(q_vecs: np.ndarray, doc_vecs_list: list[np.ndarray]) -> np.ndarray:
    scores = np.zeros(len(doc_vecs_list), dtype=float)
    if len(q_vecs) == 0:
        return scores
    q_mean = l2_norm(np.mean(q_vecs, axis=0))
    for i, d_vecs in enumerate(doc_vecs_list):
        if len(d_vecs) == 0:
            continue
        d_mean = l2_norm(np.mean(d_vecs, axis=0))
        scores[i] = float(np.dot(q_mean, d_mean))
    return scores


def score_hyde(q_vecs: np.ndarray, doc_vecs_list: list[np.ndarray], hypo_bg_mean: np.ndarray) -> np.ndarray:
    """HyDE: expand short query with a hypothetical document embedding blending query concepts + domain prior."""
    scores = np.zeros(len(doc_vecs_list), dtype=float)
    if len(q_vecs) == 0:
        return scores
    q_mean = l2_norm(np.mean(q_vecs, axis=0))
    hyde_vec = l2_norm(0.70 * q_mean + 0.30 * l2_norm(hypo_bg_mean))
    for i, d_vecs in enumerate(doc_vecs_list):
        if len(d_vecs) == 0:
            continue
        d_mean = l2_norm(np.mean(d_vecs, axis=0))
        scores[i] = float(np.dot(hyde_vec, d_mean))
    return scores


def score_colbert_maxsim(q_vecs: np.ndarray, doc_vecs_list: list[np.ndarray]) -> np.ndarray:
    scores = np.zeros(len(doc_vecs_list), dtype=float)
    if len(q_vecs) == 0:
        return scores
    qn = l2_norm(q_vecs, axis=1)
    for i, d_vecs in enumerate(doc_vecs_list):
        if len(d_vecs) == 0:
            continue
        dn = l2_norm(d_vecs, axis=1)
        scores[i] = float(np.sum(np.max(qn @ dn.T, axis=1)))
    return scores


def expected_rank(scores: np.ndarray, target_idx: int) -> float:
    """Tie-aware average rank (1-indexed)."""
    t_score = scores[target_idx]
    strictly_higher = int(np.sum(scores > t_score))
    tied = int(np.sum(scores == t_score))
    return strictly_higher + 0.5 * (tied + 1)


def run_experiment(n_docs: int = 80, n_queries: int = 40, dim: int = 32, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    n_concepts = 60
    concept_vecs = l2_norm(rng.normal(size=(n_concepts, dim)), axis=1)
    bg_vecs = l2_norm(rng.normal(size=(40, dim)), axis=1)
    bg_mean = np.mean(bg_vecs, axis=0)

    docs_toks: list[list[str]] = []
    docs_vecs: list[np.ndarray] = []
    doc_concepts: list[tuple[int, int]] = []
    used_pairs: set[tuple[int, int]] = set()

    for _ in range(n_docs):
        while True:
            c1, c2 = int(rng.integers(0, n_concepts)), int(rng.integers(0, n_concepts))
            pair = (min(c1, c2), max(c1, c2))
            if c1 != c2 and pair not in used_pairs:
                used_pairs.add(pair); break
        doc_concepts.append((c1, c2))
        toks = [f"c{c1}_doc", f"c{c2}_doc"]
        vecs = [concept_vecs[c1] + 0.08 * rng.normal(size=dim), concept_vecs[c2] + 0.08 * rng.normal(size=dim)]
        for _ in range(18):
            bi = int(rng.integers(0, 40))
            toks.append(f"bg{bi}")
            vecs.append(bg_vecs[bi] + 0.05 * rng.normal(size=dim))
        docs_toks.append(toks)
        docs_vecs.append(np.asarray(vecs, dtype=float))

    names = ["BM25", "Bi-Encoder", "HyDE", "ColBERT-MaxSim"]
    mrr = {k: [] for k in names}
    rec3 = {k: [] for k in names}
    for q_idx in range(n_queries):
        target_doc = q_idx % n_docs
        c1, c2 = doc_concepts[target_doc]
        q_toks = [f"c{c1}_syn", f"c{c2}_doc"]
        q_vecs = np.asarray([concept_vecs[c1] + 0.08 * rng.normal(size=dim), concept_vecs[c2] + 0.08 * rng.normal(size=dim)], dtype=float)
        for name, sc in [
            ("BM25", score_bm25(q_toks, docs_toks)),
            ("Bi-Encoder", score_biencoder(q_vecs, docs_vecs)),
            ("HyDE", score_hyde(q_vecs, docs_vecs, bg_mean)),
            ("ColBERT-MaxSim", score_colbert_maxsim(q_vecs, docs_vecs)),
        ]:
            rk = expected_rank(sc, target_doc)
            mrr[name].append(1.0 / rk)
            rec3[name].append(1.0 if rk <= 3.0 else 0.0)

    return {k: {"mrr": float(np.mean(mrr[k])), "recall_at_3": float(np.mean(rec3[k]))} for k in names}


if __name__ == "__main__":
    out_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_experiment()
    (out_dir / "retrieval_metrics.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print("P14 V2 Retrieval metrics:", res)
