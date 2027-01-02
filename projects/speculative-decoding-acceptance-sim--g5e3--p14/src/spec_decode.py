"""Speculative decoding (Leviathan et al. 2023) acceptance, distribution preservation, and speedup model (V2)."""
from __future__ import annotations
import json
import pathlib
from typing import Dict, Tuple
import numpy as np


def _validate_probs(p: np.ndarray, q: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    if p.ndim != 1 or q.ndim != 1 or p.shape != q.shape or len(p) == 0:
        raise ValueError("p and q must be non-empty 1D arrays of equal length")
    if not (np.all(np.isfinite(p)) and np.all(np.isfinite(q))):
        raise ValueError("p and q must contain only finite values")
    if np.any(p < 0) or np.any(q < 0):
        raise ValueError("probabilities must be non-negative")
    if not (np.isclose(np.sum(p), 1.0, atol=1e-6) and np.isclose(np.sum(q), 1.0, atol=1e-6)):
        raise ValueError("p and q must each sum to 1.0")
    return p, q


def speculative_step(p: np.ndarray, q: np.ndarray, gamma: int, rng: np.random.Generator) -> Tuple[list[int], int]:
    p, q = _validate_probs(p, q)
    if not isinstance(gamma, int) or gamma < 1:
        raise ValueError("gamma must be an integer >= 1")
    emitted = []
    accepted = 0
    for _ in range(gamma):
        x = int(rng.choice(len(q), p=q))
        accept_prob = min(1.0, float(p[x]) / max(float(q[x]), 1e-15))
        if rng.random() < accept_prob:
            emitted.append(x)
            accepted += 1
        else:
            resid = np.maximum(p - q, 0.0)
            s = float(np.sum(resid))
            if s > 0:
                resid /= s
                emitted.append(int(rng.choice(len(p), p=resid)))
            else:
                emitted.append(int(rng.choice(len(p), p=p)))
            return emitted, accepted
    emitted.append(int(rng.choice(len(p), p=p)))
    return emitted, accepted


def theoretical_acceptance_rate(p: np.ndarray, q: np.ndarray) -> float:
    p, q = _validate_probs(p, q)
    return float(np.sum(np.minimum(p, q)))


def expected_tokens_per_step(beta: float, gamma: int) -> float:
    if not (0.0 <= beta <= 1.0) or gamma < 1:
        raise ValueError("beta must be in [0, 1] and gamma >= 1")
    if abs(1.0 - beta) < 1e-12:
        return float(gamma + 1)
    return (1.0 - (beta ** (gamma + 1))) / (1.0 - beta)


def theoretical_speedup(beta: float, gamma: int, cost_ratio: float = 0.1) -> float:
    """Wall-clock speedup E[tokens] / (gamma * c + 1) where c = T_draft / T_target."""
    if cost_ratio < 0:
        raise ValueError("cost_ratio must be >= 0")
    return expected_tokens_per_step(beta, gamma) / (gamma * cost_ratio + 1.0)


def run_demo() -> Dict[str, object]:
    rng = np.random.default_rng(2026)
    p = np.array([0.42, 0.25, 0.15, 0.10, 0.05, 0.03], dtype=float)
    q = np.array([0.35, 0.22, 0.18, 0.12, 0.08, 0.05], dtype=float)
    gamma = 4
    counts = np.zeros(len(p), dtype=float)
    total_tokens = 0
    steps = 15000
    for _ in range(steps):
        toks, _ = speculative_step(p, q, gamma, rng)
        for t in toks:
            counts[t] += 1
        total_tokens += len(toks)
    emp_dist = counts / np.sum(counts)
    tv_err = 0.5 * float(np.sum(np.abs(emp_dist - p)))
    beta = theoretical_acceptance_rate(p, q)
    res = {
        "beta_theoretical": round(beta, 4),
        "expected_tokens_per_step": round(expected_tokens_per_step(beta, gamma), 4),
        "empirical_tokens_per_step": round(total_tokens / steps, 4),
        "theoretical_speedup_c0.1": round(theoretical_speedup(beta, gamma, 0.1), 4),
        "empirical_tv_distance_to_target": round(tv_err, 5),
    }
    out = pathlib.Path(__file__).resolve().parents[1] / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
