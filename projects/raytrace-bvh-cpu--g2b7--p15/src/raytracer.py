#!/usr/bin/env python3
"""
P15: raytrace-bvh-cpu — Pure-NumPy CPU Ray Tracer with Binned SAH-BVH & Dielectric Fresnel Glass.
Implements:
- Binned Surface Area Heuristic (SAH) Bounding Volume Hierarchy (BVH)
- Exact Schlick Fresnel with Total Internal Reflection (TIR) using cos(theta_t) when eta1 > eta2 (De Greve 2006)
- Direct BVH vs Brute-Force intersection equivalence verification & speedup benchmark
- Clean 3D scene render (dielectric glass sphere, brushed gold metal, matte coral, cluster of 48 spheres, checkerboard floor)
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image


@dataclass
class Sphere:
    center: np.ndarray
    radius: float
    material: str  # "diffuse", "metal", "dielectric"
    albedo: np.ndarray
    param: float = 0.0  # fuzz for metal, IOR for dielectric

    def aabb(self) -> Tuple[np.ndarray, np.ndarray]:
        r = np.array([self.radius, self.radius, self.radius], dtype=np.float64)
        return self.center - r, self.center + r


@dataclass
class BVHNode:
    bmin: np.ndarray
    bmax: np.ndarray
    left: Optional["BVHNode"] = None
    right: Optional["BVHNode"] = None
    indices: Optional[List[int]] = None


def aabb_surface_area(bmin: np.ndarray, bmax: np.ndarray) -> float:
    d = np.maximum(bmax - bmin, 0.0)
    return 2.0 * float(d[0] * d[1] + d[1] * d[2] + d[2] * d[0])


def build_sah_bvh(spheres: List[Sphere], indices: Optional[List[int]] = None, leaf_size: int = 2, n_bins: int = 8) -> BVHNode:
    if indices is None:
        indices = list(range(len(spheres)))
    aabbs = [spheres[i].aabb() for i in indices]
    bmin = np.min([a[0] for a in aabbs], axis=0)
    bmax = np.max([a[1] for a in aabbs], axis=0)

    if len(indices) <= leaf_size:
        return BVHNode(bmin=bmin, bmax=bmax, indices=indices)

    parent_sa = max(aabb_surface_area(bmin, bmax), 1e-9)
    best_cost = float(len(indices))  # Leaf cost baseline
    best_split: Optional[Tuple[List[int], List[int]]] = None

    centroids = np.array([spheres[i].center for i in indices])
    cmin = np.min(centroids, axis=0)
    cmax = np.max(centroids, axis=0)

    for axis in range(3):
        span = cmax[axis] - cmin[axis]
        if span < 1e-7:
            continue
        for b in range(1, n_bins):
            split_pos = cmin[axis] + span * (b / n_bins)
            left_idx = [indices[k] for k in range(len(indices)) if centroids[k, axis] < split_pos]
            right_idx = [indices[k] for k in range(len(indices)) if centroids[k, axis] >= split_pos]
            if not left_idx or not right_idx:
                continue
            l_aabbs = [spheres[i].aabb() for i in left_idx]
            r_aabbs = [spheres[i].aabb() for i in right_idx]
            l_sa = aabb_surface_area(np.min([a[0] for a in l_aabbs], axis=0), np.max([a[1] for a in l_aabbs], axis=0))
            r_sa = aabb_surface_area(np.min([a[0] for a in r_aabbs], axis=0), np.max([a[1] for a in r_aabbs], axis=0))
            cost = 0.25 + (l_sa * len(left_idx) + r_sa * len(right_idx)) / parent_sa
            if cost < best_cost:
                best_cost = cost
                best_split = (left_idx, right_idx)

    if best_split is None:
        return BVHNode(bmin=bmin, bmax=bmax, indices=indices)

    return BVHNode(
        bmin=bmin,
        bmax=bmax,
        left=build_sah_bvh(spheres, best_split[0], leaf_size, n_bins),
        right=build_sah_bvh(spheres, best_split[1], leaf_size, n_bins),
    )


def hit_aabb(ro: np.ndarray, inv_rd: np.ndarray, bmin: np.ndarray, bmax: np.ndarray, t_max: float) -> Tuple[bool, float]:
    t0 = (bmin - ro) * inv_rd
    t1 = (bmax - ro) * inv_rd
    tmin = float(np.max(np.minimum(t0, t1)))
    tmax = float(np.min(np.maximum(t0, t1)))
    t_enter = max(1e-4, tmin)
    return (tmax >= t_enter and t_enter < t_max), t_enter


def hit_sphere(ro: np.ndarray, rd: np.ndarray, s: Sphere, t_max: float) -> Optional[float]:
    oc = ro - s.center
    b = float(np.dot(oc, rd))
    c = float(np.dot(oc, oc)) - s.radius * s.radius
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t = -b - sq
    if 1e-4 < t < t_max:
        return t
    t = -b + sq
    if 1e-4 < t < t_max:
        return t
    return None


def intersect_bvh(ro: np.ndarray, rd: np.ndarray, root: BVHNode, spheres: List[Sphere], t_max: float = 1e9) -> Tuple[Optional[int], float, int]:
    inv_rd = np.empty(3, dtype=np.float64)
    mask = np.abs(rd) > 1e-12
    inv_rd[mask] = 1.0 / rd[mask]
    inv_rd[~mask] = np.copysign(1e12, rd[~mask])
    best_idx: Optional[int] = None
    best_t = t_max
    tests = 0
    stack: List[BVHNode] = [root]
    while stack:
        node = stack.pop()
        hit, t_ent = hit_aabb(ro, inv_rd, node.bmin, node.bmax, best_t)
        if not hit or t_ent >= best_t:
            continue
        if node.indices is not None:
            for idx in node.indices:
                tests += 1
                t = hit_sphere(ro, rd, spheres[idx], best_t)
                if t is not None and t < best_t:
                    best_t = t
                    best_idx = idx
        else:
            if node.left is not None:
                stack.append(node.left)
            if node.right is not None:
                stack.append(node.right)
    return best_idx, best_t, tests


def intersect_bruteforce(ro: np.ndarray, rd: np.ndarray, spheres: List[Sphere], t_max: float = 1e9) -> Tuple[Optional[int], float, int]:
    best_idx: Optional[int] = None
    best_t = t_max
    for idx, s in enumerate(spheres):
        t = hit_sphere(ro, rd, s, best_t)
        if t is not None and t < best_t:
            best_t = t
            best_idx = idx
    return best_idx, best_t, len(spheres)


def schlick_fresnel(cos_theta_i: float, n1: float, n2: float) -> Tuple[float, bool]:
    """Exact Schlick approximation with TIR handling using cos(theta_t) when exiting denser medium (n1 > n2)."""
    r0 = ((n1 - n2) / (n1 + n2)) ** 2
    cos_x = max(0.0, min(1.0, cos_theta_i))
    if n1 > n2:
        eta = n1 / n2
        sin2_t = eta * eta * max(0.0, 1.0 - cos_x * cos_x)
        if sin2_t > 1.0:
            return 1.0, True  # Total Internal Reflection
        cos_x = math.sqrt(max(0.0, 1.0 - sin2_t))
    x = 1.0 - cos_x
    return r0 + (1.0 - r0) * (x ** 5), False


def build_scene() -> List[Sphere]:
    spheres: List[Sphere] = [
        # Hero spheres
        Sphere(np.array([-1.15, 0.55, -2.5]), 0.55, "dielectric", np.array([0.96, 0.99, 1.0]), param=1.52),
        Sphere(np.array([0.05, 0.60, -2.8]), 0.60, "metal", np.array([0.92, 0.74, 0.38]), param=0.04),
        Sphere(np.array([1.25, 0.52, -2.35]), 0.52, "diffuse", np.array([0.85, 0.30, 0.25]), param=0.0),
    ]
    # Deterministic ring/field of 45 smaller accent spheres to exercise SAH-BVH
    rng = np.random.default_rng(20261230)
    palette = [
        np.array([0.16, 0.62, 0.56]),
        np.array([0.91, 0.77, 0.42]),
        np.array([0.27, 0.48, 0.62]),
        np.array([0.90, 0.44, 0.32]),
        np.array([0.85, 0.88, 0.92]),
    ]
    for _ in range(45):
        r = float(rng.uniform(0.11, 0.21))
        x = float(rng.uniform(-3.4, 3.4))
        z = float(rng.uniform(-6.2, -1.2))
        c = np.array([x, r, z])
        if any(np.linalg.norm(c - s.center) < (r + s.radius + 0.08) for s in spheres):
            continue
        mat_roll = float(rng.random())
        if mat_roll < 0.22:
            spheres.append(Sphere(c, r, "dielectric", np.array([0.95, 0.98, 1.0]), param=1.5))
        elif mat_roll < 0.52:
            spheres.append(Sphere(c, r, "metal", palette[int(rng.integers(0, len(palette)))], param=0.08))
        else:
            spheres.append(Sphere(c, r, "diffuse", palette[int(rng.integers(0, len(palette)))], param=0.0))
    return spheres


LIGHT_DIR = np.array([0.55, 0.78, 0.30])
LIGHT_DIR = LIGHT_DIR / np.linalg.norm(LIGHT_DIR)


def sky_color(rd: np.ndarray) -> np.ndarray:
    t = 0.5 * (rd[1] + 1.0)
    base = (1.0 - t) * np.array([0.92, 0.95, 0.99]) + t * np.array([0.32, 0.56, 0.88])
    sun = max(0.0, float(np.dot(rd, LIGHT_DIR))) ** 48
    return base + sun * np.array([1.2, 1.05, 0.8])


def trace_ray(ro: np.ndarray, rd: np.ndarray, bvh: BVHNode, spheres: List[Sphere], depth: int = 0) -> np.ndarray:
    if depth >= 5:
        return np.zeros(3)

    idx, t_sph, _ = intersect_bvh(ro, rd, bvh, spheres, t_max=1e6)
    # Infinite checkerboard ground plane at y = 0
    t_plane = None
    if rd[1] < -1e-6:
        tp = -ro[1] / rd[1]
        if 1e-4 < tp < t_sph:
            t_plane = tp

    if t_plane is not None:
        hit_p = ro + t_plane * rd
        n = np.array([0.0, 1.0, 0.0])
        checker = (int(math.floor(hit_p[0] * 1.4)) + int(math.floor(hit_p[2] * 1.4))) & 1
        albedo = np.array([0.84, 0.86, 0.88]) if checker == 0 else np.array([0.22, 0.25, 0.30])
        # Shadow ray
        s_idx, _, _ = intersect_bvh(hit_p + n * 1e-3, LIGHT_DIR, bvh, spheres, t_max=1e4)
        shadow = (0.72 if spheres[s_idx].material == "dielectric" else 0.28) if s_idx is not None else 1.0
        diff = max(0.0, float(np.dot(n, LIGHT_DIR))) * shadow
        col = albedo * (0.25 + 0.75 * diff)
        # Subtle floor reflection
        refl_d = rd - 2.0 * float(np.dot(rd, n)) * n
        if depth < 2:
            col = 0.86 * col + 0.14 * trace_ray(hit_p + n * 1e-3, refl_d, bvh, spheres, depth + 1)
        return col

    if idx is None:
        return sky_color(rd)

    s = spheres[idx]
    hit_p = ro + t_sph * rd
    outward_n = (hit_p - s.center) / s.radius
    front_face = float(np.dot(rd, outward_n)) < 0.0
    n = outward_n if front_face else -outward_n

    if s.material == "diffuse":
        s_idx, _, _ = intersect_bvh(hit_p + n * 1e-3, LIGHT_DIR, bvh, spheres, t_max=1e4)
        shadow = (0.72 if spheres[s_idx].material == "dielectric" else 0.25) if s_idx is not None else 1.0
        ndotl = max(0.0, float(np.dot(n, LIGHT_DIR)))
        hemi = 0.5 * (n[1] + 1.0)
        ambient = 0.22 * (hemi * np.array([0.75, 0.85, 1.0]) + (1.0 - hemi) * np.array([0.35, 0.33, 0.30]))
        return s.albedo * (ambient + 0.82 * ndotl * shadow)

    if s.material == "metal":
        refl_d = rd - 2.0 * float(np.dot(rd, n)) * n
        refl_d = refl_d / np.linalg.norm(refl_d)
        spec = max(0.0, float(np.dot(refl_d, LIGHT_DIR))) ** 32
        return s.albedo * trace_ray(hit_p + n * 1e-3, refl_d, bvh, spheres, depth + 1) + 0.35 * spec

    # Dielectric glass with exact Schlick Fresnel + TIR
    n1, n2 = (1.0, s.param) if front_face else (s.param, 1.0)
    eta = n1 / n2
    cos_i = min(1.0, float(np.dot(-rd, n)))
    F, is_tir = schlick_fresnel(cos_i, n1, n2)
    refl_d = rd - 2.0 * float(np.dot(rd, n)) * n
    refl_d /= np.linalg.norm(refl_d)
    refl_col = trace_ray(hit_p + n * 1e-3, refl_d, bvh, spheres, depth + 1)
    if is_tir:
        return s.albedo * refl_col
    r_perp = eta * (rd + cos_i * n)
    r_para = -math.sqrt(max(0.0, 1.0 - float(np.dot(r_perp, r_perp)))) * n
    refr_d = r_perp + r_para
    refr_d /= np.linalg.norm(refr_d)
    refr_col = trace_ray(hit_p - n * 1e-3, refr_d, bvh, spheres, depth + 1)
    return s.albedo * (F * refl_col + (1.0 - F) * refr_col)


def render_and_benchmark(width: int = 320, height: int = 180) -> Tuple[np.ndarray, Dict]:
    spheres = build_scene()
    t0 = time.perf_counter()
    bvh = build_sah_bvh(spheres, leaf_size=2, n_bins=8)
    bvh_build_ms = (time.perf_counter() - t0) * 1000.0

    cam_pos = np.array([0.0, 1.35, 0.95])
    look_at = np.array([0.0, 0.45, -2.5])
    fwd = look_at - cam_pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    aspect = width / height
    fov_scale = math.tan(math.radians(46.0) * 0.5)

    # 1. Exact BVH vs Brute-Force primary-ray equivalence & speedup test on 600 rays
    rng = np.random.default_rng(42)
    test_rays = []
    for _ in range(600):
        u = (float(rng.random()) * 2.0 - 1.0) * aspect * fov_scale
        v = (float(rng.random()) * 2.0 - 1.0) * fov_scale
        rd = fwd + u * right + v * up
        rd /= np.linalg.norm(rd)
        test_rays.append(rd)

    t0 = time.perf_counter()
    bf_hits, bf_tests = [], 0
    for rd in test_rays:
        i, t, n = intersect_bruteforce(cam_pos, rd, spheres)
        bf_hits.append((i, round(t, 7)))
        bf_tests += n
    bf_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    bvh_hits, bvh_tests = [], 0
    for rd in test_rays:
        i, t, n = intersect_bvh(cam_pos, rd, bvh, spheres)
        bvh_hits.append((i, round(t, 7)))
        bvh_tests += n
    bvh_ms = (time.perf_counter() - t0) * 1000.0

    mismatches = sum(1 for a, b in zip(bf_hits, bvh_hits) if a != b)

    # 2. Render scene PNG (2x2 stratified supersampling on hero image)
    t_ren0 = time.perf_counter()
    img = np.zeros((height, width, 3), dtype=np.float64)
    offsets = [(-0.25, -0.25), (0.25, 0.25)]
    for y in range(height):
        for x in range(width):
            acc = np.zeros(3)
            for ox, oy in offsets:
                px = ((x + 0.5 + ox) / width * 2.0 - 1.0) * aspect * fov_scale
                py = (1.0 - (y + 0.5 + oy) / height * 2.0) * fov_scale
                rd = fwd + px * right + py * up
                rd /= np.linalg.norm(rd)
                acc += trace_ray(cam_pos, rd, bvh, spheres, depth=0)
            img[y, x] = acc / len(offsets)
    render_s = time.perf_counter() - t_ren0

    # Reinhard tone-map + gamma 2.2
    img = img / (1.0 + img)
    img_u8 = np.clip((img ** (1.0 / 2.2)) * 255.0, 0, 255).astype(np.uint8)

    metrics = {
        "width": width,
        "height": height,
        "sphere_count": len(spheres),
        "bvh_build_ms": round(bvh_build_ms, 3),
        "equivalence_rays": len(test_rays),
        "equivalence_mismatches": mismatches,
        "bruteforce_sphere_tests": bf_tests,
        "bvh_sphere_tests": bvh_tests,
        "test_reduction_ratio": round(bf_tests / max(1, bvh_tests), 2),
        "bruteforce_ms": round(bf_ms, 3),
        "bvh_ms": round(bvh_ms, 3),
        "render_seconds": round(render_s, 3),
    }
    return img_u8, metrics


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    img_u8, metrics = render_and_benchmark(width=320, height=180)
    ev = root / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img_u8).save(ev / "p15_raytrace_bvh.png")
    (ev / "results.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
