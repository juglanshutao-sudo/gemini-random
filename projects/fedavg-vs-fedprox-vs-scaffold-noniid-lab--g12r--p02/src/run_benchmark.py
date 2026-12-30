"""V2 Benchmark for P02: FedAvg vs FedProx vs SCAFFOLD under Partial Participation & Non-IID Drift."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from fl_algorithms import make_noniid_classification, run_federated

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    seeds = list(range(8))
    methods = ["centralized", "scaffold", "fedprox", "fedavg"]
    labels = {"centralized": "Centralized", "scaffold": "SCAFFOLD (2x comm)", "fedprox": "FedProx (mu=0.05)", "fedavg": "FedAvg"}
    colors = {"centralized": "#222222", "scaffold": "#2ca02c", "fedprox": "#ff7f0e", "fedavg": "#d62728"}
    lr = 0.12
    mu = 0.05
    part_frac = 0.4  # 4/10 clients per round

    # Panel 1: Convergence over 45 rounds (alpha=0.05, E=12, partial participation 4/10)
    rounds = 45
    conv = {m: [] for m in methods}
    comm = {}
    for m in methods:
        for s in seeds:
            clients, _, _, X_te, y_te = make_noniid_classification(alpha=0.05, seed=s)
            res = run_federated(clients, X_te, y_te, method=m, rounds=rounds, local_steps=12, lr=lr, mu=mu, participation_frac=part_frac, seed=s)
            conv[m].append(res["acc_history"])
            comm[m] = res["comm_floats"]

    conv_summary = {
        m: {
            "mean": np.mean(conv[m], axis=0).tolist(),
            "sd": np.std(conv[m], axis=0).tolist(),
            "comm_floats": comm[m],
        }
        for m in methods
    }

    # Panel 2: Dirichlet heterogeneity alpha sweep (E=12, 40 rounds)
    alphas = [10.0, 1.0, 0.3, 0.1, 0.05]
    alpha_sweep = []
    for a in alphas:
        row = {"alpha": a}
        for m in methods:
            vals = []
            for s in seeds:
                clients, _, _, X_te, y_te = make_noniid_classification(alpha=a, seed=s)
                res = run_federated(clients, X_te, y_te, method=m, rounds=40, local_steps=12, lr=lr, mu=mu, participation_frac=part_frac, seed=s)
                vals.append(res["final_acc"])
            row[m] = {"mean": float(np.mean(vals)), "sd": float(np.std(vals))}
        alpha_sweep.append(row)

    # Panels 3 & 4: Local steps E sweep with FIXED TOTAL GRADIENT BUDGET (rounds * E = 360)
    total_budget = 360
    es = [2, 6, 12, 24, 36]
    e_sweep = []
    for E in es:
        r_e = total_budget // E
        row = {"E": E, "rounds": r_e}
        for m in methods:
            accs, drifts = [], []
            for s in seeds:
                clients, _, _, X_te, y_te = make_noniid_classification(alpha=0.05, seed=s)
                res = run_federated(clients, X_te, y_te, method=m, rounds=r_e, local_steps=E, lr=lr, mu=mu, participation_frac=part_frac, seed=s)
                accs.append(res["final_acc"])
                drifts.append(res["drift_mean"])
            row[m] = {
                "acc_mean": float(np.mean(accs)),
                "acc_sd": float(np.std(accs)),
                "drift_mean": float(np.mean(drifts)),
                "drift_sd": float(np.std(drifts)),
            }
        e_sweep.append(row)

    payload = {
        "metadata": {
            "n_seeds": len(seeds),
            "seeds": seeds,
            "n_clients": 10,
            "participation_frac": part_frac,
            "num_classes": 5,
            "chance_baseline": 0.20,
            "lr": lr,
            "fedprox_mu": mu,
            "fixed_step_budget": total_budget,
        },
        "convergence_alpha005_E12": conv_summary,
        "alpha_sweep": alpha_sweep,
        "e_sweep_fixed_budget": e_sweep,
    }
    (RESULTS_DIR / "fl_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 2x2 figure with data-driven zoomed y-axes AND dedicated Client Drift panel
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)

    # Panel 1: Convergence
    ax = axes[0, 0]
    xs = np.arange(1, rounds + 1)
    for m in methods:
        mu_c = np.array(conv_summary[m]["mean"]) * 100
        sd_c = np.array(conv_summary[m]["sd"]) * 100
        ls = "--" if m == "centralized" else "-"
        ax.plot(xs, mu_c, ls=ls, lw=2.2, color=colors[m], label=labels[m])
        ax.fill_between(xs, mu_c - sd_c, mu_c + sd_c, color=colors[m], alpha=0.14)
    ax.set_xlabel("Communication Round (4/10 clients sampled/round)")
    ax.set_ylabel("Test Accuracy (%)")
    ax.set_title("Convergence under Severe Non-IID (alpha=0.05, E=12)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="lower right")

    # Panel 2: Heterogeneity Sweep (reversed log x-axis, zoomed y-axis)
    ax = axes[0, 1]
    ax_vals = [r["alpha"] for r in alpha_sweep]
    all_a_vals = []
    for m in methods:
        y_m = [r[m]["mean"] * 100 for r in alpha_sweep]
        y_s = [r[m]["sd"] * 100 for r in alpha_sweep]
        all_a_vals.extend([v - s for v, s in zip(y_m, y_s)] + [v + s for v, s in zip(y_m, y_s)])
        ls = "--" if m == "centralized" else "-"
        ax.errorbar(ax_vals, y_m, yerr=y_s, marker="o", ls=ls, lw=2.0, capsize=3, color=colors[m], label=labels[m])
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_xticks(ax_vals)
    ax.set_xticklabels([str(a) for a in ax_vals])
    ax.set_ylim(max(20, min(all_a_vals) - 3.0), min(100, max(all_a_vals) + 2.5))
    ax.set_xlabel("Dirichlet alpha (log, right = more heterogeneous)")
    ax.set_ylabel("Final Test Accuracy (%)")
    ax.set_title("Robustness to Label Heterogeneity (40 Rounds, E=12)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="lower left")

    # Panel 3: Accuracy vs Local Steps E under Fixed Total Budget
    ax = axes[1, 0]
    ev = [r["E"] for r in e_sweep]
    all_e_vals = []
    for m in methods:
        y_m = [r[m]["acc_mean"] * 100 for r in e_sweep]
        y_s = [r[m]["acc_sd"] * 100 for r in e_sweep]
        all_e_vals.extend([v - s for v, s in zip(y_m, y_s)] + [v + s for v, s in zip(y_m, y_s)])
        ls = "--" if m == "centralized" else "-"
        ax.errorbar(ev, y_m, yerr=y_s, marker="s", ls=ls, lw=2.0, capsize=3, color=colors[m], label=labels[m])
    ax.set_ylim(max(20, min(all_e_vals) - 3.0), min(100, max(all_e_vals) + 2.5))
    ax.set_xlabel("Local SGD Steps E (Fixed Total Budget: Rounds x E = 360)")
    ax.set_ylabel("Final Test Accuracy (%)")
    ax.set_title("Client Drift Accuracy Penalty vs Local Steps E (alpha=0.05)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="lower left")

    # Panel 4: Client Drift ||theta_k - theta|| vs Local Steps E
    ax = axes[1, 1]
    for m in ["scaffold", "fedprox", "fedavg"]:
        y_d = [r[m]["drift_mean"] for r in e_sweep]
        y_ds = [r[m]["drift_sd"] for r in e_sweep]
        ax.errorbar(ev, y_d, yerr=y_ds, marker="^", lw=2.2, capsize=3, color=colors[m], label=labels[m])
    ax.set_xlabel("Local SGD Steps E (alpha=0.05, 4/10 participation)")
    ax.set_ylabel("Mean Client Parameter Drift ||W_k - W_global||_2")
    ax.set_title("Direct Client Drift Measurement Across Local Steps E")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Federated Learning Non-IID Client-Drift Benchmark (8 Seeds, 10 Clients, 40% Participation, Chance=20%)", fontsize=13.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(RESULTS_DIR / "fl_benchmark.png")
    plt.close(fig)

    a005 = alpha_sweep[-1]
    print(
        f"P02 V2 done: alpha=0.05 -> Cent={a005['centralized']['mean']*100:.1f}%, "
        f"SCAFFOLD={a005['scaffold']['mean']*100:.1f}%, FedProx={a005['fedprox']['mean']*100:.1f}%, "
        f"FedAvg={a005['fedavg']['mean']*100:.1f}%"
    )


if __name__ == "__main__":
    main()
