"""2D Shallow-Water Saint-Venant Equations (Lax-Friedrichs finite-difference scheme)."""
import numpy as np

def simulate_shallow_water(nx: int = 32, ny: int = 32, steps: int = 60, g: float = 9.81, dx: float = 1.0, dt: float = 0.08) -> dict:
    if nx < 4 or ny < 4 or steps < 0 or dt <= 0:
        raise ValueError("Invalid grid or time parameters")
    h = np.ones((ny, nx), dtype=float)
    u = np.zeros((ny, nx), dtype=float)
    v = np.zeros((ny, nx), dtype=float)
    yy, xx = np.mgrid[0:ny, 0:nx]
    h += 0.35 * np.exp(-((xx - nx / 2.0) ** 2 + (yy - ny / 2.0) ** 2) / 6.0)
    mass0 = float(np.sum(h))
    cfl = float(np.sqrt(g * np.max(h)) * dt / dx)
    for _ in range(steps):
        hu = h * u; hv = h * v
        h_avg = 0.25 * (np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1))
        hu_avg = 0.25 * (np.roll(hu, 1, 0) + np.roll(hu, -1, 0) + np.roll(hu, 1, 1) + np.roll(hu, -1, 1))
        hv_avg = 0.25 * (np.roll(hv, 1, 0) + np.roll(hv, -1, 0) + np.roll(hv, 1, 1) + np.roll(hv, -1, 1))
        h_new = h_avg - (dt / (2 * dx)) * ((np.roll(hu, -1, 1) - np.roll(hu, 1, 1)) + (np.roll(hv, -1, 0) - np.roll(hv, 1, 0)))
        fx_u = hu * u + 0.5 * g * h * h
        fy_u = hu * v
        hu_new = hu_avg - (dt / (2 * dx)) * ((np.roll(fx_u, -1, 1) - np.roll(fx_u, 1, 1)) + (np.roll(fy_u, -1, 0) - np.roll(fy_u, 1, 0)))
        fx_v = hv * u
        fy_v = hv * v + 0.5 * g * h * h
        hv_new = hv_avg - (dt / (2 * dx)) * ((np.roll(fx_v, -1, 1) - np.roll(fx_v, 1, 1)) + (np.roll(fy_v, -1, 0) - np.roll(fy_v, 1, 0)))
        h = np.maximum(h_new, 1e-4)
        u = hu_new / h
        v = hv_new / h
    return {"mass_init": mass0, "mass_final": float(np.sum(h)), "max_h": float(np.max(h)), "min_h": float(np.min(h)), "cfl": cfl}
