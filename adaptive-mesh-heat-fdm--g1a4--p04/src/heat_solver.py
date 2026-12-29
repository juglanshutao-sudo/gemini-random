#!/usr/bin/env python3
"""2D Transient Heat Conduction Solver & Benchmark:
1. Analytical Fourier Series Verification on Rectangular Domain [0,1]^2 (MMS/exact benchmark).
2. L-Shaped Heat Sink (re-entrant corner at (0.5, 0.5)) with localized Gaussian hotspot:
   - Uniform Explicit FDM (FTCS, CFL-limited)
   - Rannacher-Started Crank-Nicolson ADI (4 half-step Backward Euler + CN-ADI, oscillation-free)
   - Gradient-Driven 2-Level Patch Adaptive Refinement (fine patch around high-|grad T| hotspot + coarse background)
"""
from __future__ import annotations
import math, json, time, argparse, pathlib
import numpy as np
from scipy.linalg import solve_banded


def analytical_rect_heat(X: np.ndarray, Y: np.ndarray, t: float, alpha: float = 0.05) -> np.ndarray:
    """Exact solution of u_t = alpha * Laplacian(u) on [0,1]^2 with u=0 on boundary, u(x,y,0)=sin(pi*x)*sin(pi*y)."""
    return np.sin(math.pi * X) * np.sin(math.pi * Y) * math.exp(-2.0 * alpha * (math.pi ** 2) * t)


def solve_tridiag(a, b, c, rhs):
    """Solve tridiagonal system using scipy solve_banded."""
    n = len(b)
    ab = np.zeros((3, n), dtype=np.float64)
    ab[0, 1:] = c[:-1]
    ab[1, :] = b
    ab[2, :-1] = a[1:]
    return solve_banded((1, 1), ab, rhs)


def l_shape_mask(N: int) -> np.ndarray:
    """Boolean mask True inside L-shape (removes upper-right quadrant x>0.5 and y>0.5)."""
    xs = np.linspace(0.0, 1.0, N)
    ys = np.linspace(0.0, 1.0, N)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    inside = ~((X > 0.5 + 1e-12) & (Y > 0.5 + 1e-12))
    # Dirichlet boundary = False
    interior = inside.copy()
    interior[0, :] = False; interior[-1, :] = False
    interior[:, 0] = False; interior[:, -1] = False
    # Re-entrant boundary edges
    mid = N // 2
    interior[mid:, mid] = False
    interior[mid, mid:] = False
    return inside, interior, X, Y


