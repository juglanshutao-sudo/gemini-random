"""Sequence mixing models on selective copying and associative recall (NumPy/SciPy)."""
import numpy as np


def _softmax(x, axis=-1):
    x_max = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - x_max)
    return e / np.sum(e, axis=axis, keepdims=True)


def generate_selective_copy_batch(n_samples, seq_len, n_slots, vocab_size=8, seed=0):
    """Selective copying task: n_slots signal tokens embedded among blank/distractor tokens.

    Each token is represented as (symbol_id, is_signal, slot_id).
    Target: recall the exact symbol stored at each slot 0..n_slots-1 at the end of the sequence.
    """
    if n_slots > seq_len:
        raise ValueError("n_slots cannot exceed seq_len")
    rng = np.random.default_rng(seed)
    symbols = rng.integers(0, vocab_size, size=(n_samples, seq_len))
    is_signal = np.zeros((n_samples, seq_len), dtype=np.float64)
    slot_ids = np.full((n_samples, seq_len), -1, dtype=np.int64)
    targets = np.zeros((n_samples, n_slots), dtype=np.int64)

    for i in range(n_samples):
        pos = np.sort(rng.choice(seq_len, size=n_slots, replace=False))
        is_signal[i, pos] = 1.0
        for s_idx, p in enumerate(pos):
            slot_ids[i, p] = s_idx
            targets[i, s_idx] = symbols[i, p]
    return symbols, is_signal, slot_ids, targets


def build_embeddings(symbols, is_signal, slot_ids, vocab_size, n_slots, d_model, seed=0):
    """Construct orthonormal-ish key/value embeddings for signal vs distractor tokens."""
    rng = np.random.default_rng(seed)
    # Value vectors for each symbol
    V_emb = rng.normal(0.0, 1.0 / np.sqrt(d_model), size=(vocab_size, d_model))
    V_emb /= np.linalg.norm(V_emb, axis=1, keepdims=True)
    # Slot key vectors (queryable at readout)
    K_slots = rng.normal(0.0, 1.0 / np.sqrt(d_model), size=(n_slots, d_model))
    K_slots /= np.linalg.norm(K_slots, axis=1, keepdims=True)
    # Distractor key vectors
    K_noise = rng.normal(0.0, 1.0 / np.sqrt(d_model), size=(max(16, vocab_size), d_model))
    K_noise /= np.linalg.norm(K_noise, axis=1, keepdims=True)
    return V_emb, K_slots, K_noise


def eval_softmax_attention(symbols, is_signal, slot_ids, targets, V_emb, K_slots, K_noise, temp=0.15):
    """Causal Softmax Attention readout over full KV cache (O(L) memory)."""
    n_samples, seq_len = symbols.shape
    n_slots = targets.shape[1]
    d = V_emb.shape[1]
    correct = 0
    total = n_samples * n_slots

    for i in range(n_samples):
        K = np.empty((seq_len, d), dtype=np.float64)
        V = V_emb[symbols[i]]
        for t in range(seq_len):
            if is_signal[i, t] > 0.5:
                K[t] = K_slots[slot_ids[i, t]]
            else:
                K[t] = K_noise[symbols[i, t] % len(K_noise)] * 0.8
        # Query each slot
        logits = (K_slots @ K.T) / temp
        attn = _softmax(logits, axis=1)
        out = attn @ V  # (n_slots, d)
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / total


def eval_linear_attention(symbols, is_signal, slot_ids, targets, V_emb, K_slots, K_noise):
    """Fixed-state Linear Attention S = sum_t phi(k_t) v_t^T (O(d^2) state, no selective forgetting)."""
    n_samples, seq_len = symbols.shape
    n_slots = targets.shape[1]
    d = V_emb.shape[1]
    correct = 0
    total = n_samples * n_slots

    def phi(x):
        return np.where(x > 0, x + 1.0, np.exp(np.clip(x, -20, 0)))

    Q_phi = phi(K_slots)
    for i in range(n_samples):
        S = np.zeros((d, d), dtype=np.float64)
        z = np.zeros(d, dtype=np.float64)
        for t in range(seq_len):
            k_t = K_slots[slot_ids[i, t]] if is_signal[i, t] > 0.5 else K_noise[symbols[i, t] % len(K_noise)] * 0.8
            pk = phi(k_t)
            S += np.outer(pk, V_emb[symbols[i, t]])
            z += pk
        num = Q_phi @ S
        den = np.clip(Q_phi @ z, 1e-8, None)[:, None]
        out = num / den
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / total


def eval_fixed_ssm(symbols, is_signal, slot_ids, targets, V_emb, K_slots, K_noise, decay=0.985):
    """Time-invariant Diagonal SSM (S4D-style): constant decay A and uniform input step Delta."""
    n_samples, seq_len = symbols.shape
    n_slots = targets.shape[1]
    d = V_emb.shape[1]
    correct = 0
    total = n_samples * n_slots

    for i in range(n_samples):
        H = np.zeros((d, d), dtype=np.float64)
        for t in range(seq_len):
            k_t = K_slots[slot_ids[i, t]] if is_signal[i, t] > 0.5 else K_noise[symbols[i, t] % len(K_noise)] * 0.8
            H = decay * H + np.outer(k_t, V_emb[symbols[i, t]])
        out = K_slots @ H
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / total


def eval_selective_ssm(symbols, is_signal, slot_ids, targets, V_emb, K_slots, K_noise, gate_noise=0.0):
    """Input-dependent Selective SSM (Mamba-style): Delta(x_t) gates state write & decay per token."""
    n_samples, seq_len = symbols.shape
    n_slots = targets.shape[1]
    d = V_emb.shape[1]
    rng = np.random.default_rng(12345)
    correct = 0
    total = n_samples * n_slots

    for i in range(n_samples):
        H = np.zeros((d, d), dtype=np.float64)
        for t in range(seq_len):
            sig = is_signal[i, t]
            if gate_noise > 0:
                sig = float(np.clip(sig + rng.normal(0.0, gate_noise), 0.0, 1.0))
            # Selective discretization: large delta on signal tokens, near-zero delta on distractors
            delta = 0.01 + 0.99 * sig
            a_bar = np.exp(-0.02 * delta)
            k_t = K_slots[slot_ids[i, t]] if is_signal[i, t] > 0.5 else K_noise[symbols[i, t] % len(K_noise)] * 0.8
            H = a_bar * H + delta * np.outer(k_t, V_emb[symbols[i, t]])
        out = K_slots @ H
        preds = np.argmax(out @ V_emb.T, axis=1)
        correct += int(np.sum(preds == targets[i]))
    return correct / total
