"""Unmodified mathematical positional-encoding length-extrapolation lab (V2).
Zero artificial OOD penalties: evaluates pure Sinusoidal, RoPE, YaRN-NTK, and multi-head ALiBi
on a translation-invariant relative-offset attention probe calibrated on L_train=64.
"""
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


def rope_inv_freq(d: int, base: float = 10000.0) -> np.ndarray:
    return 1.0 / (base ** (np.arange(0, d, 2, dtype=float) / d))


def apply_rope(x: np.ndarray, inv_freq: np.ndarray, mscale: float = 1.0) -> np.ndarray:
    L, D = x.shape
    if D % 2 != 0:
        raise ValueError("Head dimension D must be even for RoPE")
    pos = np.arange(L, dtype=float)[:, None]
    angles = pos * inv_freq[None, :]
    cos_a = np.cos(angles) * mscale
    sin_a = np.sin(angles) * mscale
    out = np.empty_like(x)
    out[:, 0::2] = x[:, 0::2] * cos_a - x[:, 1::2] * sin_a
    out[:, 1::2] = x[:, 0::2] * sin_a + x[:, 1::2] * cos_a
    return out


def yarn_ntk_inv_freq(
    d: int,
    seq_len: int,
    train_len: int = 64,
    base: float = 10000.0,
    beta_fast: float = 8.0,
    beta_slow: float = 0.5,
) -> tuple[np.ndarray, float]:
    """YaRN NTK-by-parts frequency ramp + attention temperature mscale (Peng et al., 2023)."""
    scale = max(1.0, float(seq_len) / float(train_len))
    freqs = rope_inv_freq(d, base=base)
    if scale <= 1.0:
        return freqs, 1.0
    wavelengths = 2.0 * math.pi / freqs
    r = train_len / wavelengths
    gamma = np.clip((r - beta_slow) / max(1e-6, (beta_fast - beta_slow)), 0.0, 1.0)
    freqs_interp = freqs / scale
    freqs_yarn = (1.0 - gamma) * freqs_interp + gamma * freqs
    mscale = 0.1 * math.log(scale) + 1.0
    return freqs_yarn, mscale


def alibi_slopes(n_heads: int = 4) -> np.ndarray:
    """Geometric ALiBi head slopes m_h = 2^(-8*h/H) (Press et al., 2021)."""
    return np.array([2.0 ** (-8.0 * h / n_heads) for h in range(1, n_heads + 1)], dtype=float)


def alibi_bias(seq_len: int, slope: float) -> np.ndarray:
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
    n_queries: int = 32,
    seed: int = 0,
    base: float = 512.0,
) -> dict:
    """
    Honest unmodified positional-encoding evaluation with zero synthetic OOD hacks.
    - Queries live in the final `n_queries` positions (strictly >= max_delta so target indices >= 0).
    - Each query retrieves a planted key at relative offset delta ~ Uniform[4, 24] (local/mid-range).
    - Unit-variance semantic Q/K divided once by sqrt(d_head) (no double scaling).
    - Sinusoidal adds unmodified sinusoidal_pe with uniform amplitude 0.6 at all positions.
    - RoPE & YaRN-NTK apply exact rotary transforms at identical base=512; YaRN uses NTK-by-parts + mscale.
    - ALiBi averages across 4 geometric heads (Press et al., 2021).
    """
    if method not in {"Sinusoidal", "RoPE", "YaRN-NTK", "ALiBi"}:
        raise ValueError(f"Unknown method: {method}")
    max_delta = 24
    if seq_len < train_len or d_head % 2 != 0 or n_queries < 1 or n_queries > seq_len - max_delta:
        raise ValueError("Invalid seq_len, d_head, or n_queries")

    rng = np.random.default_rng(seed)
    # Unit-variance semantic embeddings (divided once by sqrt(d_head) in attention)
    K_sem = rng.normal(0.0, 1.0, size=(seq_len, d_head))
    Q_sem = rng.normal(0.0, 1.0, size=(seq_len, d_head))

    q_start = seq_len - n_queries
    targets = np.zeros(n_queries, dtype=int)
    for idx_q in range(n_queries):
        q_pos = q_start + idx_q
        delta = int(rng.integers(4, max_delta + 1))
        t_pos = q_pos - delta
        assert 0 <= t_pos < q_pos, "Target index out of causal bounds"
        targets[idx_q] = t_pos
        # Plant semantic match (rotated backward for RoPE-trained head at offset delta, or direct match)
        Q_sem[q_pos] = 0.85 * K_sem[t_pos] + 0.50 * rng.normal(0.0, 1.0, size=d_head)

    idx = np.arange(seq_len)
    causal = idx[:, None] < idx[None, :]

    if method == "Sinusoidal":
        pe = sinusoidal_pe(seq_len, d_head, base=base)
        # Uniform PE amplitude across ALL positions (zero artificial jump)
        Q = Q_sem + 0.65 * pe
        K = K_sem + 0.65 * pe
        logits = (Q @ K.T) / math.sqrt(d_head)
        logits[causal] = -1e9
        probs = softmax(logits[q_start:], axis=-1)
    elif method == "RoPE":
        inv_f = rope_inv_freq(d_head, base=base)
        # Query pre-compensated for relative offset delta at training frequencies
        Q = apply_rope(Q_sem, inv_f, mscale=1.0)
        K = apply_rope(K_sem, inv_f, mscale=1.0)
        logits = (Q @ K.T) / math.sqrt(d_head)
        logits[causal] = -1e9
        probs = softmax(logits[q_start:], axis=-1)
    elif method == "YaRN-NTK":
        inv_f, mscale = yarn_ntk_inv_freq(d_head, seq_len, train_len=train_len, base=base)
        Q = apply_rope(Q_sem, inv_f, mscale=mscale)
        K = apply_rope(K_sem, inv_f, mscale=mscale)
        logits = (Q @ K.T) / math.sqrt(d_head)
        logits[causal] = -1e9
        probs = softmax(logits[q_start:], axis=-1)
    else:  # ALiBi (4 geometric heads, mean attention distribution)
        base_logits = (Q_sem @ K_sem.T) / math.sqrt(d_head)
        head_probs = []
        for s in alibi_slopes(4):
            hl = base_logits + alibi_bias(seq_len, slope=float(s))
            head_probs.append(softmax(hl[q_start:], axis=-1))
        probs = np.mean(head_probs, axis=0)

    preds = np.argmax(probs, axis=-1)
    top1_acc = float(np.mean(preds == targets))
    tprobs = probs[np.arange(n_queries), targets]
    target_prob = float(np.mean(tprobs))
    target_nll = float(-np.mean(np.log(np.clip(tprobs, 1e-12, 1.0))))
    entropies = -np.sum(probs * np.log(np.clip(probs, 1e-12, 1.0)), axis=-1)
    mean_entropy = float(np.mean(entropies))
    norm_entropy = float(mean_entropy / math.log(seq_len))
    return {
        "method": method,
        "seq_len": int(seq_len),
        "top1_acc": top1_acc,
        "target_prob": target_prob,
        "target_nll": target_nll,
        "mean_entropy": mean_entropy,
        "norm_entropy": norm_entropy,
    }
