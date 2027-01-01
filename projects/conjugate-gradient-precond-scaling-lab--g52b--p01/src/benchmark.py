import csv, gc, json, math, pathlib, platform, random, statistics, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.cg_algos import solve_steepest_descent, solve_cg, solve_pcg_jacobi, solve_pcg_ssor, rel_residual

ROOT = pathlib.Path(__file__).resolve().parent.parent


def gen_well_cond(n: int, seed: int):
    rng = random.Random(seed)
    M = [[rng.uniform(-0.3, 0.3) for _ in range(n)] for _ in range(n)]
    A = [[sum(M[k][i] * M[k][j] for k in range(n)) + (4.0 if i == j else 0.0) for j in range(n)] for i in range(n)]
    b = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    return A, b


def gen_anisotropic_diag(n: int, seed: int):
    rng = random.Random(seed)
    scales = [10.0 ** (3.0 * i / max(1, n - 1)) for i in range(n)]
    A = [[0.0] * n for _ in range(n)]
    for i in range(n):
        A[i][i] = 2.4 * scales[i]
        if i + 1 < n:
            off = -0.35 * math.sqrt(scales[i] * scales[i + 1])
            A[i][i + 1] = off
            A[i + 1][i] = off
    b = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    return A, b


def gen_laplacian_2d(n: int, seed: int):
    rng = random.Random(seed)
    g = int(round(math.sqrt(n)))
    n = g * g
    A = [[0.0] * n for _ in range(n)]
    for r in range(g):
        for c in range(g):
            idx = r * g + c
            A[idx][idx] = 4.02
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < g and 0 <= nc < g:
                    A[idx][nr * g + nc] = -1.0
    b = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    return A, b


def run():
    regimes = [
        ("well_cond", "Well-Conditioned Dense SPD", gen_well_cond),
        ("anisotropic", "Anisotropic Scaled SPD (cond~1e3)", gen_anisotropic_diag),
        ("laplacian_2d", "2D Grid Laplacian SPD", gen_laplacian_2d),
    ]
    sizes = [16, 25, 36, 49]
    algos = [
        ("steepest_descent", "Steepest Descent", solve_steepest_descent),
        ("cg_unprecond", "CG (Unpreconditioned)", solve_cg),
        ("pcg_jacobi", "PCG (Jacobi Diag)", solve_pcg_jacobi),
        ("pcg_ssor", "PCG (Symmetric SSOR w=1.2)", solve_pcg_ssor),
    ]
    rows = []
    gc.disable()
    try:
        for rkey, _, gen in regimes:
            for n in sizes:
                insts = [gen(n, 5201 + 100 * n + k) for k in range(3)]
                for akey, _, fn in algos:
                    t_w0 = time.perf_counter()
                    fn(insts[0][0], insts[0][1], tol=1e-7, max_iter=400)
                    t_single = max(1e-6, time.perf_counter() - t_w0)
                    batch = max(1, min(15, int(0.008 / t_single)))
                    times, iters_l, res_l = [], [], []
                    for A, b in insts:
                        for _ in range(4):
                            t0 = time.perf_counter()
                            for _ in range(batch):
                                x, it = fn(A, b, tol=1e-7, max_iter=400)
                            times.append(((time.perf_counter() - t0) * 1000.0) / batch)
                            iters_l.append(it)
                            res_l.append(rel_residual(A, x, b))
                    q = statistics.quantiles(times, n=4)
                    med_res = statistics.median(res_l)
                    rows.append({
                        "regime": rkey, "n": n, "algorithm": akey,
                        "median_ms": round(statistics.median(times), 4),
                        "p25_ms": round(q[0], 4), "p75_ms": round(q[2], 4),
                        "iters_med": int(round(statistics.median(iters_l))),
                        "rel_res_med": round(med_res, 12),
                        "converged": med_res <= 1e-6,
                    })
    finally:
        gc.enable()
    with open(ROOT / "data" / "benchmark_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "data" / "benchmark_summary.json").write_text(json.dumps({
        "meta": {"sizes": sizes, "n_inst": 3, "n_rep": 4, "tol": 1e-7, "max_iter": 400, "python": platform.python_version()},
        "rows": rows,
    }, indent=2))

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "steepest_descent": ("#d62728", "--", "s"),
        "cg_unprecond": ("#1f77b4", "-", "o"),
        "pcg_jacobi": ("#2ca02c", "-.", "^"),
        "pcg_ssor": ("#9467bd", ":", "D"),
    }
    for ci, (rkey, rtitle, _) in enumerate(regimes):
        ax_t, ax_i = axes[0, ci], axes[1, ci]
        for akey, alabel, _ in algos:
            sub = [r for r in rows if r["regime"] == rkey and r["algorithm"] == akey]
            xs = [r["n"] for r in sub]
            ym = [r["median_ms"] for r in sub]
            y25, y75 = [r["p25_ms"] for r in sub], [r["p75_ms"] for r in sub]
            yi = [r["iters_med"] for r in sub]
            c, ls, mk = styles[akey]
            mfc = "white" if any(not r["converged"] for r in sub) else c
            ax_t.plot(xs, ym, color=c, ls=ls, marker=mk, markerfacecolor=mfc, lw=1.9, label=alabel)
            ax_t.fill_between(xs, y25, y75, color=c, alpha=0.14)
            ax_i.plot(xs, yi, color=c, ls=ls, marker=mk, markerfacecolor=mfc, lw=1.9)
        if rkey == "anisotropic":
            ax_i.text(32.5, 345, "Hollow = DNF (cap=400, res~1.7e-1)", fontsize=8.5, color="#b91c1c", ha="center")
        ax_t.set_yscale("log")
        ax_t.set_title(rtitle, fontsize=10.5, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_i.grid(True, which="both", alpha=0.25)
        ax_i.set_xticks(sizes)
        ax_i.set_xlabel("System Dimension N")
        if ci == 0:
            ax_t.set_ylabel("Solve Time (ms, median & IQR)")
            ax_i.set_ylabel("Iterations to tol=1e-7 (cap=400)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("SPD Linear Solvers (Pure Python): Steepest Descent vs CG vs Jacobi/SSOR-PCG (3 inst x 4 rep, batched)", fontsize=12, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(ROOT / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print(f"P01 V2 CG benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
