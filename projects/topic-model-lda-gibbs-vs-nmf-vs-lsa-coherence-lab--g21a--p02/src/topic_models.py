"""Topic modeling: Collapsed Gibbs LDA, KL-NMF, Sign-Aligned TF-IDF LSA & NPMI coherence (V2)."""

from __future__ import annotations

import numpy as np


def generate_dirichlet_corpus(
    n_docs: int = 140,
    vocab: int = 75,
    n_topics: int = 5,
    doc_len: int = 55,
    alpha: float = 0.25,
    beta: float = 0.1,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    phi = rng.dirichlet(np.full(vocab, beta), size=n_topics)
    theta = rng.dirichlet(np.full(n_topics, alpha), size=n_docs)
    X = np.zeros((n_docs, vocab), dtype=np.int64)
    for d in range(n_docs):
        p = theta[d] @ phi
        p /= p.sum()
        X[d] = rng.multinomial(doc_len, p)
    return X, phi


def fit_lda_gibbs(
    X: np.ndarray,
    n_topics: int,
    alpha: float = 0.2,
    beta: float = 0.1,
    iters: int = 60,
    burn_in: int = 25,
    thin: int = 5,
    seed: int = 0,
) -> np.ndarray:
    """Collapsed Gibbs sampling LDA with burn-in and posterior averaging."""
    rng = np.random.default_rng(seed)
    n_docs, vocab = X.shape
    v_beta = vocab * beta

    docs = []
    words = []
    for d in range(n_docs):
        nz = np.nonzero(X[d])[0]
        for w in nz:
            cnt = int(X[d, w])
            docs.extend([d] * cnt)
            words.extend([int(w)] * cnt)
    docs_arr = np.asarray(docs, dtype=np.int32)
    words_arr = np.asarray(words, dtype=np.int32)
    n_tok = len(words_arr)
    z = rng.integers(0, n_topics, size=n_tok, dtype=np.int32)

    n_dk = np.zeros((n_docs, n_topics), dtype=np.float64)
    n_kw = np.zeros((n_topics, vocab), dtype=np.float64)
    n_k = np.zeros(n_topics, dtype=np.float64)
    np.add.at(n_dk, (docs_arr, z), 1.0)
    np.add.at(n_kw, (z, words_arr), 1.0)
    np.add.at(n_k, z, 1.0)

    phi_acc = np.zeros((n_topics, vocab), dtype=np.float64)
    n_samples = 0
    for it in range(iters):
        for idx in range(n_tok):
            d = docs_arr[idx]
            w = words_arr[idx]
            zi = z[idx]
            n_dk[d, zi] -= 1.0
            n_kw[zi, w] -= 1.0
            n_k[zi] -= 1.0
            probs = (n_dk[d] + alpha) * (n_kw[:, w] + beta) / (n_k + v_beta)
            cdf = np.cumsum(probs)
            u = rng.random() * cdf[-1]
            nz = int(np.searchsorted(cdf, u, side="right"))
            if nz >= n_topics:
                nz = n_topics - 1
            z[idx] = nz
            n_dk[d, nz] += 1.0
            n_kw[nz, w] += 1.0
            n_k[nz] += 1.0
        if it >= burn_in and ((it - burn_in) % max(thin, 1) == 0 or it == iters - 1):
            phi_s = n_kw + beta
            phi_s /= phi_s.sum(axis=1, keepdims=True)
            phi_acc += phi_s
            n_samples += 1

    if n_samples == 0:
        phi = n_kw + beta
        return phi / phi.sum(axis=1, keepdims=True)
    return phi_acc / n_samples


def kl_divergence(X: np.ndarray, WH: np.ndarray, eps: float = 1e-12) -> float:
    Xs = np.maximum(X, eps)
    WHs = np.maximum(WH, eps)
    return float(np.sum(Xs * np.log(Xs / WHs) - X + WH))


def fit_nmf_kl(X: np.ndarray, n_topics: int, iters: int = 120, seed: int = 0, tol: float = 1e-5) -> np.ndarray:
    """Lee & Seung generalized KL-divergence NMF with floor clamping & convergence check."""
    rng = np.random.default_rng(seed)
    Xf = np.asarray(X, dtype=np.float64)
    n_docs, vocab = Xf.shape
    eps = 1e-12
    W = np.maximum(rng.random((n_docs, n_topics)), 1e-3)
    H = np.maximum(rng.random((n_topics, vocab)), 1e-3)
    prev_loss = kl_divergence(Xf, W @ H, eps)
    for it in range(iters):
        WH = np.maximum(W @ H, eps)
        H *= (W.T @ (Xf / WH)) / np.maximum(W.sum(axis=0, keepdims=True).T, eps)
        H = np.maximum(H, eps)
        WH = np.maximum(W @ H, eps)
        W *= ((Xf / WH) @ H.T) / np.maximum(H.sum(axis=1, keepdims=True).T, eps)
        W = np.maximum(W, eps)
        if (it + 1) % 20 == 0:
            loss = kl_divergence(Xf, W @ H, eps)
            if abs(prev_loss - loss) / max(prev_loss, 1.0) < tol:
                break
            prev_loss = loss
    return H / np.maximum(H.sum(axis=1, keepdims=True), eps)


def fit_lsa_svd(X: np.ndarray, n_topics: int) -> np.ndarray:
    """TF-IDF SVD LSA with sign-orientation fix before non-negative rectification."""
    Xf = np.asarray(X, dtype=np.float64)
    n_docs, _ = Xf.shape
    df = np.sum(Xf > 0, axis=0)
    idf = np.log((n_docs + 1.0) / (df + 1.0)) + 1.0
    tfidf = Xf * idf[None, :]
    _, _, Vt = np.linalg.svd(tfidf, full_matrices=False)
    V_top = Vt[:n_topics].copy()
    # Fix SVD sign ambiguity by orienting dominant magnitude entry positive
    for k in range(V_top.shape[0]):
        idx = int(np.argmax(np.abs(V_top[k])))
        if V_top[k, idx] < 0.0:
            V_top[k] = -V_top[k]
    H = np.maximum(V_top, 0.0) + 1e-12
    return H / H.sum(axis=1, keepdims=True)


def match_topics_cosine(phi_true: np.ndarray, phi_hat: np.ndarray) -> float:
    from scipy.optimize import linear_sum_assignment
    a = phi_true / np.maximum(np.linalg.norm(phi_true, axis=1, keepdims=True), 1e-12)
    b = phi_hat / np.maximum(np.linalg.norm(phi_hat, axis=1, keepdims=True), 1e-12)
    sim = a @ b.T
    r, c = linear_sum_assignment(-sim)
    return float(np.mean(sim[r, c]))


def topic_pmi_coherence(X: np.ndarray, phi: np.ndarray, top_m: int = 8) -> float:
    """Mean top-M word NPMI coherence on evaluation corpus X."""
    n_docs = X.shape[0]
    bin_X = (X > 0).astype(np.float64)
    p_w = (bin_X.sum(axis=0) + 1.0) / (n_docs + 2.0)
    cooc = (bin_X.T @ bin_X + 1.0) / (n_docs + 2.0)
    scores = []
    for k in range(phi.shape[0]):
        top_idx = np.argsort(phi[k])[-top_m:]
        pair_vals = []
        for i in range(top_m):
            for j in range(i + 1, top_m):
                wi, wj = int(top_idx[i]), int(top_idx[j])
                p_ij = max(float(cooc[wi, wj]), 1e-12)
                pmi = np.log(p_ij / (float(p_w[wi]) * float(p_w[wj])))
                npmi = pmi / (-np.log(p_ij))
                pair_vals.append(float(npmi))
        scores.append(float(np.mean(pair_vals)))
    return float(np.mean(scores))
