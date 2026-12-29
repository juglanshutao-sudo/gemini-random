import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Problem: -(a(x) u'(x))' + c * u(x) = f(x) on [0, 1], u(0)=u(1)=0
# a(x) = 1.0 + 0.5 * cos(2*pi*x)
# u_exact(x) = sin(pi*x) + 0.25 * sin(4*pi*x) * (1.0 - exp(-8.0*x))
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

# 4-point Gauss-Legendre on [-1, 1]
GL4_X = np.array([-0.8611363115940526, -0.3399810435848563, 0.3399810435848563, 0.8611363115940526])
GL4_W = np.array([0.3478548451374538, 0.6521451548625461, 0.6521451548625461, 0.3478548451374538])

def solve_fdm(n_dof):
    n_elem = n_dof + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_elem + 1)
    xi = x[1:-1]
    a_half = a_fn(x[:-1] + 0.5 * h)
    K = np.zeros((n_dof, n_dof))
    for i in range(n_dof):
        K[i, i] = (a_half[i] + a_half[i + 1]) / (h * h) + C_REACT
        if i > 0:
            K[i, i - 1] = -a_half[i] / (h * h)
        if i < n_dof - 1:
            K[i, i + 1] = -a_half[i + 1] / (h * h)
    b = f_rhs(xi)
    # Warmed median timing
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        u_int = np.linalg.solve(K, b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_elem + 1)
    u[1:-1] = u_int
    # Compute continuous L2 & H1 error using piecewise-linear interpolation of FDM nodes
    l2_sq = 0.0
    h1_sq = 0.0
    for e in range(n_elem):
        x0, x1 = x[e], x[e + 1]
        xm = 0.5 * (x0 + x1)
        xh = 0.5 * (x1 - x0)
        xq = xm + xh * GL4_X
        wq = xh * GL4_W
        u_h = u[e] * (x1 - xq) / h + u[e + 1] * (xq - x0) / h
        up_h = (u[e + 1] - u[e]) / h
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    cond = float(np.linalg.cond(K))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "cond": cond, "ms": float(np.median(times)), "h": h}

def solve_fem_p1(n_dof):
    n_elem = n_dof + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_elem + 1)
    K_full = np.zeros((n_elem + 1, n_elem + 1))
    b_full = np.zeros(n_elem + 1)
    for e in range(n_elem):
        x0, x1 = x[e], x[e + 1]
        xm, xh = 0.5 * (x0 + x1), 0.5 * h
        xq = xm + xh * GL4_X
        wq = xh * GL4_W
        phi = np.vstack([(x1 - xq) / h, (xq - x0) / h])
        dphi = np.vstack([-np.ones_like(xq) / h, np.ones_like(xq) / h])
        aq = a_fn(xq)
        fq = f_rhs(xq)
        Ke = np.zeros((2, 2))
        be = np.zeros(2)
        for i in range(2):
            be[i] = np.sum(wq * fq * phi[i])
            for j in range(2):
                Ke[i, j] = np.sum(wq * (aq * dphi[i] * dphi[j] + C_REACT * phi[i] * phi[j]))
        K_full[e:e+2, e:e+2] += Ke
        b_full[e:e+2] += be
    K = K_full[1:-1, 1:-1]
    b = b_full[1:-1]
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        u_int = np.linalg.solve(K, b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_elem + 1)
    u[1:-1] = u_int
    l2_sq = 0.0
    h1_sq = 0.0
    for e in range(n_elem):
        x0, x1 = x[e], x[e + 1]
        xm, xh = 0.5 * (x0 + x1), 0.5 * h
        xq = xm + xh * GL4_X
        wq = xh * GL4_W
        u_h = u[e] * (x1 - xq) / h + u[e + 1] * (xq - x0) / h
        up_h = (u[e + 1] - u[e]) / h
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "cond": float(np.linalg.cond(K)), "ms": float(np.median(times)), "h": h}

