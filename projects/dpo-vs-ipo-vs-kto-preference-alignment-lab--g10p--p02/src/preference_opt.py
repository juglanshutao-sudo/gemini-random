"""Preference optimization objectives: DPO, IPO, KTO, SimPO on exact discrete contextual policies."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Tuple
import numpy as np


def _log_softmax(logits: np.ndarray) -> np.ndarray:
    m = np.max(logits, axis=-1, keepdims=True)
    shifted = logits - m
    return shifted - np.log(np.sum(np.exp(shifted), axis=-1, keepdims=True))


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


@dataclass
class PrefDataset:
    phi: np.ndarray          # (N, K, D) features per (prompt, candidate)
    lengths: np.ndarray      # (N, K) token lengths >= 10
    true_rewards: np.ndarray # (N, K) ground-truth quality
    w_idx: np.ndarray        # (N,) preferred index
    l_idx: np.ndarray        # (N,) dispreferred index


def generate_dataset(
    n_prompts: int,
    k_cands: int,
    dim: int,
    noise_rate: float = 0.0,
    length_confound: float = 0.0,
    seed: int = 0,
) -> Tuple[PrefDataset, np.ndarray]:
    """Generate synthetic prompts with K candidates; dim-1 is length feature."""
    if not (0.0 <= noise_rate <= 0.5):
        raise ValueError("noise_rate must be in [0, 0.5]")
    rng = np.random.default_rng(seed)
    phi = rng.normal(0.0, 1.0, size=(n_prompts, k_cands, dim))
    # Explicit length in [10, 60] and standardized last feature = length_z
    lengths = rng.uniform(10.0, 60.0, size=(n_prompts, k_cands))
    length_z = (lengths - 35.0) / 14.5
    phi[:, :, -1] = length_z

    # True quality depends ONLY on semantic dims 0..dim-2, NOT on length
    w_true = np.zeros(dim, dtype=float)
    w_true[:-1] = rng.normal(0.0, 1.0, size=dim - 1)
    w_true[:-1] /= (np.linalg.norm(w_true[:-1]) + 1e-12)
    true_rewards = np.einsum("nkd,d->nk", phi, w_true)

    # Observed annotator score may include spurious length bias
    obs_scores = true_rewards + length_confound * length_z

    # Sample two distinct candidates per prompt
    c1 = rng.integers(0, k_cands, size=n_prompts)
    c2 = (c1 + rng.integers(1, k_cands, size=n_prompts)) % k_cands
    s1 = obs_scores[np.arange(n_prompts), c1]
    s2 = obs_scores[np.arange(n_prompts), c2]
    prefer_1 = s1 >= s2
    flips = rng.random(n_prompts) < noise_rate
    prefer_1 = np.where(flips, ~prefer_1, prefer_1)
    w_idx = np.where(prefer_1, c1, c2)
    l_idx = np.where(prefer_1, c2, c1)
    return PrefDataset(phi=phi, lengths=lengths, true_rewards=true_rewards, w_idx=w_idx, l_idx=l_idx), w_true


def policy_logprobs(theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
    logits = np.einsum("nkd,d->nk", phi, theta)
    return _log_softmax(logits)


def evaluate_policy(theta: np.ndarray, theta_ref: np.ndarray, ds: PrefDataset) -> Dict[str, float]:
    logp = policy_logprobs(theta, ds.phi)
    logp_ref = policy_logprobs(theta_ref, ds.phi)
    p = np.exp(logp)
    p_ref = np.exp(logp_ref)
    kl = float(np.mean(np.sum(p * (logp - logp_ref), axis=-1)))
    exp_reward = float(np.mean(np.sum(p * ds.true_rewards, axis=-1)))
    ref_reward = float(np.mean(np.sum(p_ref * ds.true_rewards, axis=-1)))
    # Win-rate of greedy/sampled policy action vs ref expected reward
    best_a = np.argmax(logp, axis=-1)
    best_ref = np.argmax(logp_ref, axis=-1)
    r_pol = ds.true_rewards[np.arange(len(best_a)), best_a]
    r_ref = ds.true_rewards[np.arange(len(best_ref)), best_ref]
    win_rate = float(np.mean((r_pol > r_ref).astype(float) + 0.5 * (r_pol == r_ref).astype(float)))
    mean_len = float(np.mean(np.sum(p * ds.lengths, axis=-1)))
    return {
        "win_rate": win_rate,
        "reward_gain": exp_reward - ref_reward,
        "kl": kl,
        "mean_len": mean_len,
    }


def _grad_logp_selected(phi: np.ndarray, logp: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """Gradient of log pi_theta(y_idx | x) w.r.t. theta, shape (N, D)."""
    p = np.exp(logp)
    expected_phi = np.einsum("nk,nkd->nd", p, phi)
    chosen_phi = phi[np.arange(len(idx)), idx]
    return chosen_phi - expected_phi


def train_preference_model(
    method: str,
    ds: PrefDataset,
    theta_ref: np.ndarray,
    beta: float = 0.5,
    lr: float = 0.25,
    steps: int = 160,
    simpo_gamma: float = 0.2,
) -> np.ndarray:
    """Optimize theta with exact analytical gradients for DPO, IPO, KTO, or SimPO."""
    if method not in {"DPO", "IPO", "KTO", "SimPO"}:
        raise ValueError(f"Unknown method: {method}")
    theta = theta_ref.copy()
    n_idx = np.arange(len(ds.w_idx))
    logp_ref = policy_logprobs(theta_ref, ds.phi)
    ref_w = logp_ref[n_idx, ds.w_idx]
    ref_l = logp_ref[n_idx, ds.l_idx]
    len_w = ds.lengths[n_idx, ds.w_idx] / 35.0
    len_l = ds.lengths[n_idx, ds.l_idx] / 35.0

    for _ in range(steps):
        logp = policy_logprobs(theta, ds.phi)
        lp_w = logp[n_idx, ds.w_idx]
        lp_l = logp[n_idx, ds.l_idx]
        g_w = _grad_logp_selected(ds.phi, logp, ds.w_idx)
        g_l = _grad_logp_selected(ds.phi, logp, ds.l_idx)

        if method == "DPO":
            margin = beta * ((lp_w - ref_w) - (lp_l - ref_l))
            coeff = -beta * (1.0 - _sigmoid(margin))  # d/d(diff) of -log(sigmoid(margin))
            grad = np.mean(coeff[:, None] * (g_w - g_l), axis=0)
        elif method == "IPO":
            diff = (lp_w - ref_w) - (lp_l - ref_l)
            target = 1.0 / (2.0 * beta)
            coeff = 2.0 * (diff - target)
            grad = np.mean(coeff[:, None] * (g_w - g_l), axis=0)
        elif method == "KTO":
            # Kahneman-Tversky loss with stop-grad KL baseline z0
            p = np.exp(logp)
            z0 = float(np.mean(np.sum(p * (logp - logp_ref), axis=-1)))
            v_w = beta * ((lp_w - ref_w) - z0)
            v_l = beta * (z0 - (lp_l - ref_l))
            s_w = _sigmoid(v_w)
            s_l = _sigmoid(v_l)
            # L_KTO = (1 - sigmoid(v_w)) + (1 - sigmoid(v_l))
            # d/dtheta = -beta * s_w*(1-s_w)*g_w + beta * s_l*(1-s_l)*g_l
            gw_coeff = -beta * s_w * (1.0 - s_w)
            gl_coeff = beta * s_l * (1.0 - s_l)
            grad = np.mean(gw_coeff[:, None] * g_w + gl_coeff[:, None] * g_l, axis=0)
        else:  # SimPO: length-normalized reference-free margin loss
            norm_w = lp_w / len_w
            norm_l = lp_l / len_l
            margin = beta * (norm_w - norm_l) - simpo_gamma
            coeff = -beta * (1.0 - _sigmoid(margin))
            grad = np.mean(coeff[:, None] * (g_w / len_w[:, None] - g_l / len_l[:, None]), axis=0)

        theta = theta - lr * grad
    return theta
