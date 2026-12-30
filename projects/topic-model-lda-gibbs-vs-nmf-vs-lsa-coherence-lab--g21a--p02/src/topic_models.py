"""Topic Modeling Lab: Collapsed Gibbs LDA, Multiplicative-Update KL-NMF, Truncated SVD (LSA), and Hungarian Topic Recovery."""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment


def generate_dirichlet_corpus(n_docs: int = 160, vocab_size: int = 80, n_topics: int = 5,
                              doc_len: int = 60, alpha: float = 0.25, beta: float = 0.1, seed: int = 42):
    """Generate synthetic document-term matrix X (n_docs x vocab_size) with ground-truth topic-word Phi."""
    rng = np.random.default_rng(seed)
    phi = rng.dirichlet(np.full(vocab_size, beta), size=n_topics)
    theta = rng.dirichlet(np.full(n_topics, alpha), size=n_docs)
    X = np.zeros((n_docs, vocab_size), dtype=np.int64)
    for d in range(n_docs):
        zs = rng.choice(n_topics, size=doc_len, p=theta[d])
        for z in zs:
            w = int(rng.choice(vocab_size, p=phi[z]))
            X[d, w] += 1
    return X, phi, theta


def fit_lda_gibbs(X: np.ndarray, n_topics: int, alpha: float = 0.2, beta: float = 0.1, iters: int = 35, seed: int = 0) -> np.ndarray:
    """Griffiths & Steyvers (2004) Collapsed Gibbs Sampling for LDA; returns estimated topic-word matrix (K x V)."""
    rng = np.random.default_rng(seed)
    n_docs, V = X.shape
    docs = []
    for d in range(n_docs):
        ws = np.repeat(np.arange(V), X[d])
        docs.append(ws)
    n_dk = np.zeros((n_docs, n_topics), dtype=np.float64)
    n_kw = np.zeros((n_topics, V), dtype=np.float64)
    n_k = np.zeros(n_topics, dtype=np.float64)
    z_assign = []
    for d, ws in enumerate(docs):
        zs = rng.integers(0, n_topics, size=len(ws))
        z_assign.append(zs)
        for w, z in zip(ws, zs):
            n_dk[d, z] += 1.0
            n_kw[z, w] += 1.0
            n_k[z] += 1.0
    v_beta = V * beta
    for _ in range(iters):
        for d, (ws, zs) in enumerate(zip(docs, z_assign)):
            dk_row = n_dk[d]
            for idx in range(len(ws)):
                w = ws[idx]
                z = zs[idx]
                dk_row[z] -= 1.0
                n_kw[z, w] -= 1.0
                n_k[z] -= 1.0
                probs = (dk_row + alpha) * (n_kw[:, w] + beta) / (n_k + v_beta)
                probs /= probs.sum()
                new_z = int(rng.choice(n_topics, p=probs))
                zs[idx] = new_z
                dk_row[new_z] += 1.0
                n_kw[new_z, w] += 1.0
                n_k[new_z] += 1.0
    phi_hat = (n_kw + beta) / (n_k[:, None] + v_beta)
    return phi_hat


def fit_nmf_kl(X: np.ndarray, n_topics: int, iters: int = 80, seed: int = 0) -> np.ndarray:
    """Lee & Seung KL-divergence NMF via multiplicative updates; returns normalized topic-word matrix (K x V)."""
    rng = np.random.default_rng(seed)
    Xf = X.astype(np.float64)
    n_docs, V = Xf.shape
    W = rng.uniform(0.1, 1.0, size=(n_docs, n_topics))
    H = rng.uniform(0.1, 1.0, size=(n_topics, V))
    eps = 1e-12
    for _ in range(iters):
        WH = W @ H + eps
        Q = Xf / WH
        H *= (W.T @ Q) / (np.sum(W, axis=0)[:, None] + eps)
        WH = W @ H + eps
        Q = Xf / WH
        W *= (Q @ H.T) / (np.sum(H, axis=1)[None, :] + eps)
    H = np.maximum(H, 1e-12)
    return H / np.sum(H, axis=1, keepdims=True)


def fit_lsa_svd(X: np.ndarray, n_topics: int) -> np.ndarray:
    """Truncated SVD (LSA) on TF-IDF weighted matrix; returns rectified topic-word weights (K x V)."""
    Xf = X.astype(np.float64)
    df = np.sum(Xf > 0, axis=0) + 1.0
    idf = np.log((Xf.shape[0] + 1.0) / df) + 1.0
    M = Xf * idf[None, :]
    _, _, Vt = np.linalg.svd(M, full_matrices=False)
    H = np.maximum(Vt[:n_topics], 0.0) + 1e-12
    return H / np.sum(H, axis=1, keepdims=True)


def topic_recovery_cosine(phi_true: np.ndarray, phi_hat: np.ndarray) -> float:
    """Permutation-invariant mean cosine similarity between ground-truth and estimated topics via Hungarian matching."""
    a = phi_true / (np.linalg.norm(phi_true, axis=1, keepdims=True) + 1e-12)
    b = phi_hat / (np.linalg.norm(phi_hat, axis=1, keepdims=True) + 1e-12)
    sim = a @ b.T
    r, c = linear_sum_assignment(-sim)
    return float(np.mean(sim[r, c]))


def topic_pmi_coherence(X: np.ndarray, phi_hat: np.ndarray, top_m: int = 8) -> float:
    """Normalized PMI coherence of top-m words per topic measured on corpus co-occurrences."""
    bin_X = (X > 0).astype(np.float64)
    n_docs = float(X.shape[0])
    p_w = (np.sum(bin_X, axis=0) + 1.0) / (n_docs + 2.0)
    cooc = (bin_X.T @ bin_X + 1.0) / (n_docs + 2.0)
    scores = []
    for k in range(phi_hat.shape[0]):
        top = np.argsort(phi_hat[k])[::-1][:top_m]
        pair_vals = []
        for i in range(len(top)):
            for j in range(i + 1, len(top)):
                wi, wj = top[i], top[j]
                p_ij = cooc[wi, wj]
                pmi = np.log(p_ij / (p_w[wi] * p_w[wj]))
                npmi = pmi / (-np.log(p_ij))
                pair_vals.append(float(npmi))
        scores.append(float(np.mean(pair_vals)))
    return float(np.mean(scores))
