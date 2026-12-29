#!/usr/bin/env python3
"""2D Transient Heat Conduction Solver & Benchmark (V3 — post 3-reviewer audit):
1. Analytical Fourier Verification on [0,1]^2 (Explicit FTCS vs Rannacher CN-ADI).
2. L-Shaped Heat Sink (270 deg re-entrant corner at (0.5, 0.5)):
   - Causal time-history coarse-to-fine patch BC interpolation (NO acausal T_end ramp!)
   - Gradient threshold sweep ({0.15, 0.25, 0.35, 0.45}) mapping DoF-vs-Error Pareto frontier
   - Sharp-hotspot regime (sigma=0.02 vs smooth sigma=0.045) comparing uniform 49x49, uniform 65x65,
     and 2-level AMR against 97x97 reference.
"""
from __future__ import annotations
import math, json, time, argparse, pathlib
import numpy as np
from scipy.linalg import solve_banded
from scipy.interpolate import RegularGridInterpolator


def analytical_rect_heat(X: np.ndarray, Y: np.ndarray, t: float, alpha: float = 0.05) -> np.ndarray:
    return np.sin(math.pi * X) * np.sin(math.pi * Y) * math.exp(-2.0 * alpha * (math.pi ** 2) * t)


def solve_tridiag(a, b, c, rhs):
    n = len(b)
    ab = np.zeros((3, n), dtype=np.float64)
    ab[0, 1:] = c[:-1]
    ab[1, :] = b
    ab[2, :-1] = a[1:]
    return solve_banded((1, 1), ab, rhs)


def l_shape_mask(N: int):
    xs = np.linspace(0.0, 1.0, N)
    ys = np.linspace(0.0, 1.0, N)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    inside = ~((X > 0.5 + 1e-12) & (Y > 0.5 + 1e-12))
    interior = inside.copy()
    interior[0, :] = False; interior[-1, :] = False
    interior[:, 0] = False; interior[:, -1] = False
    mid = N // 2
    interior[mid:, mid] = False
    interior[mid, mid:] = False
    return inside, interior, X, Y


def heat_source_hotspot(X: np.ndarray, Y: np.ndarray, sigma: float = 0.045, amp: float = 25.0) -> np.ndarray:
    return amp * np.exp(-((X - 0.38) ** 2 + (Y - 0.38) ** 2) / (2.0 * sigma ** 2))


def solve_explicit_fdm(N: int, T_end: float, alpha: float = 0.05, l_shaped: bool = False, sigma: float = 0.045):
    h = 1.0 / (N - 1)
    dt = 0.20 * h * h / alpha
    steps = max(1, int(math.ceil(T_end / dt)))
    dt = T_end / steps
    r = alpha * dt / (h * h)
    if l_shaped:
        inside, interior, X, Y = l_shape_mask(N)
        u = np.zeros((N, N), dtype=np.float64)
        src = heat_source_hotspot(X, Y, sigma=sigma) * interior
    else:
        xs = np.linspace(0.0, 1.0, N)
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        inside = np.ones((N, N), dtype=bool)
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
    return u, X, Y, inside, interior, {"dofs": int(interior.sum()), "steps": steps, "dt": dt, "time_s": elapsed}


