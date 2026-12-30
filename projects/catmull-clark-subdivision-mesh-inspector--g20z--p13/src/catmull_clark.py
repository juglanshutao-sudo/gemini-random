"""Exact Catmull-Clark subdivision surface engine supporting closed & open manifold polygon meshes (V2)."""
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
    verts = np.asarray(verts, dtype=np.float64)
    if verts.ndim != 2 or verts.shape[1] != 3 or len(verts) == 0 or not faces:
        raise ValueError("Require non-empty (V, 3) vertex array and non-empty face list")
    n_v = len(verts)
    n_f = len(faces)

    edge_faces: dict[tuple[int, int], list[int]] = {}
    vert_faces: list[list[int]] = [[] for _ in range(n_v)]
    vert_edges: list[set[tuple[int, int]]] = [set() for _ in range(n_v)]
    for fi, f in enumerate(faces):
        if len(f) < 3 or len(set(f)) != len(f):
            raise ValueError(f"Face {fi} must have >= 3 distinct vertices")
        k = len(f)
        for i in range(k):
            a, b = int(f[i]), int(f[(i + 1) % k])
            if not (0 <= a < n_v and 0 <= b < n_v):
                raise ValueError(f"Face {fi} vertex index out of bounds")
            e = (a, b) if a < b else (b, a)
            edge_faces.setdefault(e, []).append(fi)
            if len(edge_faces[e]) > 2:
                raise ValueError(f"Non-manifold edge {e} shared by > 2 faces")
            vert_faces[a].append(fi)
            vert_edges[a].add(e)
            vert_edges[b].add(e)

    for vi in range(n_v):
        if not vert_edges[vi]:
            raise ValueError(f"Isolated vertex {vi} has no incident edges")

    face_pts = np.array([verts[f].mean(axis=0) for f in faces], dtype=np.float64)
    edge_list = sorted(edge_faces.keys())
    edge_idx = {e: i for i, e in enumerate(edge_list)}
    edge_pts = np.zeros((len(edge_list), 3), dtype=np.float64)
    for i, (a, b) in enumerate(edge_list):
        adj_f = edge_faces[(a, b)]
        if len(adj_f) == 2:
            edge_pts[i] = (verts[a] + verts[b] + face_pts[adj_f[0]] + face_pts[adj_f[1]]) / 4.0
        else:
            edge_pts[i] = 0.5 * (verts[a] + verts[b])

    new_orig = np.zeros_like(verts)
    for vi in range(n_v):
        b_edges = [e for e in vert_edges[vi] if len(edge_faces[e]) == 1]
        if b_edges:
            # Open-mesh Catmull-Clark boundary rule: (sum(boundary edge midpoints) + P) / (|b_edges| + 1)
            # For standard 2-boundary-edge vertex, equals (1/8)*prev + (6/8)*P + (1/8)*next
            if len(b_edges) == 2:
                nbrs = [b if a == vi else a for (a, b) in b_edges]
                new_orig[vi] = 0.125 * verts[nbrs[0]] + 0.75 * verts[vi] + 0.125 * verts[nbrs[1]]
            else:
                new_orig[vi] = verts[vi]
        else:
            n = len(vert_edges[vi])
            F = np.mean([face_pts[fi] for fi in vert_faces[vi]], axis=0)
            R = np.mean([0.5 * (verts[a] + verts[b]) for (a, b) in vert_edges[vi]], axis=0)
            new_orig[vi] = (F + 2.0 * R + (n - 3.0) * verts[vi]) / n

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
