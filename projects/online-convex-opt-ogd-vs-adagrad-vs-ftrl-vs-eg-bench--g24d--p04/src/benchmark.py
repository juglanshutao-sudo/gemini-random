import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def project_simplex(v: np.ndarray) -> np.ndarray:
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    ind = np.arange(1, len(v) + 1)
    cond = u - cssv / ind > 0
    rho = ind[cond][-1]
    theta = cssv[cond][-1] / float(rho)
    return np.maximum(v - theta, 0.0)


def project_simplex_weighted(v: np.ndarray, diag_weights: np.ndarray) -> np.ndarray:
    # Exact O(d log d) sorted-breakpoint Mahalanobis simplex projection:
    # argmin_{x in Delta} sum_i d_i (x_i - v_i)^2  =>  x_i = max(0, v_i - lam / d_i)
    d = np.maximum(diag_weights, 1e-12)
    z = v * d
    order = np.argsort(z)[::-1]
    v_s = v[order]
    inv_d_s = 1.0 / d[order]
    cum_v = np.cumsum(v_s)
    cum_inv = np.cumsum(inv_d_s)
    lam_cand = (cum_v - 1.0) / cum_inv
    # Largest k such that v_s[k] - lam_cand[k] * inv_d_s[k] > 0
    valid = (v_s - lam_cand * inv_d_s) > 0
    k = int(np.nonzero(valid)[0][-1])
    lam = float(lam_cand[k])
    return np.maximum(v - lam / d, 0.0)


