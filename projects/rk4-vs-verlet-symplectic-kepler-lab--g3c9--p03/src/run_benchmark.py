"""Run matched-force-evaluation Kepler integration benchmark (V2) with precession subplot."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from kepler import integrate_orbit

METHODS = ["Euler", "RK4", "VelocityVerlet", "Yoshida4"]
ECCS = [0.1, 0.6, 0.85]


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    runs_e06 = {}
    for ecc in ECCS:
        evals = 360 if ecc < 0.8 else 960
        for m in METHODS:
            res = integrate_orbit(m, ecc=ecc, orbits=50, evals_per_orbit=evals)
            rows.append({
                "ecc": ecc, "method": m,
                "evals_per_orbit": res["evals_per_orbit"],
                "steps_per_orbit": res["steps_per_orbit"],
                "exploded": res["exploded"], "escaped": res["escaped"],
                "max_rel_energy_err": float(f"{res['max_rel_energy_err']:.4e}"),
                "final_rel_energy_err": float(f"{res['final_rel_energy_err']:.4e}"),
                "max_rel_angmom_err": float(f"{res['max_rel_angmom_err']:.4e}"),
                "final_precession_rad": round(float(res["final_precession_rad"]), 6),
            })
            if ecc == 0.6:
                runs_e06[m] = res

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": rows}, f, indent=2)
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8), dpi=150)
    cols = {"Euler": "#95a5a6", "RK4": "#c0392b", "VelocityVerlet": "#2980b9", "Yoshida4": "#16a085"}
    for m in METHODS:
        r = runs_e06[m]
        axes[0].semilogy(r["t_orbits"], np.maximum(np.array(r["rel_e_hist"]), 1e-16), label=m, color=cols[m], linewidth=2.0)
    axes[0].set_xlabel("Completed Orbits"); axes[0].set_ylabel("|ΔE / E₀|")
    axes[0].set_title("Energy Error (360 Evals/Orbit, e=0.6)")
    axes[0].grid(True, which="both", alpha=0.25); axes[0].legend(fontsize=8)

    for m in ["RK4", "VelocityVerlet", "Yoshida4"]:
        r = runs_e06[m]
        axes[1].plot(r["t_orbits"], np.abs(r["prec_hist"]), label=m, color=cols[m], linewidth=2.0)
    axes[1].set_xlabel("Completed Orbits"); axes[1].set_ylabel("Unwrapped |Δω| (rad)")
    axes[1].set_title("Periapsis Precession Trade-Off (e=0.6)")
    axes[1].grid(True, alpha=0.25); axes[1].legend(fontsize=8)

    for m in ["RK4", "VelocityVerlet", "Yoshida4"]:
        tr = runs_e06[m]["traj"]
        axes[2].plot(tr[:, 0], tr[:, 1], label=m, color=cols[m], linewidth=1.6, alpha=0.85)
    axes[2].scatter([0.0], [0.0], color="#f39c12", s=90, zorder=5, label="Central Mass")
    axes[2].set_aspect("equal", adjustable="box")
    axes[2].set_xlabel("x"); axes[2].set_ylabel("y")
    axes[2].set_title("First 5 Orbits Trajectory (e=0.6)")
    axes[2].grid(True, alpha=0.25); axes[2].legend(fontsize=8)

    fig.suptitle("Hamiltonian Kepler Integration (V2): Energy Conservation vs Periapsis Precession", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "kepler_symplectic.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P03 V2 benchmark complete: {len(rows)} rows written.")


if __name__ == "__main__":
    main()
