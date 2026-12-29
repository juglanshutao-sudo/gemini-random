"""Tabular RL environments (Deterministic & Slippery CliffWalk, Maximization-Bias MDP) and TD control agents."""
from __future__ import annotations

import numpy as np


def argmax_random(vals: np.ndarray, rng: np.random.Generator) -> int:
    max_v = np.max(vals)
    best = np.flatnonzero(np.isclose(vals, max_v, atol=1e-12))
    return int(rng.choice(best))


def eps_greedy(q_row: np.ndarray, n_valid: int, eps: float, rng: np.random.Generator) -> int:
    if rng.random() < eps:
        return int(rng.integers(0, n_valid))
    return argmax_random(q_row[:n_valid], rng)


class CliffWalkEnv:
    """4x12 CliffWalk grid (Sutton & Barto) with optional wind/slip probability."""

    ROWS, COLS = 4, 12
    START = (3, 0)
    GOAL = (3, 11)
    ACTIONS = [(-1, 0), (0, 1), (1, 0), (0, -1)]

    def __init__(self, slip_prob: float = 0.0):
        if not (0.0 <= slip_prob <= 1.0):
            raise ValueError("slip_prob must be in [0, 1]")
        self.slip_prob = slip_prob
        self.n_states = self.ROWS * self.COLS
        self.n_actions = 4

    def _idx(self, pos: tuple[int, int]) -> int:
        return pos[0] * self.COLS + pos[1]

    def reset(self) -> int:
        self.pos = self.START
        return self._idx(self.pos)

    def step(self, action: int, rng: np.random.Generator) -> tuple[int, float, bool, bool]:
        if self.slip_prob > 0.0 and rng.random() < self.slip_prob:
            action = int(rng.integers(0, self.n_actions))
        dr, dc = self.ACTIONS[action]
        nr = min(max(self.pos[0] + dr, 0), self.ROWS - 1)
        nc = min(max(self.pos[1] + dc, 0), self.COLS - 1)
        fell = False
        if nr == 3 and 1 <= nc <= 10:
            self.pos = self.START
            reward = -100.0
            done = False
            fell = True
        elif (nr, nc) == self.GOAL:
            self.pos = (nr, nc)
            reward = -1.0
            done = True
        else:
            self.pos = (nr, nc)
            reward = -1.0
            done = False
        return self._idx(self.pos), reward, done, fell


class MaxBiasEnv:
    """Sutton & Barto Example 6.7 Maximization-Bias MDP."""

    STATE_A = 0
    STATE_B = 1
    TERMINAL = 2

    def __init__(self, n_b_actions: int = 10, b_mean: float = -0.1, b_std: float = 1.0):
        if n_b_actions < 2:
            raise ValueError("n_b_actions must be >= 2")
        self.n_b_actions = n_b_actions
        self.b_mean = b_mean
        self.b_std = b_std
        self.n_states = 3
        self.n_actions = n_b_actions

    def valid_actions(self, state: int) -> int:
        return 2 if state == self.STATE_A else self.n_b_actions

    def reset(self) -> int:
        self.state = self.STATE_A
        return self.state

    def step(self, action: int, rng: np.random.Generator) -> tuple[int, float, bool]:
        if self.state == self.STATE_A:
            if action == 0:
                self.state = self.TERMINAL
                return self.state, 0.0, True
            self.state = self.STATE_B
            return self.state, 0.0, False
        reward = float(rng.normal(self.b_mean, self.b_std))
        self.state = self.TERMINAL
        return self.state, reward, True


def evaluate_greedy_cliff(Q: np.ndarray, slip_prob: float = 0.0, n_eval: int = 20, seed: int = 999) -> float:
    rng = np.random.default_rng(seed)
    env = CliffWalkEnv(slip_prob=slip_prob)
    rets = []
    for _ in range(n_eval):
        s = env.reset()
        tot = 0.0
        for _ in range(200):
            a = argmax_random(Q[s], rng)
            s, r, done, _ = env.step(a, rng)
            tot += r
            if done:
                break
        rets.append(tot)
    return float(np.mean(rets))


