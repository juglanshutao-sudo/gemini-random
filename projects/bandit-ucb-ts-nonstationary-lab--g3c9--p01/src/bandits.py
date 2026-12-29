"""Non-stationary Multi-Armed Bandit algorithms and environments (V2)."""
from __future__ import annotations
import math
from collections import deque
from dataclasses import dataclass
from typing import Dict, Tuple
import numpy as np


@dataclass
class BanditEnv:
    name: str
    horizon: int
    n_arms: int

    def probs_at(self, t: int) -> np.ndarray:
        raise NotImplementedError


class StationaryEnv(BanditEnv):
    """Stationary control environment to quantify the forgetting penalty (no-free-lunch)."""
    def __init__(self, horizon: int = 2400, n_arms: int = 6):
        super().__init__("stationary_control", horizon, n_arms)
        self.probs = np.array([0.78, 0.45, 0.35, 0.12, 0.20, 0.10])

    def probs_at(self, t: int) -> np.ndarray:
        return self.probs


class AbruptShiftEnv(BanditEnv):
    """Piecewise-stationary Bernoulli bandit with strict sleeper-arm optimal switches."""
    def __init__(self, horizon: int = 2400, n_arms: int = 6):
        super().__init__("abrupt_shift", horizon, n_arms)
        self.regimes = [
            np.array([0.78, 0.45, 0.35, 0.12, 0.20, 0.10]),
            np.array([0.66, 0.40, 0.35, 0.94, 0.20, 0.12]),
            np.array([0.55, 0.35, 0.30, 0.68, 0.25, 0.95]),
        ]
        self.breakpoints = [horizon // 3, 2 * horizon // 3]

    def probs_at(self, t: int) -> np.ndarray:
        if t < self.breakpoints[0]:
            return self.regimes[0]
        if t < self.breakpoints[1]:
            return self.regimes[1]
        return self.regimes[2]


class SinusoidalDriftEnv(BanditEnv):
    """Smoothly drifting Bernoulli bandit where the optimal arm rotates continuously."""
    def __init__(self, horizon: int = 2400, n_arms: int = 6):
        super().__init__("sinusoidal_drift", horizon, n_arms)
        self.phases = np.linspace(0.0, 2.0 * math.pi, n_arms, endpoint=False)
        self.period = horizon / 2.0

    def probs_at(self, t: int) -> np.ndarray:
        return 0.50 + 0.34 * np.sin(2.0 * math.pi * t / self.period + self.phases)


class BanditPolicy:
    name: str = "base"

    def __init__(self, n_arms: int, rng: np.random.Generator):
        self.n_arms = n_arms
        self.rng = rng

    def select(self, t: int) -> int:
        raise NotImplementedError

    def update(self, arm: int, reward: float) -> None:
        raise NotImplementedError


class EpsilonGreedy(BanditPolicy):
    def __init__(self, n_arms: int, rng: np.random.Generator, eps: float = 0.1):
        super().__init__(n_arms, rng)
        self.name = f"EpsGreedy(e={eps})"
        self.eps = eps
        self.counts = np.zeros(n_arms, dtype=np.float64)
        self.values = np.zeros(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        if t < self.n_arms:
            return t
        if self.rng.random() < self.eps:
            return int(self.rng.integers(0, self.n_arms))
        return int(np.argmax(self.values))

    def update(self, arm: int, reward: float) -> None:
        self.counts[arm] += 1.0
        self.values[arm] += (reward - self.values[arm]) / self.counts[arm]


class UCB1(BanditPolicy):
    def __init__(self, n_arms: int, rng: np.random.Generator, c: float = math.sqrt(2.0)):
        super().__init__(n_arms, rng)
        self.name = "UCB1"
        self.c = c
        self.counts = np.zeros(n_arms, dtype=np.float64)
        self.sums = np.zeros(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        if t < self.n_arms:
            return t
        means = self.sums / self.counts
        bonus = self.c * np.sqrt(math.log(t + 1.0) / self.counts)
        return int(np.argmax(means + bonus))

    def update(self, arm: int, reward: float) -> None:
        self.counts[arm] += 1.0
        self.sums[arm] += reward


class DiscountedUCB(BanditPolicy):
    """Garivier & Moulines (2011) Discounted-UCB with configurable B & xi > 0.5."""
    def __init__(self, n_arms: int, rng: np.random.Generator, gamma: float = 0.993, xi: float = 0.6, B: float = 0.5):
        super().__init__(n_arms, rng)
        self.name = f"D-UCB(g={gamma})"
        self.gamma = gamma
        self.xi = xi
        self.B = B
        self.d_counts = np.zeros(n_arms, dtype=np.float64)
        self.d_sums = np.zeros(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        if t < self.n_arms:
            return t
        n_total = max(float(np.sum(self.d_counts)), 2.0)
        safe_counts = np.maximum(self.d_counts, 1e-12)
        means = self.d_sums / safe_counts
        bonus = 2.0 * self.B * np.sqrt(self.xi * math.log(n_total) / safe_counts)
        return int(np.argmax(means + bonus))

    def update(self, arm: int, reward: float) -> None:
        self.d_counts *= self.gamma
        self.d_sums *= self.gamma
        self.d_counts[arm] += 1.0
        self.d_sums[arm] += reward


class SlidingWindowUCB(BanditPolicy):
    """Garivier & Moulines (2011) Sliding-Window UCB with randomized zero-arm tie breaking."""
    def __init__(self, n_arms: int, rng: np.random.Generator, tau: int = 240, xi: float = 0.6):
        super().__init__(n_arms, rng)
        self.name = f"SW-UCB(tau={tau})"
        self.tau = tau
        self.xi = xi
        self.window: deque[Tuple[int, float]] = deque()
        self.w_counts = np.zeros(n_arms, dtype=np.float64)
        self.w_sums = np.zeros(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        if t < self.n_arms:
            return t
        zero_arms = np.where(self.w_counts == 0)[0]
        if len(zero_arms) > 0:
            return int(self.rng.choice(zero_arms))
        n_win = max(len(self.window), 2)
        means = self.w_sums / self.w_counts
        bonus = np.sqrt(self.xi * math.log(n_win) / self.w_counts)
        return int(np.argmax(means + bonus))

    def update(self, arm: int, reward: float) -> None:
        self.window.append((arm, reward))
        self.w_counts[arm] += 1.0
        self.w_sums[arm] += reward
        if len(self.window) > self.tau:
            old_arm, old_rew = self.window.popleft()
            self.w_counts[old_arm] -= 1.0
            self.w_sums[old_arm] -= old_rew


class ThompsonSampling(BanditPolicy):
    def __init__(self, n_arms: int, rng: np.random.Generator):
        super().__init__(n_arms, rng)
        self.name = "TS"
        self.alpha = np.ones(n_arms, dtype=np.float64)
        self.beta = np.ones(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        samples = self.rng.beta(self.alpha, self.beta)
        return int(np.argmax(samples))

    def update(self, arm: int, reward: float) -> None:
        self.alpha[arm] += reward
        self.beta[arm] += (1.0 - reward)


class DiscountedTS(BanditPolicy):
    """Raj & Kalyani (2017) Discounted Thompson Sampling."""
    def __init__(self, n_arms: int, rng: np.random.Generator, gamma: float = 0.993):
        super().__init__(n_arms, rng)
        self.name = f"D-TS(g={gamma})"
        self.gamma = gamma
        self.s = np.zeros(n_arms, dtype=np.float64)
        self.f = np.zeros(n_arms, dtype=np.float64)

    def select(self, t: int) -> int:
        samples = self.rng.beta(self.s + 1.0, self.f + 1.0)
        return int(np.argmax(samples))

    def update(self, arm: int, reward: float) -> None:
        self.s *= self.gamma
        self.f *= self.gamma
        self.s[arm] += reward
        self.f[arm] += (1.0 - reward)


def run_trial(env: BanditEnv, policy_cls, policy_kwargs: Dict, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    policy = policy_cls(env.n_arms, rng, **policy_kwargs)
    cum_regret = np.zeros(env.horizon, dtype=np.float64)
    opt_hits = np.zeros(env.horizon, dtype=np.float64)
    reg = 0.0
    for t in range(env.horizon):
        probs = env.probs_at(t)
        best_arm = int(np.argmax(probs))
        best_p = float(probs[best_arm])
        arm = policy.select(t)
        reward = 1.0 if rng.random() < probs[arm] else 0.0
        policy.update(arm, reward)
        reg += (best_p - float(probs[arm]))
        cum_regret[t] = reg
        opt_hits[t] = 1.0 if arm == best_arm else 0.0
    return cum_regret, opt_hits
