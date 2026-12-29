#!/usr/bin/env python3
"""
2D Ising Model Phase Transition & Critical Slowing Down Lab (P12 - Exploratory R&D)
Compares single-spin Metropolis vs. Wolff single-cluster Monte Carlo dynamics
across temperature sweeps and finite-size scaling near Onsager T_c = 2/ln(1+sqrt(2)).
"""
import argparse
import json
import math
from collections import deque
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

T_CRIT = 2.0 / math.log(1.0 + math.sqrt(2.0))  # ~2.2691853


def lattice_energy(spins: np.ndarray) -> float:
    """Total energy H = -sum_{<i,j>} s_i s_j (each bond counted once, periodic BC)."""
    right = np.roll(spins, -1, axis=1)
    down = np.roll(spins, -1, axis=0)
    return float(-np.sum(spins * (right + down)))


def metropolis_sweep(spins: np.ndarray, beta: float, rng: np.random.Generator) -> int:
    """Checkerboard-vectorized Metropolis sweep (1 sweep = L*L spin update attempts)."""
    L = spins.shape[0]
    assert L % 2 == 0, f"Checkerboard Metropolis requires even L for periodic BC, got L={L}"
    exp_lut = {4: math.exp(-4.0 * beta), 8: math.exp(-8.0 * beta)}
    for parity in (0, 1):
        # Sum of 4 periodic neighbors
        nb = (
            np.roll(spins, 1, axis=0)
            + np.roll(spins, -1, axis=0)
            + np.roll(spins, 1, axis=1)
            + np.roll(spins, -1, axis=1)
        )
        dE = 2 * spins * nb  # values in {-8, -4, 0, 4, 8}
        mask = (np.indices((L, L)).sum(axis=0) & 1) == parity
        rand = rng.random((L, L))
        accept = (dE <= 0) | ((dE == 4) & (rand < exp_lut[4])) | ((dE == 8) & (rand < exp_lut[8]))
        flip = mask & accept
        spins[flip] *= -1
    return L * L


def wolff_cluster_step(spins: np.ndarray, beta: float, rng: np.random.Generator) -> int:
    """Single Wolff cluster flip; returns cluster size (number of spins flipped)."""
    L = spins.shape[0]
    p_add = 1.0 - math.exp(-2.0 * beta)
    r0 = int(rng.integers(0, L))
    c0 = int(rng.integers(0, L))
    target = int(spins[r0, c0])
    spins[r0, c0] = -target  # mark visited by flipping immediately
    q = deque([(r0, c0)])
    flipped = 1

    while q:
        r, c = q.popleft()
        for nr, nc in (((r - 1) % L, c), ((r + 1) % L, c), (r, (c - 1) % L), (r, (c + 1) % L)):
            if spins[nr, nc] == target and rng.random() < p_add:
                spins[nr, nc] = -target
                q.append((nr, nc))
                flipped += 1
    return flipped


