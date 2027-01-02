"""Dihedral Dn & Cyclic Cn Kaleidoscope Rosette Symmetry Generator."""
from __future__ import annotations
import math
import os
from typing import List, Tuple


def apply_symmetry_group(points: List[Tuple[float, float]], order_n: int, group: str = "Dn") -> List[List[Tuple[float, float]]]:
    """Generate all orbit copies of a stroke under Dn (dihedral) or Cn (cyclic) symmetry."""
    if order_n < 1:
        raise ValueError("order_n must be >= 1")
    orbits: List[List[Tuple[float, float]]] = []
    for k in range(order_n):
        ang = 2.0 * math.pi * k / order_n
        ca, sa = math.cos(ang), math.sin(ang)
        rot = [(x * ca - y * sa, x * sa + y * ca) for x, y in points]
        orbits.append(rot)
        if group.upper() == "DN":
            ref = [(x * ca + y * sa, x * sa - y * ca) for x, y in points]
            orbits.append(ref)
    return orbits


def generate_rosette_preview(out_png: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ts = [i / 180.0 for i in range(181)]
    base_stroke = [(0.18 + 0.72 * t * math.cos(2.3 * t), 0.25 * math.sin(3.8 * t) + 0.12 * t) for t in ts]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 5.0), dpi=140)
    for ax, (grp, n, col) in zip(axes, [("Dn", 8, "#38bdf8"), ("Cn", 12, "#f59e0b")]):
        ax.set_facecolor("#090d16")
        orbits = apply_symmetry_group(base_stroke, n, grp)
        for idx, orb in enumerate(orbits):
            xs, ys = zip(*orb)
            ax.plot(xs, ys, lw=1.4, alpha=0.85, color=col if idx % 2 == 0 else "#f472b6")
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.05, 1.05)
        ax.set_aspect("equal")
        ax.set_title(f"Kaleidoscope Rosette ({grp}, n={n}, {len(orbits)} orbits)", fontsize=11, fontweight="bold")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    return {"D8_orbits": 16, "C12_orbits": 12}


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(generate_rosette_preview(os.path.join(out, "preview.png")))
