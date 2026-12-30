"""Exact Catmull-Clark subdivision surface engine on arbitrary closed manifold polygon meshes."""
from __future__ import annotations

import numpy as np


def unit_cube_mesh() -> tuple[np.ndarray, list[list[int]]]:
    verts = np.array([
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
    ], dtype=np.float64)
    faces = [
        [0, 3, 2, 1], [4, 5, 6, 7],
        [0, 1, 5, 4], [2, 3, 7, 6],
        [0, 4, 7, 3], [1, 2, 6, 5],
    ]
    return verts, faces


def euler_characteristic(verts: np.ndarray, faces: list[list[int]]) -> int:
    edges = set()
    for f in faces:
        k = len(f)
        for i in range(k):
            a, b = f[i], f[(i + 1) % k]
            edges.add((a, b) if a < b else (b, a))
    return len(verts) - len(edges) + len(faces)


def catmull_clark_step(verts: np.ndarray, faces: list[list[int]]) -> tuple[np.ndarray, list[list[int]]]:
    n_v = len(verts)
    n_f = len(faces)
    # 1. Face points
    face_pts = np.array([verts[f].mean(axis=0) for f in faces], dtype=np.float64)

    # Map undirected edges -> adjacent face indices
    edge_faces: dict[tuple[int, int], list[int]] = {}
    vert_faces: list[list[int]] = [[] for _ in range(n_v)]
    vert_edges: list[set[tuple[int, int]]] = [set() for _ in range(n_v)]
    for fi, f in enumerate(faces):
        k = len(f)
        for i in range(k):
            a, b = f[i], f[(i + 1) % k]
            e = (a, b) if a < b else (b, a)
            edge_faces.setdefault(e, []).append(fi)
            vert_faces[a].append(fi)
            vert_edges[a].add(e)
            vert_edges[b].add(e)

    # 2. Edge points
    edge_list = sorted(edge_faces.keys())
    edge_idx = {e: i for i, e in enumerate(edge_list)}
    edge_pts = np.zeros((len(edge_list), 3), dtype=np.float64)
    for i, (a, b) in enumerate(edge_list):
        adj_f = edge_faces[(a, b)]
        if len(adj_f) == 2:
            edge_pts[i] = (verts[a] + verts[b] + face_pts[adj_f[0]] + face_pts[adj_f[1]]) / 4.0
        else:
            edge_pts[i] = 0.5 * (verts[a] + verts[b])

    # 3. Updated original vertices: (F + 2R + (n-3)P) / n
    new_orig = np.zeros_like(verts)
    for vi in range(n_v):
        n = len(vert_edges[vi])
        F = np.mean([face_pts[fi] for fi in vert_faces[vi]], axis=0)
        R = np.mean([0.5 * (verts[a] + verts[b]) for (a, b) in vert_edges[vi]], axis=0)
        new_orig[vi] = (F + 2.0 * R + (n - 3.0) * verts[vi]) / n

    # Combine vertices: [orig (0..n_v-1), face_pts (n_v..n_v+n_f-1), edge_pts (n_v+n_f..)]
    all_verts = np.vstack([new_orig, face_pts, edge_pts])
    f_off = n_v
    e_off = n_v + n_f

    new_faces: list[list[int]] = []
    for fi, f in enumerate(faces):
        k = len(f)
        fp = f_off + fi
        for i in range(k):
            v = f[i]
            v_next = f[(i + 1) % k]
            v_prev = f[(i - 1) % k]
            e1 = edge_idx[(v, v_next) if v < v_next else (v_next, v)] + e_off
            e2 = edge_idx[(v_prev, v) if v_prev < v else (v, v_prev)] + e_off
            new_faces.append([v, e1, fp, e2])
    return all_verts, new_faces