def solve_cn_adi_rannacher(N: int, T_end: float, dt: float, alpha: float = 0.05, l_shaped: bool = False, sigma: float = 0.045, record_history: bool = False):
    h = 1.0 / (N - 1)
    if l_shaped:
        inside, interior, X, Y = l_shape_mask(N)
        u = np.zeros((N, N), dtype=np.float64)
        src = heat_source_hotspot(X, Y, sigma=sigma) * interior
    else:
        xs = np.linspace(0.0, 1.0, N)
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        inside = np.ones((N, N), dtype=bool)
        interior = np.zeros((N, N), dtype=bool); interior[1:-1, 1:-1] = True
        u = analytical_rect_heat(X, Y, 0.0, alpha)
        src = np.zeros_like(u)

    n_main = max(1, int(round(T_end / dt)))
    dt = T_end / n_main
    schedule = [(0.5 * dt, 1.0)] * 4 + [(dt, 0.5)] * max(0, n_main - 2)
    hist_t = [0.0] if record_history else None
    hist_u = [u.copy()] if record_history else None
    t_curr = 0.0

    t0 = time.perf_counter()
    for step_dt, theta in schedule:
        r = alpha * step_dt / (h * h)
        c_imp, c_exp = theta * r, (1.0 - theta) * r
        u_half = np.zeros_like(u)
        for j in range(1, N - 1):
            row_mask = interior[:, j]
            if not np.any(row_mask): continue
            idx = np.where(row_mask)[0]
            i0, i1 = int(idx[0]), int(idx[-1]) + 1
            m = i1 - i0
            a = np.full(m, -c_imp); b = np.full(m, 1.0 + 2.0 * c_imp); c = np.full(m, -c_imp)
            rhs = u[i0:i1, j] + c_exp * (u[i0:i1, j+1] - 2.0*u[i0:i1, j] + u[i0:i1, j-1]) + 0.5 * step_dt * src[i0:i1, j]
            u_half[i0:i1, j] = solve_tridiag(a, b, c, rhs)
        u_next = np.zeros_like(u)
        for i in range(1, N - 1):
            col_mask = interior[i, :]
            if not np.any(col_mask): continue
            idx = np.where(col_mask)[0]
            j0, j1 = int(idx[0]), int(idx[-1]) + 1
            m = j1 - j0
            a = np.full(m, -c_imp); b = np.full(m, 1.0 + 2.0 * c_imp); c = np.full(m, -c_imp)
            rhs = u_half[i, j0:j1] + c_exp * (u_half[i+1, j0:j1] - 2.0*u_half[i, j0:j1] + u_half[i-1, j0:j1]) + 0.5 * step_dt * src[i, j0:j1]
            u_next[i, j0:j1] = solve_tridiag(a, b, c, rhs)
        u = np.where(interior, u_next, 0.0)
        t_curr += step_dt
        if record_history:
            hist_t.append(t_curr)
            hist_u.append(u.copy())
    elapsed = time.perf_counter() - t0
    meta = {"dofs": int(interior.sum()), "steps": len(schedule), "dt": dt, "time_s": elapsed}
    if record_history:
        meta["hist_t"] = np.array(hist_t)
        meta["hist_u"] = hist_u
    return u, X, Y, inside, interior, meta


def solve_adaptive_two_level(N_coarse: int, N_fine: int, T_end: float, grad_thresh: float = 0.25, alpha: float = 0.05, sigma: float = 0.045):
    """V2/V3 Causal 2-Level Patch AMR:
    1. Solve coarse grid recording full time history uc(t_k).
    2. Identify refinement patch via |grad uc| > grad_thresh * max(|grad uc|) + halo.
    3. Advance fine patch using *causal* space-time linear interpolation of uc(t) on the patch boundary!
    """
    t0 = time.perf_counter()
    uc, Xc, Yc, _, int_c, meta_c = solve_cn_adi_rannacher(N_coarse, T_end, dt=0.01, alpha=alpha, l_shaped=True, sigma=sigma, record_history=True)
    gx, gy = np.gradient(uc)
    gmag = np.hypot(gx, gy)
    hot = gmag > (grad_thresh * max(float(gmag.max()), 1e-12))
    xs_idx, ys_idx = np.where(hot)
    pad = 1
    ci0, ci1 = max(0, int(xs_idx.min()) - pad), min(N_coarse - 1, int(xs_idx.max()) + pad)
    cj0, cj1 = max(0, int(ys_idx.min()) - pad), min(N_coarse - 1, int(ys_idx.max()) + pad)

    ratio = (N_fine - 1) // (N_coarse - 1)
    fi0, fi1 = ci0 * ratio, ci1 * ratio
    fj0, fj1 = cj0 * ratio, cj1 * ratio
    inside_f, int_f, Xf, Yf = l_shape_mask(N_fine)
    patch_int = int_f[fi0 : fi1 + 1, fj0 : fj1 + 1].copy()
    patch_int[0, :] = False; patch_int[-1, :] = False
    patch_int[:, 0] = False; patch_int[:, -1] = False

    # Pre-interpolate coarse snapshots onto fine patch domain for exact causal time interpolation
    xs_c = np.linspace(0, 1, N_coarse)
    Xp = Xf[fi0 : fi1 + 1, fj0 : fj1 + 1]
    Yp = Yf[fi0 : fi1 + 1, fj0 : fj1 + 1]
    pts_p = np.stack([Xp.ravel(), Yp.ravel()], axis=-1)
    inside_p = inside_f[fi0 : fi1 + 1, fj0 : fj1 + 1]
    hist_t = meta_c["hist_t"]
    patch_bc_snaps = []
    for snap in meta_c["hist_u"]:
        interp = RegularGridInterpolator((xs_c, xs_c), snap)
        arr = interp(pts_p).reshape(Xp.shape)
        patch_bc_snaps.append(np.where(inside_p, arr, 0.0))

    hf = 1.0 / (N_fine - 1)
    dt_f = 0.20 * hf * hf / alpha
    steps_f = max(1, int(math.ceil(T_end / dt_f)))
    dt_f = T_end / steps_f
    rf = alpha * dt_f / (hf * hf)
    src_p = heat_source_hotspot(Xp, Yp, sigma=sigma) * patch_int
    up = np.zeros_like(Xp)
    k_idx = 0
    for s in range(1, steps_f + 1):
        t_now = s * dt_f
        while k_idx + 1 < len(hist_t) - 1 and hist_t[k_idx + 1] < t_now:
            k_idx += 1
        t0_c, t1_c = hist_t[k_idx], hist_t[k_idx + 1]
        w = (t_now - t0_c) / max(t1_c - t0_c, 1e-12)
        w = min(max(w, 0.0), 1.0)
        bc_now = (1.0 - w) * patch_bc_snaps[k_idx] + w * patch_bc_snaps[k_idx + 1]
        up = np.where(patch_int, up, bc_now)
        lap = up[2:, 1:-1] + up[:-2, 1:-1] + up[1:-1, 2:] + up[1:-1, :-2] - 4.0 * up[1:-1, 1:-1]
        up_new = up.copy()
        up_new[1:-1, 1:-1] = up[1:-1, 1:-1] + rf * lap + dt_f * src_p[1:-1, 1:-1]
        up = np.where(patch_int, up_new, bc_now)

    interp_final = RegularGridInterpolator((xs_c, xs_c), uc)
    u_comp = interp_final(np.stack([Xf.ravel(), Yf.ravel()], axis=-1)).reshape(Xf.shape)
    u_comp = np.where(int_f, u_comp, 0.0)
    u_comp[fi0 : fi1 + 1, fj0 : fj1 + 1] = np.where(patch_int, up, u_comp[fi0 : fi1 + 1, fj0 : fj1 + 1])
    elapsed = time.perf_counter() - t0
    active_dofs = int(int_c.sum()) + int(patch_int.sum())
    return u_comp, Xf, Yf, inside_f, (fi0, fi1, fj0, fj1), {"dofs": active_dofs, "coarse_dofs": int(int_c.sum()), "fine_patch_dofs": int(patch_int.sum()), "time_s": elapsed}


