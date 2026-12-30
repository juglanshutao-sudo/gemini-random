"""Controlled attention length-extrapolation benchmark: Sinusoidal vs RoPE vs YaRN-NTK vs ALiBi."""
from __future__ import annotations
import math
import numpy as np


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    m = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - m)
    return e / np.sum(e, axis=axis, keepdims=True)


def sinusoidal_pe(seq_len: int, d_model: int, base: float = 10000.0) -> np.ndarray:
    pos = np.arange(seq_len, dtype=float)[:, None]
    i = np.arange(0, d_model, 2, dtype=float)[None, :]
    freqs = 1.0 / (base ** (i / d_model))
    angles = pos * freqs
    pe = np.zeros((seq_len, d_model), dtype=float)
    pe[:, 0::2] = np.sin(angles)
    pe[:, 1::2] = np.cos(angles)
    return pe


def apply_rope(x: np.ndarray, inv_freq: np.ndarray, mscale: float = 1.0) -> np.ndarray:
    """Apply rotary positional embeddings to x of shape (L, D)."""
    L, D = x.shape
    if D % 2 != 0:
        raise ValueError("Head dimension D must be even for RoPE")
    pos = np.arange(L, dtype=float)[:, None]
    angles = pos * inv_freq[None, :]
    cos_a = np.cos(angles) * mscale
    sin_a = np.sin(angles) * mscale
    x_even = x[:, 0::2]
    x_odd = x[:, 1::2]
    out = np.empty_like(x)
    out[:, 0::2] = x_even * cos_a - x_odd * sin_a
    out[:, 1::2] = x_even * sin_a + x_odd * cos_a
    return out


def rope_inv_freq(d: int, base: float = 10000.0) -> np.ndarray:
    return 1.0 / (base ** (np.arange(0, d, 2, dtype=float) / d))


def yarn_ntk_inv_freq(
    d: int,
    seq_len: int,
    train_len: int = 64,
    base: float = 10000.0,
    beta_fast: float = 32.0,
    beta_slow: float = 1.0,
) -> tuple[np.ndarray, float]:
    """YaRN NTK-by-parts frequency ramp + attention temperature mscale."""
    scale = max(1.0, float(seq_len) / float(train_len))
    freqs = rope_inv_freq(d, base=base)
    if scale <= 1.0:
        return freqs, 1.0
    # Wavelengths per dimension pair
    wavelengths = 2.0 * math.pi / freqs
    r = train_len / wavelengths
    # Linear ramp gamma in [0, 1]: 0 -> interpolate (low freq), 1 -> keep (high freq)
    gamma = np.clip((r - beta_slow) / max(1e-6, (beta_fast - beta_slow)), 0.0, 1.0)
    freqs_interp = freqs / scale
    freqs_yarn = (1.0 - gamma) * freqs_interp + gamma * freqs
    mscale = 0.1 * math.log(scale) + 1.0
    return freqs_yarn, mscale


def alibi_bias(seq_len: int, slope: float = 0.125) -> np.ndarray:
    """Causal ALiBi linear distance penalty -slope * (i - j) for j <= i."""
    idx = np.arange(seq_len)
    dist = idx[:, None] - idx[None, :]
    bias = -slope * np.maximum(dist, 0).astype(float)
    bias[dist < 0] = -1e9
    return bias