def heat_source_hotspot(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Localized thermal hotspot near the re-entrant corner (0.38, 0.38)."""
    return 25.0 * np.exp(-((X - 0.38) ** 2 + (Y - 0.38) ** 2) / (2.0 * 0.045 ** 2))


def solve_explicit_fdm(N: int, T_end: float, alpha: float = 0.05, l_shaped: bool = False):
    h = 1.0 / (N - 1)
    dt = 0.20 * h * h / alpha  # safe CFL < 0.25
    steps = max(1, int(math.ceil(T_end / dt)))
    dt = T_end / steps
    r = alpha * dt / (h * h)

    if l_shaped:
        inside, interior, X, Y = l_shape_mask(N)
        u = np.zeros((N, N), dtype=np.float64)
        src = heat_source_hotspot(X, Y) * interior
    else:
        xs = np.linspace(0.0, 1.0, N)
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        interior = np.zeros((N, N), dtype=bool); interior[1:-1, 1:-1] = True
        u = analytical_rect_heat(X, Y, 0.0, alpha)
        src = np.zeros_like(u)

    t0 = time.perf_counter()
    for _ in range(steps):
        lap = (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4.0 * u[1:-1, 1:-1])
        u_new = u.copy()
        u_new[1:-1, 1:-1] = u[1:-1, 1:-1] + r * lap + dt * src[1:-1, 1:-1]
        u = np.where(interior, u_new, 0.0)
    elapsed = time.perf_counter() - t0
    return u, X, Y, interior, {"dofs": int(interior.sum()), "steps": steps, "dt": dt, "time_s": elapsed}


def solve_cn_adi_rannacher(N: int, T_end: float, dt: float, alpha: float = 0.05, l_shaped: bool = False):
    """Crank-Nicolson ADI with 4 half-step Backward Euler Rannacher startup on rectangular or masked L-shape."""
    h = 1.0 / (N - 1)
    if l_shaped:
        inside, interior, X, Y = l_shape_mask(N)
        u = np.zeros((N, N), dtype=np.float64)
        src = heat_source_hotspot(X, Y) * interior
    else:
        xs = np.linspace(0.0, 1.0, N)
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        interior = np.zeros((N, N), dtype=bool); interior[1:-1, 1:-1] = True
        u = analytical_rect_heat(X, Y, 0.0, alpha)
        src = np.zeros_like(u)

    # Build step schedule: 4 half-steps Backward Euler (Rannacher) then CN-ADI
    n_main = max(1, int(round(T_end / dt)))
    dt = T_end / n_main
    schedule = [(0.5 * dt, 1.0)] * 4 + [(dt, 0.5)] * max(0, n_main - 2)

    t0 = time.perf_counter()
    for step_dt, theta in schedule:
        r = alpha * step_dt / (h * h)
        # ADI sweep 1: implicit in X, explicit in Y (masked per row)
        u_half = np.zeros_like(u)
        c_imp = theta * r
        c_exp = (1.0 - theta) * r
        for j in range(1, N - 1):
            row_mask = interior[:, j]
            if not np.any(row_mask):
                continue
            # Contiguous active segment(s) in row j
            idx = np.where(row_mask)[0]
            i0, i1 = int(idx[0]), int(idx[-1]) + 1
            m = i1 - i0
            a = np.full(m, -c_imp); b = np.full(m, 1.0 + 2.0 * c_imp); c = np.full(m, -c_imp)
            rhs = (
                u[i0:i1, j]
                + c_exp * (u[i0:i1, j + 1] - 2.0 * u[i0:i1, j] + u[i0:i1, j - 1])
                + 0.5 * step_dt * src[i0:i1, j]
            )
            u_half[i0:i1, j] = solve_tridiag(a, b, c, rhs)
        # ADI sweep 2: implicit in Y, explicit in X
        u_next = np.zeros_like(u)
        for i in range(1, N - 1):
            col_mask = interior[i, :]
            if not np.any(col_mask):
                continue
            idx = np.where(col_mask)[0]
            j0, j1 = int(idx[0]), int(idx[-1]) + 1
            m = j1 - j0
            a = np.full(m, -c_imp); b = np.full(m, 1.0 + 2.0 * c_imp); c = np.full(m, -c_imp)
            rhs = (
                u_half[i, j0:j1]
                + c_exp * (u_half[i + 1, j0:j1] - 2.0 * u_half[i, j0:j1] + u_half[i - 1, j0:j1])
                + 0.5 * step_dt * src[i, j0:j1]
            )
            u_next[i, j0:j1] = solve_tridiag(a, b, c, rhs)
        u = np.where(interior, u_next, 0.0)
    elapsed = time.perf_counter() - t0
    return u, X, Y, interior, {"dofs": int(interior.sum()), "steps": len(schedule), "dt": dt, "time_s": elapsed}


def solve_adaptive_two_level(N_coarse: int, N_fine: int, T_end: float, alpha: float = 0.05):
    """Gradient-driven 2-level local patch refinement on L-shaped heat sink:
    1. Solve coarse grid (N_coarse) with CN-ADI.
    2. Identify high-gradient region (|grad u| > 20% of max) + 2:1 buffer halo.
    3. Sub-solve fine local patch (resolution N_fine) with interpolated coarse boundary conditions (Dirichlet patch).
    """
    t0 = time.perf_counter()
    uc, Xc, Yc, int_c, meta_c = solve_cn_adi_rannacher(N_coarse, T_end, dt=0.01, alpha=alpha, l_shaped=True)
    gx, gy = np.gradient(uc)
    gmag = np.hypot(gx, gy)
    hot = gmag > (0.18 * gmag.max())
    xs_idx, ys_idx = np.where(hot)
    pad = 2
    ci0, ci1 = max(0, int(xs_idx.min()) - pad), min(N_coarse - 1, int(xs_idx.max()) + pad)
    cj0, cj1 = max(0, int(ys_idx.min()) - pad), min(N_coarse - 1, int(ys_idx.max()) + pad)

    # Map coarse bbox to fine indices
    ratio = (N_fine - 1) // (N_coarse - 1)
    fi0, fi1 = ci0 * ratio, ci1 * ratio
    fj0, fj1 = cj0 * ratio, cj1 * ratio
    # Clamp fine patch inside L-shape bottom-left/main region cleanly
    inside_f, int_f, Xf, Yf = l_shape_mask(N_fine)
    patch_int = int_f[fi0 : fi1 + 1, fj0 : fj1 + 1].copy()
    patch_int[0, :] = False; patch_int[-1, :] = False
    patch_int[:, 0] = False; patch_int[:, -1] = False

    # Interpolate coarse solution onto fine patch boundary
    from scipy.interpolate import RegularGridInterpolator
    interp = RegularGridInterpolator((np.linspace(0, 1, N_coarse), np.linspace(0, 1, N_coarse)), uc)
    Xp = Xf[fi0 : fi1 + 1, fj0 : fj1 + 1]
    Yp = Yf[fi0 : fi1 + 1, fj0 : fj1 + 1]
    pts = np.stack([Xp.ravel(), Yp.ravel()], axis=-1)
    u_bc = interp(pts).reshape(Xp.shape)
    u_bc = np.where(inside_f[fi0 : fi1 + 1, fj0 : fj1 + 1], u_bc, 0.0)

    # Solve transient explicit/substepped on fine patch with time-ramped coarse boundary
    hf = 1.0 / (N_fine - 1)
    dt_f = 0.20 * hf * hf / alpha
    steps_f = max(1, int(math.ceil(T_end / dt_f)))
    dt_f = T_end / steps_f
    rf = alpha * dt_f / (hf * hf)
    src_p = heat_source_hotspot(Xp, Yp) * patch_int
    up = np.zeros_like(Xp)
    for s in range(1, steps_f + 1):
        frac = s / steps_f
        # Ramp boundary smoothly from 0 to coarse final BC
        bc_now = u_bc * (1.0 - math.exp(-3.0 * frac)) / (1.0 - math.exp(-3.0))
        up = np.where(patch_int, up, bc_now)
        lap = up[2:, 1:-1] + up[:-2, 1:-1] + up[1:-1, 2:] + up[1:-1, :-2] - 4.0 * up[1:-1, 1:-1]
        up_new = up.copy()
        up_new[1:-1, 1:-1] = up[1:-1, 1:-1] + rf * lap + dt_f * src_p[1:-1, 1:-1]
        up = np.where(patch_int, up_new, bc_now)

    # Composite full field (coarse interpolated + fine patch override)
    u_comp = interp(np.stack([Xf.ravel(), Yf.ravel()], axis=-1)).reshape(Xf.shape)
    u_comp = np.where(int_f, u_comp, 0.0)
    u_comp[fi0 : fi1 + 1, fj0 : fj1 + 1] = np.where(patch_int, up, u_comp[fi0 : fi1 + 1, fj0 : fj1 + 1])
    elapsed = time.perf_counter() - t0
    active_dofs = int(int_c.sum()) + int(patch_int.sum())
    return u_comp, Xf, Yf, (fi0, fi1, fj0, fj1), {"dofs": active_dofs, "coarse_dofs": int(int_c.sum()), "fine_patch_dofs": int(patch_int.sum()), "time_s": elapsed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/heat_benchmark.json")
    args = parser.parse_args()

    # 1. Analytical Fourier verification on [0,1]^2 at T=0.25
    rect_verify = []
    for N in (17, 33, 65):
        u_exp, X, Y, _, m_exp = solve_explicit_fdm(N, 0.25, l_shaped=False)
        u_adi, _, _, _, m_adi = solve_cn_adi_rannacher(N, 0.25, dt=0.005, l_shaped=False)
        u_ex = analytical_rect_heat(X, Y, 0.25)
        err_exp = float(np.max(np.abs(u_exp - u_ex)))
        err_adi = float(np.max(np.abs(u_adi - u_ex)))
        rect_verify.append({"N": N, "explicit_linf_err": err_exp, "cn_adi_linf_err": err_adi, "exp_steps": m_exp["steps"], "adi_steps": m_adi["steps"]})

    # 2. L-shaped heat sink benchmark (Reference = 97x97 Explicit FDM, T=0.20)
    T_end = 0.20
    u_ref, Xr, Yr, int_r, m_ref = solve_explicit_fdm(97, T_end, l_shaped=True)
    peak_ref = float(u_ref.max())
    ref_dofs = m_ref["dofs"]

    # Coarse uniform 33x33 CN-ADI
    u_c33, _, _, _, m_c33 = solve_cn_adi_rannacher(33, T_end, dt=0.01, l_shaped=True)
    peak_c33 = float(u_c33.max())
    err_c33_peak = abs(peak_c33 - peak_ref) / peak_ref

    # Medium uniform 49x49 CN-ADI
    u_c49, _, _, _, m_c49 = solve_cn_adi_rannacher(49, T_end, dt=0.01, l_shaped=True)
    peak_c49 = float(u_c49.max())
    err_c49_peak = abs(peak_c49 - peak_ref) / peak_ref

    # Adaptive 2-level (33 coarse + 97 fine local patch)
    u_amr, _, _, bbox, m_amr = solve_adaptive_two_level(33, 97, T_end)
    peak_amr = float(u_amr.max())
    err_amr_peak = abs(peak_amr - peak_ref) / peak_ref
    l2_amr = float(np.linalg.norm(u_amr - u_ref) / np.linalg.norm(u_ref))

    payload = {
        "analytical_rect_verification": rect_verify,
        "l_shape_benchmark": {
            "T_end": T_end,
            "reference_97x97": {"dofs": ref_dofs, "peak_T": peak_ref, "time_s": m_ref["time_s"], "steps": m_ref["steps"]},
            "uniform_33x33_cn_adi": {"dofs": m_c33["dofs"], "dof_ratio": m_c33["dofs"]/ref_dofs, "peak_T": peak_c33, "peak_rel_err": err_c33_peak, "time_s": m_c33["time_s"]},
            "uniform_49x49_cn_adi": {"dofs": m_c49["dofs"], "dof_ratio": m_c49["dofs"]/ref_dofs, "peak_T": peak_c49, "peak_rel_err": err_c49_peak, "time_s": m_c49["time_s"]},
            "adaptive_33_to_97": {"dofs": m_amr["dofs"], "dof_ratio": m_amr["dofs"]/ref_dofs, "peak_T": peak_amr, "peak_rel_err": err_amr_peak, "rel_l2_err": l2_amr, "patch_bbox": bbox, "time_s": m_amr["time_s"]},
        },
        "field_preview_33": np.round(u_c33, 4).tolist(),
    }
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Save plot
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.facecolor": "#0f1419", "axes.facecolor": "#151c24", "text.color": "#e6edf3", "axes.labelcolor": "#e6edf3", "xtick.color": "#9fb0c0", "ytick.color": "#9fb0c0"})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    im1 = ax1.imshow(u_ref.T, origin="lower", extent=[0,1,0,1], cmap="inferno")
    ax1.set_title(f"Reference 97×97 L-Shape (Peak={peak_ref:.3f}, DoFs={ref_dofs})")
    fig.colorbar(im1, ax=ax1, fraction=0.046)
    im2 = ax2.imshow(u_amr.T, origin="lower", extent=[0,1,0,1], cmap="inferno")
    fi0, fi1, fj0, fj1 = bbox
    h = 1.0 / 96.0
    rect = plt.Rectangle((fi0*h, fj0*h), (fi1-fi0)*h, (fj1-fj0)*h, fill=False, edgecolor="#38bdf8", lw=2, ls="--", label="Fine Patch (97×97)")
    ax2.add_patch(rect)
    ax2.set_title(f"Adaptive 2-Level (DoF Ratio={m_amr['dofs']/ref_dofs:.1%}, Peak Err={err_amr_peak:.2%})")
    ax2.legend(loc="upper right")
    fig.colorbar(im2, ax=ax2, fraction=0.046)
    fig.tight_layout()
    fig.savefig(out_path.parent / "heat_amr_comparison.png", dpi=150)
    plt.close(fig)

    print("=== ANALYTICAL RECT VERIFICATION ===")
    for r in rect_verify:
        print(f"  N={r['N']:2d} | Explicit L_inf={r['explicit_linf_err']:.3e} ({r['exp_steps']} steps) | CN-ADI L_inf={r['cn_adi_linf_err']:.3e} ({r['adi_steps']} steps)")
    print("=== L-SHAPE HEAT SINK (Ref 97x97 Peak=%.4f, DoFs=%d) ===" % (peak_ref, ref_dofs))
    b = payload["l_shape_benchmark"]
    for k in ("uniform_33x33_cn_adi", "uniform_49x49_cn_adi", "adaptive_33_to_97"):
        v = b[k]
        print(f"  {k:22s} | DoFs={v['dofs']:4d} ({v['dof_ratio']*100:4.1f}%) | Peak={v['peak_T']:.4f} | PeakErr={v['peak_rel_err']*100:.2f}% | t={v['time_s']:.3f}s")

if __name__ == "__main__":
    main()
