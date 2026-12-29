#!/usr/bin/env python3
"""Pure-NumPy 3D CPU Software Rasterizer with Perspective-Correct UV/Normal Interpolation & Z-Buffer."""
from __future__ import annotations
import math
from pathlib import Path
from typing import List, Tuple
import numpy as np
from PIL import Image


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = target - eye
    fn = np.linalg.norm(f)
    f = f / (fn if fn > 1e-12 else 1.0)
    r = np.cross(f, up)
    rn = np.linalg.norm(r)
    if rn < 1e-8:
        alt_up = np.array([0.0, 0.0, 1.0]) if abs(f[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        r = np.cross(f, alt_up)
        rn = np.linalg.norm(r)
    r = r / rn
    u = np.cross(r, f)
    m = np.eye(4, dtype=np.float64)
    m[0, :3] = r
    m[1, :3] = u
    m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def perspective(fov_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float64)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def clip_polygon_near(verts: List[Tuple[np.ndarray, np.ndarray, np.ndarray]], w_min: float = 0.05):
    """Sutherland-Hodgman near-plane clip in homogeneous clip space (w >= w_min)."""
    if not verts:
        return []
    out = []
    n = len(verts)
    for i in range(n):
        c_p, c_n, c_uv = verts[i]
        p_p, p_n, p_uv = verts[(i - 1) % n]
        c_in = c_p[3] >= w_min
        p_in = p_p[3] >= w_min
        if c_in != p_in:
            t = (w_min - p_p[3]) / (c_p[3] - p_p[3])
            ip = p_p + t * (c_p - p_p)
            inorm = p_n + t * (c_n - p_n)
            iuv = p_uv + t * (c_uv - p_uv)
            out.append((ip, inorm, iuv))
        if c_in:
            out.append((c_p, c_n, c_uv))
    return out


class SoftwareRasterizer:
    def __init__(self, width: int = 480, height: int = 360):
        self.width = width
        self.height = height
        self.color = np.zeros((height, width, 3), dtype=np.float64)
        self.zbuf = np.full((height, width), np.inf, dtype=np.float64)
        # Sky gradient background
        ys = np.linspace(0.0, 1.0, height)[:, None]
        self.color[:, :, 0] = 0.08 + 0.10 * ys
        self.color[:, :, 1] = 0.11 + 0.14 * ys
        self.color[:, :, 2] = 0.20 + 0.22 * ys

    def draw_triangle(self, v_clip, v_norm, v_uv, base_color: np.ndarray, checker: bool = False, light_dir=None, cull_backfaces: bool = False):
        if light_dir is None:
            light_dir = np.array([0.55, 0.72, 0.42])
            light_dir /= np.linalg.norm(light_dir)

        clipped = clip_polygon_near([(v_clip[i], v_norm[i], v_uv[i]) for i in range(3)])
        if len(clipped) < 3:
            return

        for tri_i in range(1, len(clipped) - 1):
            tri = [clipped[0], clipped[tri_i], clipped[tri_i + 1]]
            inv_w = np.array([1.0 / v[0][3] for v in tri])
            ndc = np.array([v[0][:3] * inv_w[i] for i, v in enumerate(tri)])
            sx = (ndc[:, 0] * 0.5 + 0.5) * (self.width - 1)
            sy = (1.0 - (ndc[:, 1] * 0.5 + 0.5)) * (self.height - 1)
            sz = ndc[:, 2]

            # Backface / degenerate check in screen space
            area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(area) < 1e-6 or (cull_backfaces and area > 0.0):
                continue

            min_x = max(0, int(math.floor(min(sx))))
            max_x = min(self.width - 1, int(math.ceil(max(sx))))
            min_y = max(0, int(math.floor(min(sy))))
            max_y = min(self.height - 1, int(math.ceil(max(sy))))
            if min_x > max_x or min_y > max_y:
                continue

            px, py = np.meshgrid(np.arange(min_x, max_x + 1) + 0.5, np.arange(min_y, max_y + 1) + 0.5)
            w0 = ((sx[1] - px) * (sy[2] - py) - (sx[2] - px) * (sy[1] - py)) / area
            w1 = ((sx[2] - px) * (sy[0] - py) - (sx[0] - px) * (sy[2] - py)) / area
            w2 = 1.0 - w0 - w1
            mask = (w0 >= 0.0) & (w1 >= 0.0) & (w2 >= 0.0)
            if not np.any(mask):
                continue

            # Perspective-correct interpolation via 1/w
            interp_inv_w = w0 * inv_w[0] + w1 * inv_w[1] + w2 * inv_w[2]
            depth = w0 * sz[0] + w1 * sz[1] + w2 * sz[2]

            sub_z = self.zbuf[min_y:max_y + 1, min_x:max_x + 1]
            z_pass = mask & (depth < sub_z) & (depth >= -1.0) & (depth <= 1.0)
            if not np.any(z_pass):
                continue

            sub_z[z_pass] = depth[z_pass]
            # Perspective-correct UV & Normal
            u_over_w = (w0 * tri[0][2][0] * inv_w[0] + w1 * tri[1][2][0] * inv_w[1] + w2 * tri[2][2][0] * inv_w[2])
            v_over_w = (w0 * tri[0][2][1] * inv_w[0] + w1 * tri[1][2][1] * inv_w[1] + w2 * tri[2][2][1] * inv_w[2])
            u = u_over_w / np.maximum(interp_inv_w, 1e-9)
            v = v_over_w / np.maximum(interp_inv_w, 1e-9)

            nx = (w0 * tri[0][1][0] * inv_w[0] + w1 * tri[1][1][0] * inv_w[1] + w2 * tri[2][1][0] * inv_w[2]) / np.maximum(interp_inv_w, 1e-9)
            ny = (w0 * tri[0][1][1] * inv_w[0] + w1 * tri[1][1][1] * inv_w[1] + w2 * tri[2][1][1] * inv_w[2]) / np.maximum(interp_inv_w, 1e-9)
            nz = (w0 * tri[0][1][2] * inv_w[0] + w1 * tri[1][1][2] * inv_w[1] + w2 * tri[2][1][2] * inv_w[2]) / np.maximum(interp_inv_w, 1e-9)
            nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
            ndotl = np.clip((nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2]) / nlen, 0.0, 1.0)
            shade = 0.22 + 0.78 * ndotl

            sub_col = self.color[min_y:max_y + 1, min_x:max_x + 1]
            if checker:
                chk = ((np.floor(u * 6.0).astype(np.int32) + np.floor(v * 6.0).astype(np.int32)) & 1)
                albedo = np.where(chk[:, :, None] == 0, base_color, base_color * 0.35 + 0.55)
            else:
                albedo = base_color
            shaded = np.clip(albedo * shade[:, :, None], 0.0, 1.0)
            sub_col[z_pass] = shaded[z_pass]

    def save_outputs(self, out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        img = Image.fromarray((np.clip(self.color, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")
        img.save(out_dir / "render_scene.png")
        finite = np.isfinite(self.zbuf)
        depth_vis = np.zeros_like(self.zbuf)
        if np.any(finite):
            zmin, zmax = self.zbuf[finite].min(), self.zbuf[finite].max()
            depth_vis[finite] = 1.0 - (self.zbuf[finite] - zmin) / max(1e-6, zmax - zmin)
        d_img = Image.fromarray((np.clip(depth_vis, 0.0, 1.0) * 255).astype(np.uint8), mode="L")
        d_img.save(out_dir / "zbuffer_depth.png")


def build_demo_scene(out_dir: Path) -> None:
    rast = SoftwareRasterizer(480, 360)
    view = look_at(np.array([2.6, 2.0, 3.6]), np.array([0.0, 0.3, 0.0]), np.array([0.0, 1.0, 0.0]))
    proj = perspective(48.0, 480.0 / 360.0, 0.2, 30.0)
    mvp = proj @ view

    def emit_quad(p0, p1, p2, p3, norm, col, checker=False):
        pts = [p0, p1, p2, p3]
        uvs = [np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([1.0, 1.0]), np.array([0.0, 1.0])]
        clips = [mvp @ np.array([p[0], p[1], p[2], 1.0]) for p in pts]
        n = np.array(norm, dtype=np.float64)
        rast.draw_triangle([clips[0], clips[1], clips[2]], [n, n, n], [uvs[0], uvs[1], uvs[2]], np.array(col), checker=checker)
        rast.draw_triangle([clips[0], clips[2], clips[3]], [n, n, n], [uvs[0], uvs[2], uvs[3]], np.array(col), checker=checker)

    # Checkerboard floor plane (shows perspective-correct UV convergence!)
    emit_quad([-3.2, 0.0, -3.2], [3.2, 0.0, -3.2], [3.2, 0.0, 3.2], [-3.2, 0.0, 3.2], [0, 1, 0], [0.22, 0.58, 0.85], checker=True)

    # Textured Cube resting on floor (front-left)
    c = np.array([-0.6, 0.65, 0.2])
    s = 0.65
    faces = [
        ([c+[-s,-s,s], c+[s,-s,s], c+[s,s,s], c+[-s,s,s]], [0,0,1]),
        ([c+[s,-s,-s], c+[-s,-s,-s], c+[-s,s,-s], c+[s,s,-s]], [0,0,-1]),
        ([c+[-s,s,s], c+[s,s,s], c+[s,s,-s], c+[-s,s,-s]], [0,1,0]),
        ([c+[s,-s,s], c+[s,-s,-s], c+[s,s,-s], c+[s,s,s]], [1,0,0]),
        ([c+[-s,-s,-s], c+[-s,-s,s], c+[-s,s,s], c+[-s,s,-s]], [-1,0,0]),
    ]
    for pts, n in faces:
        emit_quad(*pts, n, [0.92, 0.42, 0.22], checker=True)

    # Second taller occluding/occluded pillar (back-right) to show Z-buffer depth sorting
    p = np.array([0.85, 0.9, -0.45])
    rx, ry, rz = 0.45, 0.9, 0.45
    p_faces = [
        ([p+[-rx,-ry,rz], p+[rx,-ry,rz], p+[rx,ry,rz], p+[-rx,ry,rz]], [0,0,1]),
        ([p+[rx,-ry,rz], p+[rx,-ry,-rz], p+[rx,ry,-rz], p+[rx,ry,rz]], [1,0,0]),
        ([p+[-rx,ry,rz], p+[rx,ry,rz], p+[rx,ry,-rz], p+[-rx,ry,-rz]], [0,1,0]),
        ([p+[-rx,-ry,-rz], p+[-rx,-ry,rz], p+[-rx,ry,rz], p+[-rx,ry,-rz]], [-1,0,0]),
    ]
    for pts, n in p_faces:
        emit_quad(*pts, n, [0.18, 0.80, 0.56], checker=False)

    rast.save_outputs(out_dir)


if __name__ == "__main__":
    build_demo_scene(Path(__file__).resolve().parent.parent / "results")
    print("P15 software rasterizer rendered scene & Z-buffer PNGs.")
