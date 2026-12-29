import json
import math
import time
from pathlib import Path
import numpy as np
from scipy.linalg import solve_banded
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 1D variable-stiffness elliptic BVP (axial elastic bar with distributed spring):
# -(a(x) u'(x))' + c * u(x) = f(x) on [0, 1], u(0)=u(1)=0
C_REACT = 2.0

def a_fn(x):
    return 1.0 + 0.5 * np.cos(2.0 * np.pi * x)

def ap_fn(x):
    return -np.pi * np.sin(2.0 * np.pi * x)

def u_exact(x):
    return np.sin(np.pi * x) + 0.25 * np.sin(4.0 * np.pi * x) * (1.0 - np.exp(-8.0 * x))

def up_exact(x):
    e = np.exp(-8.0 * x)
    return (
        np.pi * np.cos(np.pi * x)
        + np.pi * np.cos(4.0 * np.pi * x) * (1.0 - e)
        + 2.0 * np.sin(4.0 * np.pi * x) * e
    )

def upp_exact(x):
    e = np.exp(-8.0 * x)
    return (
        -(np.pi ** 2) * np.sin(np.pi * x)
        - 4.0 * (np.pi ** 2) * np.sin(4.0 * np.pi * x) * (1.0 - e)
        + 16.0 * np.pi * np.cos(4.0 * np.pi * x) * e
        - 16.0 * np.sin(4.0 * np.pi * x) * e
    )

def f_rhs(x):
    return -(ap_fn(x) * up_exact(x) + a_fn(x) * upp_exact(x)) + C_REACT * u_exact(x)

GL4_X = np.array([-0.8611363115940526, -0.3399810435848563, 0.3399810435848563, 0.8611363115940526])
GL4_W = np.array([0.3478548451374538, 0.6521451548625461, 0.6521451548625461, 0.3478548451374538])

def _dense_to_banded(K, bw):
    n = K.shape[0]
    ab = np.zeros((2 * bw + 1, n))
    for d in range(-bw, bw + 1):
        row = bw - d
        if d >= 0:
            ab[row, d:] = np.diag(K, d)
        else:
            ab[row, :n + d] = np.diag(K, d)
    return ab

def _assemble_fdm(n_dof):
    n_elem = n_dof + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_elem + 1)
    a_half = a_fn(x[:-1] + 0.5 * h)
    K = np.zeros((n_dof, n_dof))
    idx = np.arange(n_dof)
    K[idx, idx] = (a_half[:-1] + a_half[1:]) / (h * h) + C_REACT
    K[idx[1:], idx[:-1]] = -a_half[1:-1] / (h * h)
    K[idx[:-1], idx[1:]] = -a_half[1:-1] / (h * h)
    b = f_rhs(x[1:-1])
    return x, h, K, b

def solve_fdm(n_dof):
    # Warmup + 7-run median total (assembly + banded tridiagonal solve)
    x, h, K, b = _assemble_fdm(n_dof)
    _ = solve_banded((1, 1), _dense_to_banded(K, 1), b)
    times = []
    for _ in range(7):
        t0 = time.perf_counter()
        x, h, K, b = _assemble_fdm(n_dof)
        u_int = solve_banded((1, 1), _dense_to_banded(K, 1), b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_dof + 2)
    u[1:-1] = u_int
    l2_sq = h1_sq = 0.0
    for e in range(n_dof + 1):
        x0, x1 = x[e], x[e + 1]
        xq = 0.5 * (x0 + x1) + 0.5 * h * GL4_X
        wq = 0.5 * h * GL4_W
        u_h = u[e] * (x1 - xq) / h + u[e + 1] * (xq - x0) / h
        up_h = (u[e + 1] - u[e]) / h
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    linf = float(np.max(np.abs(u - u_exact(x))))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "Linf": linf, "cond": float(np.linalg.cond(K)), "ms": float(np.median(times)), "h": h}

