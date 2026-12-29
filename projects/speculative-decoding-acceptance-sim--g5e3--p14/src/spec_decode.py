"""Speculative decoding (Leviathan et al. 2023) acceptance & exact distribution preservation lab."""
from __future__ import annotations
import json
import pathlib
from typing import Dict, Tuple
import numpy as np


def speculative_step(p: np.ndarray, q: np.ndarray, gamma: int, rng: np.random.Generator) -> Tuple[list[int], int]:
    """Run one speculative block of lookahead gamma; returns (emitted_tokens, accepted_draft_count)."""
    if gamma < 1:
        raise ValueError("gamma must be >= 1")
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
    # All gamma accepted: sample 1 bonus token from target p
    emitted.append(int(rng.choice(len(p), p=p)))
    return emitted, accepted


def theoretical_acceptance_rate(p: np.ndarray, q: np.ndarray) -> float:
    """Leviathan et al. beta = 1 - TV(p, q) = sum(min(p, q))."""
    return float(np.sum(np.minimum(p, q)))


def expected_tokens_per_step(beta: float, gamma: int) -> float:
    if abs(1.0 - beta) < 1e-12:
        return float(gamma + 1)
    return (1.0 - (beta ** (gamma + 1))) / (1.0 - beta)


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
        "empirical_tv_distance_to_target": round(tv_err, 5),
    }
    out = pathlib.Path(__file__).resolve().parents[1] / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