def solve_fem_p2(n_dof):
    # n_dof must be odd: n_nodes = n_dof + 2 = 2*n_elem + 1 => n_elem = (n_dof + 1) // 2
    n_elem = (n_dof + 1) // 2
    n_nodes = 2 * n_elem + 1
    h = 1.0 / n_elem
    x = np.linspace(0.0, 1.0, n_nodes)
    K_full = np.zeros((n_nodes, n_nodes))
    b_full = np.zeros(n_nodes)
    # Reference element [-1, 1]: N0 = 0.5*xi*(xi-1), N1 = 1-xi^2, N2 = 0.5*xi*(xi+1)
    xi = GL4_X
    N = np.vstack([0.5 * xi * (xi - 1.0), 1.0 - xi * xi, 0.5 * xi * (xi + 1.0)])
    dN_dxi = np.vstack([xi - 0.5, -2.0 * xi, xi + 0.5])
    for e in range(n_elem):
        idx = 2 * e
        x0, x2 = x[idx], x[idx + 2]
        xm, jac = 0.5 * (x0 + x2), 0.5 * h
        xq = xm + jac * xi
        wq = jac * GL4_W
        dN_dx = dN_dxi / jac
        aq = a_fn(xq)
        fq = f_rhs(xq)
        Ke = np.zeros((3, 3))
        be = np.zeros(3)
        for i in range(3):
            be[i] = np.sum(wq * fq * N[i])
            for j in range(3):
                Ke[i, j] = np.sum(wq * (aq * dN_dx[i] * dN_dx[j] + C_REACT * N[i] * N[j]))
        K_full[idx:idx+3, idx:idx+3] += Ke
        b_full[idx:idx+3] += be
    K = K_full[1:-1, 1:-1]
    b = b_full[1:-1]
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        u_int = np.linalg.solve(K, b)
        times.append((time.perf_counter() - t0) * 1000.0)
    u = np.zeros(n_nodes)
    u[1:-1] = u_int
    l2_sq = 0.0
    h1_sq = 0.0
    for e in range(n_elem):
        idx = 2 * e
        x0, x2 = x[idx], x[idx + 2]
        xm, jac = 0.5 * (x0 + x2), 0.5 * h
        xq = xm + jac * xi
        wq = jac * GL4_W
        dN_dx = dN_dxi / jac
        ue = u[idx:idx+3]
        u_h = ue @ N
        up_h = ue @ dN_dx
        l2_sq += float(np.sum(wq * (u_h - u_exact(xq)) ** 2))
        h1_sq += float(np.sum(wq * (up_h - up_exact(xq)) ** 2))
    return {"x": x, "u": u, "L2": math.sqrt(l2_sq), "H1": math.sqrt(h1_sq), "cond": float(np.linalg.cond(K)), "ms": float(np.median(times)), "h": h}

def run_all():
    dofs = [15, 31, 63, 127, 255]
    methods = {"FDM-2nd": solve_fdm, "FEM-P1": solve_fem_p1, "FEM-P2": solve_fem_p2}
    results = {m: [] for m in methods}
    for m, fn in methods.items():
        for d in dofs:
            r = fn(d)
            results[m].append({
                "dof": d, "h": r["h"], "L2": r["L2"], "H1": r["H1"],
                "cond": r["cond"], "ms": r["ms"]
            })
        # Compute observed order vs DOF (last two points)
        r1, r2 = results[m][-2], results[m][-1]
        p_l2 = math.log(r1["L2"] / r2["L2"]) / math.log(r2["dof"] / r1["dof"])
        p_h1 = math.log(r1["H1"] / r2["H1"]) / math.log(r2["dof"] / r1["dof"])
        results[m][-1]["order_L2"] = round(p_l2, 3)
        results[m][-1]["order_H1"] = round(p_h1, 3)

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=150)
    colors = {"FDM-2nd": "#d97706", "FEM-P1": "#2563eb", "FEM-P2": "#059669"}
    markers = {"FDM-2nd": "s", "FEM-P1": "o", "FEM-P2": "^"}

    ax = axes[0]
    for m in methods:
        xs = [r["dof"] for r in results[m]]
        l2s = [r["L2"] for r in results[m]]
        h1s = [r["H1"] for r in results[m]]
        ax.loglog(xs, l2s, color=colors[m], marker=markers[m], lw=2.0, label=f"{m} L2 (p={results[m][-1]['order_L2']:.2f})")
        ax.loglog(xs, h1s, color=colors[m], marker=markers[m], lw=1.3, ls="--", alpha=0.75, label=f"{m} H1 (p={results[m][-1]['order_H1']:.2f})")
    ax.set_xlabel("Interior Degrees of Freedom (DOF)")
    ax.set_ylabel("Continuous Error Norm (Log Scale)")
    ax.set_title("Matched-DOF Convergence: L2 (solid) & H1 (dashed)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="lower left")

    ax2 = axes[1]
    for m in methods:
        xs = [r["dof"] for r in results[m]]
        cs = [r["cond"] for r in results[m]]
        ax2.loglog(xs, cs, color=colors[m], marker=markers[m], lw=2.0, label=f"{m} (DOF=255: {cs[-1]:.1e})")
    ax2.set_xlabel("Interior Degrees of Freedom (DOF)")
    ax2.set_ylabel("Stiffness Matrix Condition Number cond(K)")
    ax2.set_title("Condition Number Scaling cond(K) vs DOF")
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Variable-Stiffness Elliptic BVP: FDM-2nd vs FEM-P1 vs FEM-P2", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fem_p1_p2_fdm_benchmark.png")
    plt.close(fig)
    print(json.dumps({m: results[m][-1] for m in methods}, indent=2))

if __name__ == "__main__":
    run_all()