def _assemble_fem_p1(n_dof):
    n_elem = n_dof + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_elem + 1)
    K_full = np.zeros((n_elem + 1, n_elem + 1))
    b_full = np.zeros(n_elem + 1)
    for e in range(n_elem):
        x0, x1 = x[e], x[e + 1]
        xq = 0.5 * (x0 + x1) + 0.5 * h * GL4_X
        wq = 0.5 * h * GL4_W
        phi = np.vstack([(x1 - xq) / h, (xq - x0) / h])
        dphi = np.vstack([-np.ones_like(xq) / h, np.ones_like(xq) / h])
        aq, fq = a_fn(xq), f_rhs(xq)
        Ke = (dphi * (wq * aq)) @ dphi.T + (phi * (wq * C_REACT)) @ phi.T
        be = phi @ (wq * fq)
        K_full[e:e+2, e:e+2] += Ke
        b_full[e:e+2] += be
    return x, h, K_full[1:-1, 1:-1], b_full[1:-1]

def solve_fem_p1(n_dof):
    x, h, K, b = _assemble_fem_p1(n_dof)
    _ = solve_banded((1, 1), _dense_to_banded(K, 1), b)
    times = []
    for _ in range(7):
        t0 = time.perf_counter()
        x, h, K, b = _assemble_fem_p1(n_dof)
        u_int = solve_banded((1, 1), _dense_to_banded(K, 1), b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_dof + 2)
    u[1:-1] = u_int
    l2_sq = h1_sq = 0.0
    for e in range(n_dof + 1):
        x0, x1 = x[e], x[e + 1]
        xq = 0.5 * (x0 + x1) + 0.5 * h * GL4_X
        wq = 0.5 * h * GL4_W
        u_h = u[e] * (x1 - xq) / h + u[e + 1] * (xq - x0) / h
        up_h = (u[e + 1] - u[e]) / h
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    linf = float(np.max(np.abs(u - u_exact(x))))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "Linf": linf, "cond": float(np.linalg.cond(K)), "ms": float(np.median(times)), "h": h}

def _assemble_fem_p2(n_dof):
    if n_dof % 2 == 0 or n_dof < 1:
        raise ValueError(f"n_dof must be a positive odd integer for P2 elements, got {n_dof}")
    n_elem = (n_dof + 1) // 2
    n_nodes = 2 * n_elem + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_nodes)
    K_full = np.zeros((n_nodes, n_nodes))
    b_full = np.zeros(n_nodes)
    xi = GL4_X
    N = np.vstack([0.5 * xi * (xi - 1.0), 1.0 - xi * xi, 0.5 * xi * (xi + 1.0)])
    dN_dxi = np.vstack([xi - 0.5, -2.0 * xi, xi + 0.5])
    jac = 0.5 * h
    dN_dx = dN_dxi / jac
    wq = jac * GL4_W
    for e in range(n_elem):
        idx = 2 * e
        xm = 0.5 * (x[idx] + x[idx + 2])
        xq = xm + jac * xi
        aq, fq = a_fn(xq), f_rhs(xq)
        Ke = (dN_dx * (wq * aq)) @ dN_dx.T + (N * (wq * C_REACT)) @ N.T
        be = N @ (wq * fq)
        K_full[idx:idx+3, idx:idx+3] += Ke
        b_full[idx:idx+3] += be
    return x, h, K_full[1:-1, 1:-1], b_full[1:-1]

def solve_fem_p2(n_dof):
    x, h, K, b = _assemble_fem_p2(n_dof)
    _ = solve_banded((2, 2), _dense_to_banded(K, 2), b)
    times = []
    for _ in range(7):
        t0 = time.perf_counter()
        x, h, K, b = _assemble_fem_p2(n_dof)
        u_int = solve_banded((2, 2), _dense_to_banded(K, 2), b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_dof + 2)
    u[1:-1] = u_int
    n_elem = (n_dof + 1) // 2
    xi = GL4_X
    N = np.vstack([0.5 * xi * (xi - 1.0), 1.0 - xi * xi, 0.5 * xi * (xi + 1.0)])
    dN_dxi = np.vstack([xi - 0.5, -2.0 * xi, xi + 0.5])
    jac = 0.5 * h
    dN_dx = dN_dxi / jac
    wq = jac * GL4_W
    l2_sq = h1_sq = 0.0
    for e in range(n_elem):
        idx = 2 * e
        xq = 0.5 * (x[idx] + x[idx + 2]) + jac * xi
        ue = u[idx:idx+3]
        u_h = ue @ N
        up_h = ue @ dN_dx
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    linf = float(np.max(np.abs(u - u_exact(x))))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "Linf": linf, "cond": float(np.linalg.cond(K)), "ms": float(np.median(times)), "h": h}

