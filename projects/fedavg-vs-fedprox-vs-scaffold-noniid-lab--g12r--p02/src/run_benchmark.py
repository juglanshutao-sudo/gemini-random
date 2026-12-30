"""Run Federated Learning Non-IID Client-Drift Benchmark and generate 3-panel figure."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from fl_algorithms import make_federated_classification, run_federated

OUT_DIR = Path(__file__).resolve().parent.parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    seeds = list(range(6))
    methods = ["Centralized", "SCAFFOLD", "FedProx", "FedAvg"]

    # Panel 1: Convergence curves under strong Non-IID (alpha=0.1, E=15)
    rounds = 45
    conv = {m: [] for m in methods}
    drift_curves = {m: [] for m in methods}
    for s in seeds:
        clients, test_data, d, nc = make_federated_classification(n_clients=10, n_samples_per_client=100, alpha=0.1, seed=s)
        for m in methods:
            res = run_federated(m, clients, test_data, d, nc, rounds=rounds, local_steps=15, lr=0.18, mu=0.35, seed=s)
            conv[m].append(res["acc"])
            drift_curves[m].append(res["drift"])

    conv_summary = {
        m: {"mean": np.mean(conv[m], axis=0).tolist(), "sd": np.std(conv[m], axis=0).tolist()}
        for m in methods
    }

    # Panel 2: Heterogeneity sweep (Dirichlet alpha = 10.0, 1.0, 0.3, 0.1, 0.05) at E=15
    alphas = [10.0, 1.0, 0.3, 0.1, 0.05]
    alpha_sweep = {m: [] for m in methods}
    for a in alphas:
        for m in methods:
            vals = []
            for s in seeds:
                clients, test_data, d, nc = make_federated_classification(n_clients=10, n_samples_per_client=100, alpha=a, seed=s)
                res = run_federated(m, clients, test_data, d, nc, rounds=40, local_steps=15, lr=0.18, mu=0.35, seed=s)
                vals.append(res["final_acc"])
            alpha_sweep[m].append({"alpha": a, "mean": float(np.mean(vals)), "sd": float(np.std(vals))})

    # Panel 3: Local steps E sweep (E=1, 5, 10, 20, 30) under alpha=0.1 (final acc & drift)
    es = [1, 5, 10, 20, 30]
    e_sweep = {m: [] for m in methods}
    for E in es:
        for m in methods:
            accs, drfs = [], []
            for s in seeds:
                clients, test_data, d, nc = make_federated_classification(n_clients=10, n_samples_per_client=100, alpha=0.1, seed=s)
                res = run_federated(m, clients, test_data, d, nc, rounds=35, local_steps=E, lr=0.18, mu=0.35, seed=s)
                accs.append(res["final_acc"])
                drfs.append(res["final_drift"])
            e_sweep[m].append({"E": E, "acc_mean": float(np.mean(accs)), "acc_sd": float(np.std(accs)), "drift_mean": float(np.mean(drfs))})

    metrics = {"conv": conv_summary, "alpha_sweep": alpha_sweep, "e_sweep": e_sweep}
    (OUT_DIR / "fl_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Plot 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    styles = {
        "Centralized": ("#111827", None, ":"),
        "SCAFFOLD": ("#2ca02c", "D", "-"),
        "FedProx": ("#1f77b4", "s", "-."),
        "FedAvg": ("#d62728", "o", "--"),
    }

    # Panel 1: Convergence
    ax = axes[0]
    xs = np.arange(1, rounds + 1)
    for m, (col, mk, ls) in styles.items():
        mu_c = np.array(conv_summary[m]["mean"]) * 100.0
        sd_c = np.array(conv_summary[m]["sd"]) * 100.0
        ax.plot(xs, mu_c, color=col, linestyle=ls, lw=2, marker=mk, markevery=6, label=m)
        ax.fill_between(xs, mu_c - sd_c, mu_c + sd_c, color=col, alpha=0.14)
    ax.set_xlabel("Communication Round")
    ax.set_ylabel("Test Accuracy (% mean +/- 1 SD)")
    ax.set_title("Non-IID Convergence (alpha=0.1, E=15)")
    ax.set_ylim(45, 95)
    ax.grid(True, alpha=0.3)

    # Panel 2: Dirichlet Alpha Sweep
    ax = axes[1]
    x_idx = np.arange(len(alphas))
    for m, (col, mk, ls) in styles.items():
        ys = [r["mean"] * 100.0 for r in alpha_sweep[m]]
        esd = [r["sd"] * 100.0 for r in alpha_sweep[m]]
        ax.errorbar(x_idx, ys, yerr=esd, color=col, linestyle=ls, marker=mk or "o", lw=2, capsize=3, label=m)
    ax.set_xticks(x_idx)
    ax.set_xticklabels([str(a) for a in alphas])
    ax.set_xlabel("Dirichlet Concentration alpha (Lower = More Non-IID)")
    ax.set_ylabel("Final Test Accuracy (%)")
    ax.set_title("Robustness to Label Heterogeneity (E=15)")
    ax.set_ylim(60, 95)
    ax.grid(True, alpha=0.3)

    # Panel 3: Local Steps E Sweep
    ax = axes[2]
    for m, (col, mk, ls) in styles.items():
        ys = [r["acc_mean"] * 100.0 for r in e_sweep[m]]
        esd = [r["acc_sd"] * 100.0 for r in e_sweep[m]]
        ax.errorbar(es, ys, yerr=esd, color=col, linestyle=ls, marker=mk or "o", lw=2, capsize=3, label=m)
    ax.set_xticks(es)
    ax.set_xlabel("Local SGD Steps E per Round")
    ax.set_ylabel("Final Test Accuracy (%)")
    ax.set_title("Client Drift vs Local Steps E (alpha=0.1)")
    ax.set_ylim(60, 95)
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.94), fontsize=9.5)
    fig.suptitle("Federated Learning Client-Drift Lab: FedAvg vs FedProx vs SCAFFOLD (6 Seeds, 10 Clients)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT_DIR / "fl_benchmark.png")
    plt.close(fig)
    print(
        "P02 complete (alpha=0.05, E=15):",
        {m: round(alpha_sweep[m][-1]["mean"] * 100, 1) for m in methods},
    )


if __name__ == "__main__":
    main()
