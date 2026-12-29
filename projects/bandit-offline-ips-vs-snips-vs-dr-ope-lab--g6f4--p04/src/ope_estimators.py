"""Off-Policy Evaluation (OPE) estimators: DM, IPS, SNIPS, Doubly Robust (DR), Switch-DR."""

from __future__ import annotations
import numpy as np


def softmax(logits: np.ndarray, temp: float = 1.0) -> np.ndarray:
    z = (logits - np.max(logits, axis=-1, keepdims=True)) / temp
    e = np.exp(z)
    return e / np.sum(e, axis=-1, keepdims=True)


def generate_ope_dataset(
    n: int = 2000,
    n_arms: int = 8,
    d: int = 6,
    log_temp: float = 1.0,
    model_bias: float = 0.0,
    seed: int = 0,
) -> dict:
    """Synthetic contextual bandit logged dataset with exact ground-truth target policy value."""
    rng = np.random.default_rng(seed)
    X = rng.standard_normal((n, d))
    W_true = rng.standard_normal((n_arms, d)) * 0.8
    # True expected reward in (0, 1)
    q_true = 1.0 / (1.0 + np.exp(-(X @ W_true.T)))

    # Target policy: near-greedy softmax on true rewards
    pi_e = softmax(q_true * 4.0, temp=1.0)
    true_value = float(np.mean(np.sum(pi_e * q_true, axis=1)))

    # Logging policy: shifted logits with controllable temperature (smaller -> more extreme propensities)
    W_log = W_true * 0.3 + rng.standard_normal((n_arms, d)) * 0.9
    pi_0 = softmax(X @ W_log.T, temp=log_temp)
    pi_0 = np.clip(pi_0, 1e-4, 1.0)
    pi_0 /= np.sum(pi_0, axis=1, keepdims=True)

    # Sample logged actions and noisy rewards
    cdf = np.cumsum(pi_0, axis=1)
    u = rng.random(n)[:, None]
    actions = np.argmax(u <= cdf, axis=1)
    r_mean = q_true[np.arange(n), actions]
    rewards = np.clip(r_mean + 0.15 * rng.standard_normal(n), 0.0, 1.0)

    # Reward model estimate q_hat with controllable misspecification bias
    q_hat = np.clip(q_true + model_bias + 0.05 * rng.standard_normal(q_true.shape), 0.0, 1.0)
    return {
        "actions": actions,
        "rewards": rewards,
        "pi_0": pi_0,
        "pi_e": pi_e,
        "q_hat": q_hat,
        "true_value": true_value,
    }


def eval_dm(ds: dict) -> float:
    return float(np.mean(np.sum(ds["pi_e"] * ds["q_hat"], axis=1)))


def eval_ips(ds: dict) -> float:
    idx = np.arange(len(ds["actions"]))
    w = ds["pi_e"][idx, ds["actions"]] / ds["pi_0"][idx, ds["actions"]]
    return float(np.mean(w * ds["rewards"]))


def eval_snips(ds: dict) -> float:
    idx = np.arange(len(ds["actions"]))
    w = ds["pi_e"][idx, ds["actions"]] / ds["pi_0"][idx, ds["actions"]]
    return float(np.sum(w * ds["rewards"]) / max(float(np.sum(w)), 1e-12))


def eval_dr(ds: dict) -> float:
    idx = np.arange(len(ds["actions"]))
    w = ds["pi_e"][idx, ds["actions"]] / ds["pi_0"][idx, ds["actions"]]
    dm_term = np.sum(ds["pi_e"] * ds["q_hat"], axis=1)
    q_a = ds["q_hat"][idx, ds["actions"]]
    return float(np.mean(dm_term + w * (ds["rewards"] - q_a)))


def eval_switch_dr(ds: dict, tau: float = 10.0) -> float:
    """Switch-DR (Wang et al., 2017): uses DR where w <= tau and falls back to DM where w > tau."""
    idx = np.arange(len(ds["actions"]))
    w = ds["pi_e"][idx, ds["actions"]] / ds["pi_0"][idx, ds["actions"]]
    dm_term = np.sum(ds["pi_e"] * ds["q_hat"], axis=1)
    q_a = ds["q_hat"][idx, ds["actions"]]
    use_dr = (w <= tau).astype(np.float64)
    return float(np.mean(dm_term + use_dr * w * (ds["rewards"] - q_a)))
