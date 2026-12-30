"""2D Shallow Water (Saint-Venant) Lax-Friedrichs Simulator V2 with full characteristic CFL guard & adaptive substepping."""
import numpy as np

def simulate_shallow_water(nx: int = 24, ny: int = 24, steps: int = 60, dt: float = 0.05, dx: float = 1.0,
                           g: float = 9.81, cfl_max: float = 0.45, strict_cfl: bool = False, preset: str = "drop") -> dict:
    if nx < 4 or ny < 4 or steps < 1 or dt <= 0 or dx <= 0 or g <= 0:
        raise ValueError("Invalid grid or time-stepping parameters")
    h = np.ones((ny, nx), dtype=float)
    hu = np.zeros((ny, nx), dtype=float)
    hv = np.zeros((ny, nx), dtype=float)
    if preset == "drop":
        yy, xx = np.mgrid[0:ny, 0:nx]
        h += 0.6 * np.exp(-((xx - nx / 2) ** 2 + (yy - ny / 2) ** 2) / 6.0)
    elif preset == "dam_break":
        h[:, :nx // 3] += 0.8
    mass0 = float(np.sum(h) * dx * dx)
    max_cfl_seen = 0.0
    substeps_total = 0

    for _ in range(steps):
        u = np.where(h > 1e-3, hu / np.maximum(h, 1e-3), 0.0)
        v = np.where(h > 1e-3, hv / np.maximum(h, 1e-3), 0.0)
        wave_c = np.sqrt(g * np.maximum(h, 1e-4))
        speed_max = float(max(np.max(np.abs(u) + wave_c), np.max(np.abs(v) + wave_c)))
        cfl = speed_max * dt / dx
        max_cfl_seen = max(max_cfl_seen, cfl)
        if strict_cfl and cfl > cfl_max:
            raise ValueError(f"CFL condition violated: {cfl:.3f} > {cfl_max}")
        n_sub = max(1, int(np.ceil(cfl / cfl_max)))
        dt_sub = dt / n_sub
        substeps_total += n_sub

        for _s in range(n_sub):
            u = np.where(h > 1e-3, hu / np.maximum(h, 1e-3), 0.0)
            v = np.where(h > 1e-3, hv / np.maximum(h, 1e-3), 0.0)
            f_h, g_h = hu, hv
            f_hu = hu * u + 0.5 * g * h * h
            g_hu = hu * v
            f_hv = hu * v
            g_hv = hv * v + 0.5 * g * h * h
            h_avg = 0.25 * (np.roll(h, 1, 1) + np.roll(h, -1, 1) + np.roll(h, 1, 0) + np.roll(h, -1, 0))
            hu_avg = 0.25 * (np.roll(hu, 1, 1) + np.roll(hu, -1, 1) + np.roll(hu, 1, 0) + np.roll(hu, -1, 0))
            hv_avg = 0.25 * (np.roll(hv, 1, 1) + np.roll(hv, -1, 1) + np.roll(hv, 1, 0) + np.roll(hv, -1, 0))
            h_new = h_avg - 0.5 * (dt_sub / dx) * ((np.roll(f_h, -1, 1) - np.roll(f_h, 1, 1)) + (np.roll(g_h, -1, 0) - np.roll(g_h, 1, 0)))
            hu_new = hu_avg - 0.5 * (dt_sub / dx) * ((np.roll(f_hu, -1, 1) - np.roll(f_hu, 1, 1)) + (np.roll(g_hu, -1, 0) - np.roll(g_hu, 1, 0)))
            hv_new = hv_avg - 0.5 * (dt_sub / dx) * ((np.roll(f_hv, -1, 1) - np.roll(f_hv, 1, 1)) + (np.roll(g_hv, -1, 0) - np.roll(g_hv, 1, 0)))
            wet = h_new > 1e-4
            h = np.where(wet, h_new, 1e-4)
            hu = np.where(wet, hu_new, 0.0)
            hv = np.where(wet, hv_new, 0.0)

    return {
        "mass_initial": mass0,
        "mass_final": float(np.sum(h) * dx * dx),
        "cfl_max_requested": max_cfl_seen,
        "substeps_total": substeps_total,
        "max_h": float(np.max(h)),
        "min_h": float(np.min(h)),
    }