def run_lshape_suite(sigma: float, T_end: float = 0.20):
    u_ref, Xr, Yr, inside_r, _, m_ref = solve_explicit_fdm(97, T_end, l_shaped=True, sigma=sigma)
    peak_ref = float(u_ref.max())
    ref_dofs = m_ref["dofs"]
    out = {"sigma": sigma, "reference_97x97": {"dofs": ref_dofs, "peak_T": peak_ref, "time_s": m_ref["time_s"]}}
    for N_u in (33, 49, 65):
        uu, _, _, _, _, mu = solve_cn_adi_rannacher(N_u, T_end, dt=0.01, l_shaped=True, sigma=sigma)
        pk = float(uu.max())
        out[f"uniform_{N_u}x{N_u}_cn_adi"] = {"dofs": mu["dofs"], "dof_ratio": mu["dofs"]/ref_dofs, "peak_T": pk, "peak_rel_err": abs(pk - peak_ref)/peak_ref, "time_s": mu["time_s"]}
    sweep = []
    best_u, best_bbox = None, None
    for th in (0.15, 0.25, 0.35, 0.45):
        ua, _, _, _, bbox, ma = solve_adaptive_two_level(33, 97, T_end, grad_thresh=th, sigma=sigma)
        pk = float(ua.max())
        rec = {"grad_thresh": th, "dofs": ma["dofs"], "dof_ratio": ma["dofs"]/ref_dofs, "peak_T": pk, "peak_rel_err": abs(pk - peak_ref)/peak_ref, "rel_l2_err": float(np.linalg.norm(ua - u_ref)/np.linalg.norm(u_ref)), "patch_bbox": bbox, "time_s": ma["time_s"]}
        sweep.append(rec)
        if th == 0.35:
            best_u, best_bbox = ua, bbox
    out["adaptive_sweep"] = sweep
    return out, u_ref, inside_r, best_u, best_bbox


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/heat_benchmark.json")
    args = parser.parse_args()

    rect_verify = []
    for N in (17, 33, 65):
        u_exp, X, Y, _, _, m_exp = solve_explicit_fdm(N, 0.25, l_shaped=False)
        u_adi, _, _, _, _, m_adi = solve_cn_adi_rannacher(N, 0.25, dt=0.005, l_shaped=False)
        u_ex = analytical_rect_heat(X, Y, 0.25)
        rect_verify.append({"N": N, "explicit_linf_err": float(np.max(np.abs(u_exp - u_ex))), "cn_adi_linf_err": float(np.max(np.abs(u_adi - u_ex))), "exp_steps": m_exp["steps"], "adi_steps": m_adi["steps"]})

    smooth_suite, _, _, _, _ = run_lshape_suite(sigma=0.045)
    sharp_suite, u_ref_s, inside_s, u_amr_s, bbox_s = run_lshape_suite(sigma=0.020)

    payload = {
        "analytical_rect_verification": rect_verify,
        "l_shape_smooth_sigma045": smooth_suite,
        "l_shape_sharp_sigma020": sharp_suite,
    }
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Visual fix: mask outside L-shape to distinct dark slate + draw crisp L-shape outline!
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.facecolor": "#0f1419", "axes.facecolor": "#151c24", "text.color": "#e6edf3", "axes.labelcolor": "#e6edf3", "xtick.color": "#9fb0c0", "ytick.color": "#9fb0c0"})
    cmap = plt.get_cmap("inferno").copy()
    cmap.set_bad("#1e293b")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    m_ref_img = np.ma.masked_where(~inside_s.T, u_ref_s.T)
    m_amr_img = np.ma.masked_where(~inside_s.T, u_amr_s.T)
    l_poly_x = [0, 1, 1, 0.5, 0.5, 0, 0]
    l_poly_y = [0, 0, 0.5, 0.5, 1, 1, 0]
    im1 = ax1.imshow(m_ref_img, origin="lower", extent=[0,1,0,1], cmap=cmap)
    ax1.plot(l_poly_x, l_poly_y, color="#94a3b8", lw=1.6)
    ax1.set_title(f"Sharp Hotspot (σ=0.02) Ref 97×97 (Peak={sharp_suite['reference_97x97']['peak_T']:.3f})")
    fig.colorbar(im1, ax=ax1, fraction=0.046)
    im2 = ax2.imshow(m_amr_img, origin="lower", extent=[0,1,0,1], cmap=cmap)
    ax2.plot(l_poly_x, l_poly_y, color="#94a3b8", lw=1.6)
    fi0, fi1, fj0, fj1 = bbox_s
    h = 1.0 / 96.0
    th35 = [x for x in sharp_suite["adaptive_sweep"] if x["grad_thresh"] == 0.35][0]
    ax2.add_patch(plt.Rectangle((fi0*h, fj0*h), (fi1-fi0)*h, (fj1-fj0)*h, fill=False, edgecolor="#38bdf8", lw=2, ls="--", label="Causal Fine Patch (97×97)"))
    ax2.set_title(f"Causal AMR θ=0.35 (DoF={th35['dof_ratio']:.1%}, PeakErr={th35['peak_rel_err']:.2%})")
    ax2.legend(loc="upper right")
    fig.colorbar(im2, ax=ax2, fraction=0.046)
    fig.tight_layout()
    fig.savefig(out_path.parent / "heat_amr_comparison.png", dpi=150)
    plt.close(fig)

    for label, s in [("SMOOTH sigma=0.045", smooth_suite), ("SHARP sigma=0.020", sharp_suite)]:
        print(f"=== L-SHAPE {label} (Ref 97x97 Peak={s['reference_97x97']['peak_T']:.4f}, DoFs={s['reference_97x97']['dofs']}) ===")
        for k in ("uniform_33x33_cn_adi", "uniform_49x49_cn_adi", "uniform_65x65_cn_adi"):
            v = s[k]
            print(f"  {k:22s} | DoFs={v['dofs']:4d} ({v['dof_ratio']*100:4.1f}%) | PeakErr={v['peak_rel_err']*100:5.2f}% | t={v['time_s']:.3f}s")
        for v in s["adaptive_sweep"]:
            print(f"  amr(thresh={v['grad_thresh']:.2f})       | DoFs={v['dofs']:4d} ({v['dof_ratio']*100:4.1f}%) | PeakErr={v['peak_rel_err']*100:5.2f}% | L2={v['rel_l2_err']*100:4.2f}% | t={v['time_s']:.3f}s")

if __name__ == "__main__":
    main()
