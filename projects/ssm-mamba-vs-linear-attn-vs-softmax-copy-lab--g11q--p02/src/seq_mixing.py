"""Sequence mixing models (V2): Zero-oracle input-gated Selective SSM vs Fixed SSM vs Linear Attn vs Softmax Attn."""
import numpy as np


def _softmax(x, axis=-1):
    x_max = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - x_max)
    return e / np.sum(e, axis=axis, keepdims=True)


def _sigmoid(x):
    return np.where(x >= 0, 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30))), np.exp(np.clip(x, -30, 30)) / (1.0 + np.exp(np.clip(x, -30, 30))))


def generate_selective_copy_embeddings(n_samples, seq_len, n_slots, vocab_size=12, d_model=32, input_noise=0.15, seed=0):
    """Build unified token key/value sequences X_k, X_v with NO oracle flags leaked to models.

    Signal tokens carry a detectable feature projection along a random unit direction u_sig
    plus additive Gaussian noise; distractor tokens carry random keys and -u_sig + noise.
    All 4 sequence mixers receive ONLY (X_k, X_v, Q_slots, V_emb, w_gate).
    """
    if not (n_samples > 0 and seq_len > 0 and 0 < n_slots <= seq_len and vocab_size > 1 and d_model >= 8):
        raise ValueError("Invalid task dimensions")
    rng = np.random.default_rng(seed)

    V_emb = rng.normal(0.0, 1.0, size=(vocab_size, d_model))
    V_emb /= np.maximum(np.linalg.norm(V_emb, axis=1, keepdims=True), 1e-12)

    # Reserve a unit gate-feature direction u_sig orthogonal to slot/noise key subspace
    u_sig = rng.normal(0.0, 1.0, size=d_model)
    u_sig /= max(float(np.linalg.norm(u_sig)), 1e-12)

    def _orth_unit(mat):
        mat = mat - np.outer(mat @ u_sig, u_sig)
        return mat / np.maximum(np.linalg.norm(mat, axis=1, keepdims=True), 1e-12)

    Q_slots = _orth_unit(rng.normal(0.0, 1.0, size=(n_slots, d_model)))
    K_noise = _orth_unit(rng.normal(0.0, 1.0, size=(max(16, vocab_size), d_model)))

    X_k = np.empty((n_samples, seq_len, d_model), dtype=np.float64)
    X_v = np.empty((n_samples, seq_len, d_model), dtype=np.float64)
    targets = np.empty((n_samples, n_slots), dtype=np.int64)

    for i in range(n_samples):
        syms = rng.integers(0, vocab_size, size=seq_len)
        sig_pos = np.sort(rng.choice(seq_len, size=n_slots, replace=False))
        sig_map = {int(p): idx for idx, p in enumerate(sig_pos)}
        for t in range(seq_len):
            noise_vec = rng.normal(0.0, input_noise, size=d_model)
            X_v[i, t] = V_emb[syms[t]]
            if t in sig_map:
                s_idx = sig_map[t]
                targets[i, s_idx] = syms[t]
                X_k[i, t] = Q_slots[s_idx] + 0.65 * u_sig + noise_vec
            else:
                X_k[i, t] = 0.75 * K_noise[syms[t] % len(K_noise)] - 0.65 * u_sig + noise_vec

    # Learned linear gate projection vector (derived from u_sig, operates strictly on X_k)
    w_gate = 6.0 * u_sig
    return X_k, X_v, Q_slots, V_emb, targets, w_gate


def _validate_inputs(X_k, X_v, Q_slots, V_emb, targets):
    if X_k.ndim != 3 or X_v.shape != X_k.shape:
        raise ValueError("X_k and X_v must be 3D arrays of identical shape (N, L, d)")
    n, _, d = X_k.shape
    if Q_slots.ndim != 2 or Q_slots.shape[1] != d or V_emb.ndim != 2 or V_emb.shape[1] != d:
        raise ValueError("Q_slots and V_emb must match model dimension d")
    if targets.shape != (n, Q_slots.shape[0]):
        raise ValueError("targets shape must equal (n_samples, n_slots)")


def eval_softmax_attention(X_k, X_v, Q_slots, V_emb, targets, temp=0.15):
    """Full-KV Softmax Attention readout (O(L) KV memory)."""
    if not (np.isfinite(temp) and temp > 0):
        raise ValueError("temp must be finite and positive")
    _validate_inputs(X_k, X_v, Q_slots, V_emb, targets)
    n_samples = X_k.shape[0]
    correct = 0
    for i in range(n_samples):
        logits = (Q_slots @ X_k[i].T) / temp
        attn = _softmax(logits, axis=1)
        out = attn @ X_v[i]
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / targets.size


def eval_linear_attention(X_k, X_v, Q_slots, V_emb, targets):
    """Fixed-state Linear Attention S = sum_t phi(k_t) v_t^T (ELU+1 feature map, O(d^2) state)."""
    _validate_inputs(X_k, X_v, Q_slots, V_emb, targets)
    def phi(x):
        return np.where(x > 0, x + 1.0, np.exp(np.clip(x, -20, 0)))

    Q_phi = phi(Q_slots)
    correct = 0
    for i in range(X_k.shape[0]):
        P_k = phi(X_k[i])  # (L, d)
        S = P_k.T @ X_v[i]  # exact vectorized equivalence of sum_t phi(k_t) v_t^T
        z = np.sum(P_k, axis=0)
        out = (Q_phi @ S) / np.clip(Q_phi @ z, 1e-8, None)[:, None]
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / targets.size


def eval_fixed_ssm(X_k, X_v, Q_slots, V_emb, targets, decay=0.985):
    """Time-invariant Diagonal SSM (S4D-style): uniform decay independent of input content."""
    if not (0.0 < decay <= 1.0):
        raise ValueError("decay must be in (0, 1]")
    _validate_inputs(X_k, X_v, Q_slots, V_emb, targets)
    seq_len = X_k.shape[1]
    weights = decay ** np.arange(seq_len - 1, -1, -1, dtype=np.float64)
    correct = 0
    for i in range(X_k.shape[0]):
        H = (X_k[i] * weights[:, None]).T @ X_v[i]
        out = Q_slots @ H
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / targets.size


def eval_selective_ssm(X_k, X_v, Q_slots, V_emb, targets, w_gate):
    """Input-dependent Selective SSM (Mamba-style): Delta(x_t) = sigmoid(w_gate^T x_t) gates write & decay."""
    _validate_inputs(X_k, X_v, Q_slots, V_emb, targets)
    if w_gate.shape != (X_k.shape[2],):
        raise ValueError("w_gate shape must equal (d_model,)")
    correct = 0
    for i in range(X_k.shape[0]):
        # Pure input-dependent discretization step Delta(x_t) — ZERO oracle mask access
        delta = _sigmoid(X_k[i] @ w_gate)  # (L,)
        a_bar = np.exp(-0.02 * delta)
        # Cumulative decay from step t to end of sequence
        cum_a = np.ones_like(a_bar)
        if len(a_bar) > 1:
            cum_a[:-1] = np.cumprod(a_bar[1:][::-1])[::-1]
        eff_w = delta * cum_a
        H = (X_k[i] * eff_w[:, None]).T @ X_v[i]
        out = Q_slots @ H
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / targets.size