def integrated_autocorr_time(series: np.ndarray, max_lag: int = 200) -> float:
    """Sokal automatic window estimator for integrated autocorrelation time tau_int."""
    x = np.asarray(series, dtype=np.float64)
    n = len(x)
    x = x - np.mean(x)
    var = float(np.dot(x, x) / n)
    if var < 1e-12:
        return 0.5
    max_lag = min(max_lag, n // 4)
    tau = 0.5
    for lag in range(1, max_lag + 1):
        rho = float(np.dot(x[:-lag], x[lag:]) / ((n - lag) * var))
        if rho <= 0.0:
            break
        tau += rho
        if lag >= 6.0 * tau:
            break
    return float(tau)


def simulate(
    L: int,
    T: float,
    algo: str,
    n_therm: int,
    n_meas: int,
    seed: int,
) -> Dict:
    rng = np.random.default_rng(seed)
    spins = rng.choice(np.array([-1, 1], dtype=np.int8), size=(L, L))
    beta = 1.0 / T
    N = L * L

    # Thermalization
    for _ in range(n_therm):
        if algo == "metropolis":
            metropolis_sweep(spins, beta, rng)
        elif algo == "wolff":
            # Perform enough clusters to roughly match 1 sweep during thermalization
            work = 0
            while work < N:
                work += wolff_cluster_step(spins, beta, rng)
        else:
            raise ValueError(f"Unknown algo: {algo}")

    mags = np.empty(n_meas, dtype=np.float64)
    energies = np.empty(n_meas, dtype=np.float64)
    work_units = []

    for i in range(n_meas):
        if algo == "metropolis":
            w = metropolis_sweep(spins, beta, rng)
            work_units.append(w / N)
        else:
            w = wolff_cluster_step(spins, beta, rng)
            work_units.append(w / N)
        mags[i] = abs(float(np.sum(spins))) / N
        energies[i] = lattice_energy(spins) / N

    mean_m = float(np.mean(mags))
    chi = float(N * beta * (np.mean(mags ** 2) - mean_m ** 2))
    mean_e = float(np.mean(energies))
    cv = float(N * (beta ** 2) * (np.mean(energies ** 2) - mean_e ** 2))
    tau_raw = integrated_autocorr_time(mags)
    mean_work_per_step = float(np.mean(work_units))
    tau_sweeps = tau_raw * mean_work_per_step  # normalized to equivalent full-lattice sweeps

    return {
        "abs_m": mean_m,
        "chi": chi,
        "energy_per_spin": mean_e,
        "cv": cv,
        "tau_raw_steps": tau_raw,
        "mean_cluster_frac": mean_work_per_step,
        "tau_equiv_sweeps": tau_sweeps,
    }


def run_benchmark(seeds: List[int] = None) -> Dict:
    if seeds is None:
        seeds = [101, 202, 303]

    # 1. Temperature sweep at L=16
    temps = [1.8, 2.05, round(T_CRIT, 4), 2.45, 2.8]
    temp_sweep = {"L": 16, "temps": temps, "metropolis": {}, "wolff": {}}
    for T in temps:
        t_key = f"{T:.4f}"
        for algo in ("metropolis", "wolff"):
            runs = [simulate(L=16, T=T, algo=algo, n_therm=300, n_meas=1200, seed=s) for s in seeds]
            temp_sweep[algo][t_key] = {
                "abs_m": round(float(np.mean([r["abs_m"] for r in runs])), 4),
                "abs_m_std": round(float(np.std([r["abs_m"] for r in runs], ddof=1)), 4),
                "chi": round(float(np.mean([r["chi"] for r in runs])), 3),
                "cv": round(float(np.mean([r["cv"] for r in runs])), 3),
                "tau_equiv_sweeps": round(float(np.mean([r["tau_equiv_sweeps"] for r in runs])), 3),
            }

    # 2. Finite-size scaling at T = T_c across L in {12, 16, 24}
    sizes = [12, 16, 24]
    fss = {"T": round(T_CRIT, 5), "sizes": sizes, "metropolis": {}, "wolff": {}}
    for L in sizes:
        for algo in ("metropolis", "wolff"):
            n_meas = 2000 if algo == "metropolis" else 2400
            runs = [simulate(L=L, T=T_CRIT, algo=algo, n_therm=400, n_meas=n_meas, seed=s + L) for s in seeds]
            fss[algo][str(L)] = {
                "abs_m": round(float(np.mean([r["abs_m"] for r in runs])), 4),
                "abs_m_std": round(float(np.std([r["abs_m"] for r in runs], ddof=1)), 4),
                "chi": round(float(np.mean([r["chi"] for r in runs])), 3),
                "tau_equiv_sweeps": round(float(np.mean([r["tau_equiv_sweeps"] for r in runs])), 3),
                "tau_std": round(float(np.std([r["tau_equiv_sweeps"] for r in runs], ddof=1)), 3),
            }

    # Fit dynamic exponent z from log(tau) vs log(L)
    log_L = np.log(np.array(sizes, dtype=np.float64))
    z_metro = float(np.polyfit(log_L, np.log([fss["metropolis"][str(L)]["tau_equiv_sweeps"] for L in sizes]), 1)[0])
    z_wolff = float(np.polyfit(log_L, np.log([fss["wolff"][str(L)]["tau_equiv_sweeps"] for L in sizes]), 1)[0])

    tau_m_24 = fss["metropolis"]["24"]["tau_equiv_sweeps"]
    tau_w_24 = fss["wolff"]["24"]["tau_equiv_sweeps"]
    speedup_24 = tau_m_24 / max(tau_w_24, 1e-9)

    # Check equilibrium agreement at L=16, T_c
    tc_key = f"{round(T_CRIT, 4):.4f}"
    m_metro = temp_sweep["metropolis"][tc_key]["abs_m"]
    m_wolff = temp_sweep["wolff"][tc_key]["abs_m"]
    m_diff = abs(m_metro - m_wolff)

    return {
        "T_crit_onsager": round(T_CRIT, 6),
        "seeds": seeds,
        "temp_sweep": temp_sweep,
        "finite_size_scaling": fss,
        "dynamic_exponents": {
            "z_metropolis_est": round(z_metro, 3),
            "z_wolff_est": round(z_wolff, 3),
        },
        "hypothesis_check": {
            "tau_metropolis_L24": tau_m_24,
            "tau_wolff_L24": tau_w_24,
            "wolff_speedup_L24": round(speedup_24, 2),
            "equilibrium_abs_m_diff_L16_Tc": round(m_diff, 4),
            "meets_speedup_ge_4x": speedup_24 >= 4.0,
            "meets_equilibrium_agreement": m_diff < 0.06,
        },
    }


def plot_benchmark(results: Dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)

    # Panel 1: |m| vs T at L=16
    temps = results["temp_sweep"]["temps"]
    m_met = [results["temp_sweep"]["metropolis"][f"{t:.4f}"]["abs_m"] for t in temps]
    m_wol = [results["temp_sweep"]["wolff"][f"{t:.4f}"]["abs_m"] for t in temps]
    axes[0].plot(temps, m_met, "o-", color="#2563eb", label="Metropolis", linewidth=2)
    axes[0].plot(temps, m_wol, "s--", color="#059669", label="Wolff Cluster", linewidth=2)
    axes[0].axvline(T_CRIT, color="#ef4444", linestyle=":", label=f"Onsager Tc={T_CRIT:.3f}")
    axes[0].set_title("Equilibrium |m| vs. Temperature (L=16)", fontsize=10.5, fontweight="bold")
    axes[0].set_xlabel("Temperature T")
    axes[0].set_ylabel("Mean |m|")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8.5)

    # Panel 2: Susceptibility chi vs T at L=16
    c_met = [results["temp_sweep"]["metropolis"][f"{t:.4f}"]["chi"] for t in temps]
    c_wol = [results["temp_sweep"]["wolff"][f"{t:.4f}"]["chi"] for t in temps]
    axes[1].plot(temps, c_met, "o-", color="#2563eb", label="Metropolis", linewidth=2)
    axes[1].plot(temps, c_wol, "s--", color="#059669", label="Wolff Cluster", linewidth=2)
    axes[1].axvline(T_CRIT, color="#ef4444", linestyle=":")
    axes[1].set_title("Magnetic Susceptibility χ vs. T (L=16)", fontsize=10.5, fontweight="bold")
    axes[1].set_xlabel("Temperature T")
    axes[1].set_ylabel("Susceptibility χ")
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(fontsize=8.5)

    # Panel 3: Critical slowing down tau_int vs L at T_c (log-log)
    sizes = results["finite_size_scaling"]["sizes"]
    t_met = [results["finite_size_scaling"]["metropolis"][str(L)]["tau_equiv_sweeps"] for L in sizes]
    t_wol = [results["finite_size_scaling"]["wolff"][str(L)]["tau_equiv_sweeps"] for L in sizes]
    zm = results["dynamic_exponents"]["z_metropolis_est"]
    zw = results["dynamic_exponents"]["z_wolff_est"]
    axes[2].loglog(sizes, t_met, "o-", color="#2563eb", label=f"Metropolis (z≈{zm:.2f})", linewidth=2.2)
    axes[2].loglog(sizes, t_wol, "s-", color="#059669", label=f"Wolff (z≈{zw:.2f})", linewidth=2.2)
    axes[2].set_title("Critical Slowing Down at Tc (Work-Normalized τ)", fontsize=10.5, fontweight="bold")
    axes[2].set_xticks(sizes)
    axes[2].set_xticklabels([str(s) for s in sizes])
    axes[2].xaxis.set_minor_formatter(plt.NullFormatter())
    axes[2].set_xlabel("Lattice Size L")
    axes[2].set_ylabel("τ_int (Equivalent Sweeps)")
    axes[2].grid(True, which="both", alpha=0.25)
    axes[2].legend(fontsize=8.5)

    fig.suptitle(
        "2D Ising Phase Transition: Metropolis vs. Wolff Cluster Dynamics",
        fontsize=12.5,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="2D Ising Phase Transition Lab")
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_benchmark()
    plot_benchmark(results, out_dir / "ising_benchmark.png")
    (out_dir / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results["hypothesis_check"], indent=2))


if __name__ == "__main__":
    main()