def run_all():
    dofs = [15, 31, 63, 127, 255]
    methods = {"FDM-2nd": solve_fdm, "FEM-P1": solve_fem_p1, "FEM-P2": solve_fem_p2}
    results = {m: [] for m in methods}
    for m, fn in methods.items():
        for d in dofs:
            r = fn(d)
            results[m].append({
                "dof": d, "h": r["h"], "L2": r["L2"], "H1": r["H1"],
                "Linf": r["Linf"], "cond": r["cond"], "ms": r["ms"]
            })
        # Exact mesh-ratio h1/h2 convergence order (eliminates 255/127 DOF-ratio bias)
        r1, r2 = results[m][-2], results[m][-1]
        p_l2 = math.log(r1["L2"] / r2["L2"]) / math.log(r1["h"] / r2["h"])
        p_h1 = math.log(r1["H1"] / r2["H1"]) / math.log(r1["h"] / r2["h"])
        results[m][-1]["order_L2"] = round(p_l2, 3)
        results[m][-1]["order_H1"] = round(p_h1, 3)

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), dpi=150)
    colors = {"FDM-2nd": "#d97706", "FEM-P1": "#2563eb", "FEM-P2": "#059669"}
    markers = {"FDM-2nd": "s", "FEM-P1": "o", "FEM-P2": "^"}

    ax = axes[0]
    for m in methods:
        xs = [r["dof"] for r in results[m]]
        l2s = [r["L2"] for r in results[m]]
        h1s = [r["H1"] for r in results[m]]
        ls_main = ":" if m == "FDM-2nd" else "-"
        ax.loglog(xs, l2s, color=colors[m], marker=markers[m], lw=2.2 if m != "FDM-2nd" else 2.6, ls=ls_main, label=f"{m} L2 (p={results[m][-1]['order_L2']:.2f})")
        ax.loglog(xs, h1s, color=colors[m], marker=markers[m], lw=1.3, ls="--", alpha=0.75, label=f"{m} H1 (p={results[m][-1]['order_H1']:.2f})")
    ax.set_xlabel("Interior Degrees of Freedom (DOF)")
    ax.set_ylabel("Continuous Error Norm (Log Scale)")
    ax.set_title("Matched-DOF Convergence (Exact h-Ratio Orders)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="lower left")

    ax2 = axes[1]
    for m in methods:
        ms = [r["ms"] for r in results[m]]
        l2s = [r["L2"] for r in results[m]]
        ax2.loglog(ms, l2s, color=colors[m], marker=markers[m], lw=2.0, label=f"{m} (DOF=255: {ms[-1]:.2f}ms, cond={results[m][-1]['cond']:.1e})")
    ax2.set_xlabel("Assembly + Banded Solve Wall-Clock Time (ms, warmed median)")
    ax2.set_ylabel("Continuous L2 Error (Log Scale)")
    ax2.set_title("Accuracy-vs-Compute Pareto (Banded Tridiag/Pentadiag)")
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8, loc="lower left")

    fig.suptitle("1D Variable-Stiffness Axial Elastic Bar BVP: FDM-2nd vs FEM-P1 vs FEM-P2", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fem_p1_p2_fdm_benchmark.png")
    plt.close(fig)
    print(json.dumps({m: results[m][-1] for m in methods}, indent=2))

if __name__ == "__main__":
    run_all()
