"""Vogel Phyllotaxis Golden-Angle Generator, Parastichy Fibonacci Arm Detector & SVG Exporter."""
import math
from typing import Dict, List, Tuple

GOLDEN_ANGLE_DEG = 180.0 * (3.0 - math.sqrt(5.0))  # ~137.50776405 deg


def generate_vogel_points(n: int = 300, angle_deg: float = GOLDEN_ANGLE_DEG, scale: float = 8.0) -> List[Dict[str, float]]:
    ang_rad = math.radians(angle_deg)
    pts = []
    for k in range(1, n + 1):
        r = scale * math.sqrt(k)
        theta = k * ang_rad
        pts.append({"index": k, "r": r, "theta": theta, "x": r * math.cos(theta), "y": r * math.sin(theta)})
    return pts


def detect_parastichy_pair(n: int = 400, angle_deg: float = GOLDEN_ANGLE_DEG) -> Tuple[int, int]:
    """Identify the two dominant parastichy spiral arm counts from nearest-neighbor index differences."""
    if n < 2:
        raise ValueError('n must be >= 2')
    pts = generate_vogel_points(n=n, angle_deg=angle_deg, scale=1.0)
    # Inspect an outer ring point (e.g., index 300) and find its 2 closest neighbors with smaller index
    ref = pts[min(n - 1, int(n * 0.75))]
    dists = []
    for p in pts:
        if p["index"] == ref["index"]:
            continue
        d = math.hypot(p["x"] - ref["x"], p["y"] - ref["y"])
        diff = abs(p["index"] - ref["index"])
        dists.append((d, diff))
    dists.sort(key=lambda t: t[0])
    unique_diffs = []
    for _, diff in dists:
        if diff not in unique_diffs:
            unique_diffs.append(diff)
        if len(unique_diffs) == 2:
            break
    unique_diffs.sort()
    return (unique_diffs[0], unique_diffs[1]) if len(unique_diffs) == 2 else (1, 1)


def packing_uniformity_cv(n: int = 300, angle_deg: float = GOLDEN_ANGLE_DEG) -> float:
    """Coefficient of variation of nearest-neighbor distances (lower = more uniform packing)."""
    if n < 5:
        raise ValueError('n must be >= 5')
    pts = generate_vogel_points(n=n, angle_deg=angle_deg, scale=1.0)
    win = max(60, int(4.0 * math.sqrt(n)))
    nn = []
    for i in range(n // 5, int(n * 0.85)):
        best = 1e9
        xi, yi = pts[i]["x"], pts[i]["y"]
        for j in range(max(0, i - win), min(n, i + win)):
            if i == j:
                continue
            d = math.hypot(pts[j]["x"] - xi, pts[j]["y"] - yi)
            if d < best:
                best = d
        nn.append(best)
    mean = sum(nn) / len(nn)
    var = sum((x - mean) ** 2 for x in nn) / len(nn)
    return math.sqrt(var) / max(mean, 1e-12)


def export_svg(n: int = 250, angle_deg: float = GOLDEN_ANGLE_DEG, scale: float = 8.0) -> str:
    pts = generate_vogel_points(n=n, angle_deg=angle_deg, scale=scale)
    max_r = scale * math.sqrt(n) + 16
    w = math.ceil(2 * max_r)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-max_r:.1f} {-max_r:.1f} {w} {w}" style="background:#090d16">']
    for p in pts:
        hue = (p["index"] * 1.4) % 360
        rad = 2.2 + 2.5 * math.sqrt(p["index"] / n)
        lines.append(f'  <circle cx="{p["x"]:.2f}" cy="{p["y"]:.2f}" r="{rad:.2f}" fill="hsl({hue:.1f},75%,60%)"/>')
    lines.append("</svg>")
    return "\n".join(lines)