def generate_loss_sequence(T: int, d: int, regime: str, rng: np.random.Generator) -> np.ndarray:
    if regime == "stationary_sparse":
        probs = np.linspace(0.65, 0.15, d)
        probs[0] = 0.08
        L = rng.binomial(1, probs, size=(T, d)).astype(np.float64)
        mask = rng.random((T, d)) < 0.25
        return L * mask
    elif regime == "heteroscedastic_features":
        scales = np.geomspace(1.0, 0.05, d)
        base = rng.uniform(0.0, 1.0, size=(T, d)) * scales
        base[:, -1] *= 0.2
        return base
    elif regime == "regime_shift":
        L = rng.uniform(0.2, 0.9, size=(T, d))
        L[: T // 2, 0] = rng.uniform(0.0, 0.15, size=T // 2)
        L[T // 2 :, 1] = rng.uniform(0.0, 0.15, size=T - T // 2)
        return L
    elif regime == "oscillating_adversarial":
        t = np.arange(T)[:, None]
        phases = np.linspace(0.0, 2.0 * math.pi, d, endpoint=False)[None, :]
        L = 0.5 + 0.45 * np.sin(0.05 * t + phases) + rng.uniform(0.0, 0.05, size=(T, d))
        return L
    else:
        raise ValueError(f"Unknown regime: {regime}")


def run_ogd(L: np.ndarray, eta0: float = 0.6) -> np.ndarray:
    T, d = L.shape
    w = np.full(d, 1.0 / d)
    losses = np.zeros(T)
    for t in range(T):
        g = L[t]
        losses[t] = float(np.dot(w, g))
        w = project_simplex(w - (eta0 / math.sqrt(t + 1.0)) * g)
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


def run_ftrl_proximal(L: np.ndarray, alpha: float = 0.35, beta: float = 1.0) -> np.ndarray:
    # Exact FTRL-Proximal on the probability simplex (L1 norm is constant = 1 on Delta_d)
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
        denom = (beta + np.sqrt(n)) / alpha
        w = project_simplex_weighted(-z / np.maximum(denom, 1e-12), denom)
    return losses


def run_exponentiated_gradient(L: np.ndarray, eta0: float = 1.0) -> np.ndarray:
    # Hedge / Exponentiated Gradient with anytime rate eta_t = eta0 * sqrt(ln(d) / t)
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


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139, 151, 163, 179, 191, 199), T: int = 800, d: int = 24):
    regimes = ["stationary_sparse", "heteroscedastic_features", "regime_shift", "oscillating_adversarial"]
    methods = {
        "OGD": run_ogd,
        "AdaGrad": run_adagrad,
        "FTRL-Proximal": run_ftrl_proximal,
        "ExpGrad": run_exponentiated_gradient,
    }
    results = {}
    trajectories = {}

    for reg in regimes:
        stats = {m: {"static_reg": [], "dyn_reg": [], "ms": [], "traj": []} for m in methods}
        comp_losses = []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            L = generate_loss_sequence(T, d, reg, rng)
            best_fixed_cum = np.min(np.cumsum(L, axis=0), axis=1)
            comp_losses.append(float(best_fixed_cum[-1]))
            if reg == "regime_shift":
                # Piecewise-optimal switching comparator: arm 0 on [0, T/2), arm 1 on [T/2, T)
                dyn_comp = float(np.sum(L[: T // 2, 0]) + np.sum(L[T // 2 :, 1]))
            else:
                dyn_comp = float(best_fixed_cum[-1])
            for m, fn in methods.items():
                t0 = time.perf_counter()
                losses = fn(L)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cum_regret = np.cumsum(losses) - best_fixed_cum
                stats[m]["static_reg"].append(float(cum_regret[-1]))
                stats[m]["dyn_reg"].append(float(np.sum(losses) - dyn_comp))
                stats[m]["ms"].append(dt_ms)
                stats[m]["traj"].append(cum_regret)

        results[reg] = {
            "comparator_loss_mean": round(float(np.mean(comp_losses)), 3),
            "methods": {
                m: {
                    "static_regret_mean": round(float(np.mean(v["static_reg"])), 3),
                    "static_regret_std": round(float(np.std(v["static_reg"])), 3),
                    "dynamic_regret_mean": round(float(np.mean(v["dyn_reg"])), 3),
                    "dynamic_regret_std": round(float(np.std(v["dyn_reg"])), 3),
                    "runtime_median_ms": round(float(np.median(v["ms"])), 2),
                }
                for m, v in stats.items()
            },
        }
        trajectories[reg] = {
            m: (np.mean(v["traj"], axis=0), np.std(v["traj"], axis=0))
            for m, v in stats.items()
        }
    return results, trajectories, list(seeds)


def plot_results(results: dict, trajectories: dict, n_seeds: int, out_png: Path):
    colors = {"OGD": "#0072B2", "AdaGrad": "#009E73", "FTRL-Proximal": "#CC79A7", "ExpGrad": "#E69F00"}
    methods = ["OGD", "AdaGrad", "FTRL-Proximal", "ExpGrad"]

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.6), dpi=150)

    # Panel 1: Non-shift static regret (no axis crush!)
    ns_regs = ["stationary_sparse", "heteroscedastic_features", "oscillating_adversarial"]
    x1 = np.arange(len(ns_regs))
    w = 0.19
    for idx, m in enumerate(methods):
        means = [results[r]["methods"][m]["static_regret_mean"] for r in ns_regs]
        stds = [results[r]["methods"][m]["static_regret_std"] for r in ns_regs]
        axes[0, 0].bar(x1 + (idx - 1.5) * w, means, width=w, yerr=stds, capsize=2.5, color=colors[m], label=m, alpha=0.92)
    axes[0, 0].set_xticks(x1)
    axes[0, 0].set_xticklabels(["Stationary\nSparse", "Hetero-\nscedastic", "Oscillating\nAdversarial"], fontsize=9)
    axes[0, 0].set_ylabel("Static Regret R_static(T) (lower is better)")
    axes[0, 0].set_title(f"Static Regret (Non-Shift Regimes, n={n_seeds} seeds)")
    axes[0, 0].grid(axis="y", alpha=0.3)

    # Panel 2: Regime Shift Dynamic vs Static Regret
    x2 = np.arange(len(methods))
    dyn = [results["regime_shift"]["methods"][m]["dynamic_regret_mean"] for m in methods]
    dyn_sd = [results["regime_shift"]["methods"][m]["dynamic_regret_std"] for m in methods]
    axes[0, 1].bar(x2, dyn, yerr=dyn_sd, capsize=3, color=[colors[m] for m in methods], alpha=0.92)
    axes[0, 1].set_xticks(x2)
    axes[0, 1].set_xticklabels(methods, fontsize=9)
    axes[0, 1].set_ylabel("Dynamic Regret vs Switching Comparator")
    axes[0, 1].set_title("Regime Shift: Dynamic Regret (lower = adapts faster)")
    axes[0, 1].grid(axis="y", alpha=0.3)

    # Panel 3: Heteroscedastic Trajectory with ±1 SD bands
    t = np.arange(len(trajectories["heteroscedastic_features"]["OGD"][0]))
    for m in methods:
        mu, sd = trajectories["heteroscedastic_features"][m]
        axes[1, 0].plot(t, mu, lw=2.0, color=colors[m], label=m)
        axes[1, 0].fill_between(t, mu - sd, mu + sd, color=colors[m], alpha=0.14)
    axes[1, 0].set_xlabel("Round t")
    axes[1, 0].set_ylabel("Static Cumulative Regret R(t)")
    axes[1, 0].set_title("Heteroscedastic Trajectory (mean ± 1 SD)")
    axes[1, 0].grid(alpha=0.3)

    # Panel 4: Regime Shift Trajectory + Runtime badges
    axes[1, 1].axvline(400, color="#111827", ls="--", lw=1.0, label="Shift t=400")
    for m in methods:
        mu, sd = trajectories["regime_shift"][m]
        ms = results["regime_shift"]["methods"][m]["runtime_median_ms"]
        axes[1, 1].plot(t, mu, lw=2.0, color=colors[m], label=f"{m} ({ms:.1f} ms)")
        axes[1, 1].fill_between(t, mu - sd, mu + sd, color=colors[m], alpha=0.12)
    axes[1, 1].set_xlabel("Round t")
    axes[1, 1].set_ylabel("Static Regret R_static(t)")
    axes[1, 1].set_title("Regime Shift Trajectory (Exact O(d log d) Projection)")
    axes[1, 1].grid(alpha=0.3)
    axes[1, 1].legend(fontsize=8, loc="lower left")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=True)
    fig.suptitle("Online Convex Optimization Benchmark V2: OGD vs AdaGrad vs FTRL-Proximal vs ExpGrad", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, trajectories, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"version": "V2", "T": 800, "d": 24, "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, trajectories, len(seeds), root / "assets" / "benchmark.png")
    print("P04 V2 done")


if __name__ == "__main__":
    main()
