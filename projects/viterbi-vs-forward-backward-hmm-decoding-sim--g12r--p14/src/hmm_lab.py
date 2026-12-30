"""Hidden Markov Model Lab: Log-Space Viterbi vs Forward-Backward vs Baum-Welch EM."""
import numpy as np


def _logsumexp(a, axis=-1):
    m = np.max(a, axis=axis, keepdims=True)
    res = m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True))
    return np.squeeze(res, axis=axis)


def viterbi_decode(obs, pi, A, B):
    """Exact log-space Viterbi MAP state sequence decoder."""
    T = len(obs)
    N = len(pi)
    if T == 0:
        raise ValueError("obs must be non-empty")
    log_pi = np.log(np.maximum(pi, 1e-300))
    log_A = np.log(np.maximum(A, 1e-300))
    log_B = np.log(np.maximum(B, 1e-300))

    dp = np.empty((T, N), dtype=np.float64)
    ptr = np.zeros((T, N), dtype=int)
    dp[0] = log_pi + log_B[:, obs[0]]
    for t in range(1, T):
        scores = dp[t - 1][:, None] + log_A
        ptr[t] = np.argmax(scores, axis=0)
        dp[t] = scores[ptr[t], np.arange(N)] + log_B[:, obs[t]]

    path = np.zeros(T, dtype=int)
    path[-1] = int(np.argmax(dp[-1]))
    for t in range(T - 2, -1, -1):
        path[t] = ptr[t + 1, path[t + 1]]
    return path, float(np.max(dp[-1]))


def forward_backward(obs, pi, A, B):
    """Log-space Forward-Backward computing exact log-likelihood and state posteriors gamma(t,i)."""
    T = len(obs)
    N = len(pi)
    if T == 0:
        raise ValueError("obs must be non-empty")
    log_pi = np.log(np.maximum(pi, 1e-300))
    log_A = np.log(np.maximum(A, 1e-300))
    log_B = np.log(np.maximum(B, 1e-300))

    alpha = np.empty((T, N), dtype=np.float64)
    alpha[0] = log_pi + log_B[:, obs[0]]
    for t in range(1, T):
        alpha[t] = _logsumexp(alpha[t - 1][:, None] + log_A, axis=0) + log_B[:, obs[t]]

    beta = np.zeros((T, N), dtype=np.float64)
    for t in range(T - 2, -1, -1):
        beta[t] = _logsumexp(log_A + log_B[:, obs[t + 1]][None, :] + beta[t + 1][None, :], axis=1)

    ll = float(_logsumexp(alpha[-1], axis=0))
    log_gamma = alpha + beta - ll
    gamma = np.exp(log_gamma)
    gamma /= np.sum(gamma, axis=1, keepdims=True)
    return ll, gamma, alpha, beta


def baum_welch(obs, n_states, n_symbols, max_iter=30, tol=1e-5, seed=0):
    """Expectation-Maximization (Baum-Welch) parameter estimation with monotonic log-likelihood."""
    rng = np.random.default_rng(seed)
    pi = rng.dirichlet(np.ones(n_states))
    A = rng.dirichlet(np.ones(n_states), size=n_states)
    B = rng.dirichlet(np.ones(n_symbols), size=n_states)

    lls = []
    T = len(obs)
    for _ in range(max_iter):
        ll, gamma, alpha, beta = forward_backward(obs, pi, A, B)
        lls.append(ll)
        if len(lls) > 1 and lls[-1] - lls[-2] < tol:
            break
        log_A = np.log(np.maximum(A, 1e-300))
        log_B = np.log(np.maximum(B, 1e-300))
        xi_sum = np.zeros((n_states, n_states), dtype=np.float64)
        for t in range(T - 1):
            log_xi = alpha[t][:, None] + log_A + log_B[:, obs[t + 1]][None, :] + beta[t + 1][None, :] - ll
            xi_sum += np.exp(log_xi)
        pi = np.maximum(gamma[0], 1e-12)
        pi /= np.sum(pi)
        A = np.maximum(xi_sum, 1e-12)
        A /= np.sum(A, axis=1, keepdims=True)
        B_new = np.full((n_states, n_symbols), 1e-12, dtype=np.float64)
        for t, o in enumerate(obs):
            B_new[:, o] += gamma[t]
        B = B_new / np.sum(B_new, axis=1, keepdims=True)
    return pi, A, B, lls


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    pi = np.array([0.6, 0.4])
    A = np.array([[0.92, 0.08], [0.10, 0.90]])
    B = np.array([[0.7, 0.2, 0.1], [0.1, 0.3, 0.6]])
    states, obs = [], []
    s = rng.choice(2, p=pi)
    for _ in range(300):
        states.append(s)
        obs.append(int(rng.choice(3, p=B[s])))
        s = int(rng.choice(2, p=A[s]))
    v_path, _ = viterbi_decode(obs, pi, A, B)
    ll, gamma, _, _ = forward_backward(obs, pi, A, B)
    fb_path = np.argmax(gamma, axis=1)
    _, _, _, lls = baum_welch(obs, 2, 3, max_iter=25, seed=1)
    print(f"Viterbi acc={np.mean(v_path==states):.3f} | FB acc={np.mean(fb_path==states):.3f} | BW LL: {lls[0]:.1f} -> {lls[-1]:.1f}")
