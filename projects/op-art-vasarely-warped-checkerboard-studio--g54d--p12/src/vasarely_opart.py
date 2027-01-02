"""Victor Vasarely Op-Art Spherical Bulge & Saddle Distortion Grid Generator."""
from __future__ import annotations
import math
import os
import numpy as np


def render_vasarely_field(size: int = 512, freq: float = 18.0, radius: float = 0.72, strength: float = 0.58, mode: str = "sphere") -> np.ndarray:
    """Compute warped checkerboard RGB image in [0, 1] with subtle radial shading."""
    lin = np.linspace(-1.0, 1.0, size)
    x, y = np.meshgrid(lin, lin)
    r = np.sqrt(x * x + y * y)
    mask = r < radius
    rn = np.where(mask, r / radius, 1.0)
    if mode == "sphere":
        # Spherical lens magnification warp
        scale = np.where(mask, np.sin(rn * (math.pi / 2.0)) ** (1.0 + strength) / np.maximum(rn, 1e-6), 1.0)
        u, v = x * scale, y * scale
    else:
        # Hyperbolic saddle twist
        ang = np.where(mask, strength * (1.0 - rn) ** 2 * np.cos(2.0 * np.arctan2(y, x)), 0.0)
        u = x * np.cos(ang) - y * np.sin(ang)
        v = x * np.sin(ang) + y * np.cos(ang)

    checker = ((np.floor((u + 1.0) * freq * 0.5).astype(int) + np.floor((v + 1.0) * freq * 0.5).astype(int)) & 1).astype(np.float64)
    # Subtle depth luminance modulation inside sphere
    shade = np.where(mask, 0.78 + 0.22 * np.sqrt(np.maximum(1.0 - rn * rn, 0.0)), 0.88)
    rgb = np.zeros((size, size, 3), dtype=np.float64)
    # Warm ivory vs deep indigo-charcoal palette
    rgb[..., 0] = np.where(checker > 0.5, 0.96 * shade, 0.09 * shade)
    rgb[..., 1] = np.where(checker > 0.5, 0.94 * shade, 0.12 * shade)
    rgb[..., 2] = np.where(checker > 0.5, 0.88 * shade, 0.22 * shade)
    return np.clip(rgb, 0.0, 1.0)


def generate_preview(out_png: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    img_sphere = render_vasarely_field(480, freq=20.0, radius=0.76, strength=0.62, mode="sphere")
    img_saddle = render_vasarely_field(480, freq=20.0, radius=0.82, strength=1.15, mode="saddle")

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 5.0), dpi=140)
    axes[0].imshow(img_sphere)
    axes[0].set_title("Vasarely Vega-Style Spherical Bulge", fontsize=11, fontweight="bold")
    axes[0].axis("off")
    axes[1].imshow(img_saddle)
    axes[1].set_title("Hyperbolic Saddle Optical Warp", fontsize=11, fontweight="bold")
    axes[1].axis("off")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    return {"sphere_mean_luma": round(float(img_sphere.mean()), 4), "saddle_mean_luma": round(float(img_saddle.mean()), 4)}


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(generate_preview(os.path.join(out, "preview.png")))