def run_cliffwalk(
    algo: str,
    episodes: int = 500,
    alpha: float = 0.1,
    gamma: float = 1.0,
    eps: float = 0.1,
    slip_prob: float = 0.0,
    seed: int = 0,
) -> dict:
    if not (0.0 <= eps <= 1.0) or alpha <= 0.0:
        raise ValueError("Invalid eps or alpha")
    rng = np.random.default_rng(seed)
    env = CliffWalkEnv(slip_prob=slip_prob)
    Q1 = np.zeros((env.n_states, env.n_actions))
    Q2 = np.zeros((env.n_states, env.n_actions))
    returns = np.zeros(episodes)
    falls = 0
    timeouts = 0

    for ep in range(episodes):
        s = env.reset()
        a = eps_greedy(Q1[s] + Q2[s] if algo == "Double-Q" else Q1[s], env.n_actions, eps, rng)
        ep_ret = 0.0
        done = False
        for _ in range(500):
            ns, r, done, fell = env.step(a, rng)
            ep_ret += r
            if fell:
                falls += 1
            if algo == "Q-Learning":
                target = r if done else r + gamma * np.max(Q1[ns])
                Q1[s, a] += alpha * (target - Q1[s, a])
                na = eps_greedy(Q1[ns], env.n_actions, eps, rng) if not done else 0
            elif algo == "Double-Q":
                if rng.random() < 0.5:
                    best_a = argmax_random(Q1[ns], rng)
                    target = r if done else r + gamma * Q2[ns, best_a]
                    Q1[s, a] += alpha * (target - Q1[s, a])
                else:
                    best_a = argmax_random(Q2[ns], rng)
                    target = r if done else r + gamma * Q1[ns, best_a]
                    Q2[s, a] += alpha * (target - Q2[s, a])
                na = eps_greedy(Q1[ns] + Q2[ns], env.n_actions, eps, rng) if not done else 0
            elif algo == "SARSA":
                na = eps_greedy(Q1[ns], env.n_actions, eps, rng) if not done else 0
                target = r if done else r + gamma * Q1[ns, na]
                Q1[s, a] += alpha * (target - Q1[s, a])
            elif algo == "Expected-SARSA":
                na = eps_greedy(Q1[ns], env.n_actions, eps, rng) if not done else 0
                if done:
                    exp_q = 0.0
                else:
                    vals = Q1[ns]
                    best = np.flatnonzero(np.isclose(vals, np.max(vals), atol=1e-12))
                    probs = np.full(env.n_actions, eps / env.n_actions)
                    probs[best] += (1.0 - eps) / len(best)
                    exp_q = float(np.dot(probs, vals))
                Q1[s, a] += alpha * (r + gamma * exp_q - Q1[s, a])
            else:
                raise ValueError(algo)
            s, a = ns, na
            if done:
                break
        if not done:
            timeouts += 1
        returns[ep] = ep_ret

    Q_final = 0.5 * (Q1 + Q2) if algo == "Double-Q" else Q1
    greedy_ret = evaluate_greedy_cliff(Q_final, slip_prob=slip_prob, seed=10000 + seed)
    return {"returns": returns, "total_falls": falls, "timeouts": timeouts, "greedy_return": greedy_ret}


def run_maxbias(
    algo: str,
    episodes: int = 300,
    alpha: float = 0.1,
    gamma: float = 1.0,
    eps: float = 0.1,
    seed: int = 0,
) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    env = MaxBiasEnv()
    Q1 = np.zeros((env.n_states, env.n_actions))
    Q2 = np.zeros((env.n_states, env.n_actions))
    left_choices = np.zeros(episodes)
    q_left_est = np.zeros(episodes)

    for ep in range(episodes):
        s = env.reset()
        a = eps_greedy(Q1[s] + Q2[s] if algo == "Double-Q" else Q1[s], env.valid_actions(s), eps, rng)
        if a == 1:
            left_choices[ep] = 1.0
        while True:
            ns, r, done = env.step(a, rng)
            n_val = env.valid_actions(ns) if not done else 1
            if algo == "Q-Learning":
                target = r if done else r + gamma * np.max(Q1[ns, :n_val])
                Q1[s, a] += alpha * (target - Q1[s, a])
                na = eps_greedy(Q1[ns], n_val, eps, rng) if not done else 0
            elif algo == "Double-Q":
                if rng.random() < 0.5:
                    best_a = argmax_random(Q1[ns, :n_val], rng) if not done else 0
                    target = r if done else r + gamma * Q2[ns, best_a]
                    Q1[s, a] += alpha * (target - Q1[s, a])
                else:
                    best_a = argmax_random(Q2[ns, :n_val], rng) if not done else 0
                    target = r if done else r + gamma * Q1[ns, best_a]
                    Q2[s, a] += alpha * (target - Q2[s, a])
                na = eps_greedy(Q1[ns] + Q2[ns], n_val, eps, rng) if not done else 0
            elif algo == "SARSA":
                na = eps_greedy(Q1[ns], n_val, eps, rng) if not done else 0
                target = r if done else r + gamma * Q1[ns, na]
                Q1[s, a] += alpha * (target - Q1[s, a])
            elif algo == "Expected-SARSA":
                na = eps_greedy(Q1[ns], n_val, eps, rng) if not done else 0
                if done:
                    exp_q = 0.0
                else:
                    vals = Q1[ns, :n_val]
                    best = np.flatnonzero(np.isclose(vals, np.max(vals), atol=1e-12))
                    probs = np.full(n_val, eps / n_val)
                    probs[best] += (1.0 - eps) / len(best)
                    exp_q = float(np.dot(probs, vals))
                Q1[s, a] += alpha * (r + gamma * exp_q - Q1[s, a])
            else:
                raise ValueError(algo)
            s, a = ns, na
            if done:
                break
        q_left_est[ep] = 0.5 * (Q1[0, 1] + Q2[0, 1]) if algo == "Double-Q" else Q1[0, 1]

    return {"left_choices": left_choices, "q_left_est": q_left_est}