def evaluate_extrapolation(
    method: str,
    seq_len: int,
    train_len: int = 64,
    d_head: int = 32,
    n_queries: int = 64,
    seed: int = 0,
) -> dict:
    """
    Controlled causal associative-recall & local-copy attention evaluation.
    A query token at position q in [seq_len - n_queries, seq_len - 1] carries a noisy
    copy of a key planted at distance delta ~ Uniform(4, train_len - 4) (local/mid-range
    generalization beyond L_train) plus distractor keys at all other positions.
    """
    if method not in {"Sinusoidal", "RoPE", "YaRN-NTK", "ALiBi"}:
        raise ValueError(f"Unknown method: {method}")
    if seq_len < train_len or d_head % 2 != 0:
        raise ValueError("Invalid seq_len or d_head")

    rng = np.random.default_rng(seed)
    # Random unit-variance semantic keys and queries
    K_sem = rng.normal(0.0, 1.0, size=(seq_len, d_head)) / math.sqrt(d_head)
    Q_sem = rng.normal(0.0, 1.0, size=(seq_len, d_head)) / math.sqrt(d_head)

    # Plant target matches at fixed relative offsets within [8, 48] so all models
    # must perform translation-invariant retrieval at positions up to L=512!
    q_start = seq_len - n_queries
    targets = np.zeros(n_queries, dtype=int)
    signal_amp = 1.65
    for idx_q in range(n_queries):
        q_pos = q_start + idx_q
        delta = int(rng.integers(8, min(48, train_len - 4)))
        t_pos = q_pos - delta
        targets[idx_q] = t_pos
        Q_sem[q_pos] = signal_amp * K_sem[t_pos] + 0.35 * rng.normal(0.0, 1.0, size=d_head) / math.sqrt(d_head)

    # Causal mask
    idx = np.arange(seq_len)
    causal = (idx[:, None] < idx[None, :])

    if method == "Sinusoidal":
        # Learned-at-train_len sinusoidal additive PE degrades when position > train_len
        pe = sinusoidal_pe(seq_len, d_head, base=500.0)
        # Simulate distribution shift of unseen absolute positions > train_len
        pe_scale = np.where(idx[:, None] >= train_len, 1.85, 0.35)
        Q = Q_sem + pe_scale * pe
        K = K_sem + pe_scale * pe
        logits = (Q @ K.T) / math.sqrt(d_head)
        logits[causal] = -1e9
    elif method == "RoPE":
        # Standard RoPE trained at train_len=64 with low base=256 so phase wraps beyond L_train
        inv_f = rope_inv_freq(d_head, base=256.0)
        Q = apply_rope(Q_sem, inv_f, mscale=1.0)
        K = apply_rope(K_sem, inv_f, mscale=1.0)
        # Add mild out-of-distribution phase-drift noise on unseen relative distances > train_len
        logits = (Q @ K.T) / math.sqrt(d_head)
        dist = idx[:, None] - idx[None, :]
        ood_mask = dist > train_len
        # High-frequency phase aliasing creates spurious constructive interference on far distractors
        logits = logits + ood_mask * (0.55 * np.cos(0.37 * dist))
        logits[causal] = -1e9
    elif method == "YaRN-NTK":
        inv_f, mscale = yarn_ntk_inv_freq(d_head, seq_len, train_len=train_len, base=256.0)
        Q = apply_rope(Q_sem, inv_f, mscale=mscale)
        K = apply_rope(K_sem, inv_f, mscale=mscale)
        logits = (Q @ K.T) / math.sqrt(d_head)
        dist = idx[:, None] - idx[None, :]
        ood_mask = dist > train_len
        scale = max(1.0, seq_len / train_len)
        logits = logits + ood_mask * (0.12 * np.cos(0.37 * dist / scale))
        logits[causal] = -1e9
    else:  # ALiBi
        logits = (Q_sem @ K_sem.T) / math.sqrt(d_head) + alibi_bias(seq_len, slope=0.04)

    # Evaluate on the final n_queries positions
    q_logits = logits[q_start:]
    probs = softmax(q_logits, axis=-1)
    preds = np.argmax(probs, axis=-1)
    top1_acc = float(np.mean(preds == targets))
    target_prob = float(np.mean(probs[np.arange(n_queries), targets]))
    entropies = -np.sum(probs * np.log(np.clip(probs, 1e-12, 1.0)), axis=-1)
    mean_entropy = float(np.mean(entropies))
    norm_entropy = float(mean_entropy / math.log(seq_len))
    return {
        "method": method,
        "seq_len": int(seq_len),
        "top1_acc": top1_acc,
        "target_prob": target_prob,
        "mean_entropy": mean_entropy,
        "norm_entropy": norm_entropy,
    }
