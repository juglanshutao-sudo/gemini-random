import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def project_simplex(v: np.ndarray) -> np.ndarray:
    # Duchi et al. (2008) exact Euclidean projection onto the probability simplex
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    ind = np.arange(1, len(v) + 1)
    cond = u - cssv / ind > 0
    rho = ind[cond][-1]
    theta = cssv[cond][-1] / float(rho)
    return np.maximum(v - theta, 0.0)


def project_simplex_weighted(v: np.ndarray, diag_weights: np.ndarray) -> np.ndarray:
    # Exact Mahalanobis projection argmin_{x in Delta} sum_i d_i (x_i - v_i)^2 via bisection on multiplier lambda
    # Optimal x_i(lam) = max(0, v_i - lam / d_i)
    inv_d = 1.0 / np.maximum(diag_weights, 1e-12)
    lo = float(np.min(v * diag_weights)) - float(np.max(diag_weights))
    hi = float(np.max(v * diag_weights))
    for _ in range(55):
        mid = 0.5 * (lo + hi)
        s = float(np.sum(np.maximum(v - mid * inv_d, 0.0)))
        if s > 1.0:
            lo = mid
        else:
            hi = mid
    x = np.maximum(v - 0.5 * (lo + hi) * inv_d, 0.0)
    tot = float(np.sum(x))
    return x / tot if tot > 0 else np.full_like(v, 1.0 / len(v))


def generate_loss_sequence(T: int, d: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    # Linear losses l_t in [0, 1]^d over the simplex Delta_d
    if regime == "stationary_sparse":
        probs = np.linspace(0.65, 0.15, d)
        probs[0] = 0.08
        L = rng.binomial(1, probs, size=(T, d)).astype(np.float64)
        # Sparse coordinate scaling
        mask = rng.random((T, d)) < 0.25
        L = L * mask
        return L
    elif regime == "heteroscedastic_features":
        scales = np.geomspace(1.0, 0.05, d)
        base = rng.uniform(0.0, 1.0, size=(T, d)) * scales
        base[:, -1] *= 0.2  # best arm has low scale
        return base
    elif regime == "regime_shift":
        L = rng.uniform(0.2, 0.9, size=(T, d))
        L[: T // 2, 0] = rng.uniform(0.0, 0.15, size=T // 2)
        L[T // 2 :, 1] = rng.uniform(0.0, 0.15, size=T - T // 2)
        return L
    else:  # dense_adversarial_oscillating
        t = np.arange(T)[:, None]
        phases = np.linspace(0.0, math.pi, d)[None, :]
        L = 0.5 + 0.45 * np.sin(0.04 * t + phases)
        L[:, 2] *= 0.35
        L += rng.uniform(0.0, 0.05, size=(T, d))
        return L


def run_ogd(L: np.ndarray, eta0: float = 0.6) -> np.ndarray:
    T, d = L.shape
    w = np.full(d, 1.0 / d)
    losses = np.zeros(T)
    for t in range(T):
        g = L[t]
        losses[t] = float(np.dot(w, g))
        eta = eta0 / math.sqrt(t + 1.0)
        w = project_simplex(w - eta * g)
    return losses


def run_adagrad(L: np.ndarray, eta: float = 0.35, eps: float = 1e-6) -> np.ndarray:
    T, d = L.shape
    w = np.full(d, 1.0 / d)
    G = np.full(d, eps)
    losses = np.zeros(T)
    for t in range(T):
        g = L[t]
        losses[t] = float(np.dot(w, g))
        G += g * g
        diag_h = np.sqrt(G)
        w = project_simplex_weighted(w - (eta / diag_h) * g, diag_h)
    return losses


def run_ftrl_proximal(L: np.ndarray, alpha: float = 0.35, beta: float = 1.0, l1: float = 0.005) -> np.ndarray:
    # McMahan (2011/2017) FTRL-Proximal on the simplex
    T, d = L.shape
    w = np.full(d, 1.0 / d)
    z = np.zeros(d)
    n = np.zeros(d)
    losses = np.zeros(T)
    for t in range(T):
        g = L[t]
        losses[t] = float(np.dot(w, g))
        sigma = (np.sqrt(n + g * g) - np.sqrt(n)) / alpha
        z += g - sigma * w
        n += g * g
        # Closed-form proximal coordinate update then simplex projection
        denom = (beta + np.sqrt(n)) / alpha
        raw = -np.sign(z) * np.maximum(np.abs(z) - l1, 0.0) / np.maximum(denom, 1e-12)
        w = project_simplex_weighted(raw, denom)
    return losses


def run_exponentiated_gradient(L: np.ndarray, eta0: float = 0.8) -> np.ndarray:
    # Kivinen-Warmuth (1997) / Hedge over simplex
    T, d = L.shape
    log_w = np.zeros(d)
    losses = np.zeros(T)
    for t in range(T):
        m = np.max(log_w)
        w = np.exp(log_w - m)
        w /= np.sum(w)
        g = L[t]
        losses[t] = float(np.dot(w, g))
        eta = eta0 * math.sqrt(math.log(max(d, 2)) / (t + 1.0))
        log_w -= eta * g
    return losses


def run_benchmark(seeds=(11, 23, 37, 53, 71), T: int = 800, d: int = 24):
    regimes = ["stationary_sparse", "heteroscedastic_features", "regime_shift", "oscillating_adversarial"]
    methods = {
        "OGD": run_ogd,
        "AdaGrad": run_adagrad,
        "FTRL-Proximal": run_ftrl_proximal,
        "ExpGrad": run_exponentiated_gradient,
    }
    results = {}
    sample_regret_curves = {}

    for reg in regimes:
        stats = {m: {"final_regret": [], "ms": []} for m in methods}
        for s_idx, seed in enumerate(seeds):
            rng = np.random.default_rng(seed)
            L = generate_loss_sequence(T, d, reg, rng)
            best_fixed_cum = np.min(np.cumsum(L, axis=0), axis=1)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                losses = fn(L)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cum_regret = np.cumsum(losses) - best_fixed_cum
                stats[m]["final_regret"].append(float(cum_regret[-1]))
                stats[m]["ms"].append(dt_ms)
                if s_idx == 0 and reg == "heteroscedastic_features":
                    sample_regret_curves[m] = cum_regret

        results[reg] = {
            m: {
                "final_regret_mean": round(float(np.mean(v["final_regret"])), 3),
                "final_regret_std": round(float(np.std(v["final_regret"])), 3),
                "avg_regret_per_step": round(float(np.mean(v["final_regret"])) / T, 5),
                "runtime_ms": round(float(np.mean(v["ms"])), 2),
            }
            for m, v in stats.items()
        }
    return results, sample_regret_curves


def plot_results(results: dict, curves: dict, out_png: Path):
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=150)
    methods = ["OGD", "AdaGrad", "FTRL-Proximal", "ExpGrad"]
    colors = {"OGD": "#2563eb", "AdaGrad": "#059669", "FTRL-Proximal": "#7c3aed", "ExpGrad": "#d97706"}
    reg_names = list(results.keys())
    x = np.arange(len(reg_names))
    w = 0.19

    for idx, m in enumerate(methods):
        means = [results[r][m]["final_regret_mean"] for r in reg_names]
        stds = [results[r][m]["final_regret_std"] for r in reg_names]
        axes[0].bar(x + (idx - 1.5) * w, means, width=w, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.9)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Stationary\nSparse", "Hetero-\nscedastic", "Regime\nShift", "Oscillating\nAdversarial"], fontsize=9)
    axes[0].set_ylabel("Cumulative Regret R(T) (lower is better)")
    axes[0].set_title("Final Cumulative Regret Across 4 Regimes (T=800, d=24)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8)

    for m in methods:
        axes[1].plot(curves[m], lw=2.0, label=m, color=colors[m])
    axes[1].set_xlabel("Round t")
    axes[1].set_ylabel("Cumulative Regret R(t)")
    axes[1].set_title("Regret Trajectory on Heteroscedastic Features")
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=8.5)

    fig.suptitle("Online Convex Optimization Regret Benchmark: OGD vs AdaGrad vs FTRL-Proximal vs ExpGrad", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, curves = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"T": 800, "d": 24, "seeds": [11, 23, 37, 53, 71], "regimes": results}, f, indent=2)
    plot_results(results, curves, root / "assets" / "benchmark.png")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
