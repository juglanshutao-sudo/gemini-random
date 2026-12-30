"""Charles Loop (1987) Triangle Mesh Subdivision Engine with interior & boundary vertex rules."""
from __future__ import annotations

import math
import numpy as np


def octahedron_mesh() -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    verts = np.array([
        [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]
    ], dtype=np.float64)
    faces = [
        (0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
        (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5),
    ]
    return verts, faces


def euler_characteristic(verts: np.ndarray, faces: list[tuple[int, int, int]]) -> int:
    edges = set()
    for a, b, c in faces:
        for u, v in ((a, b), (b, c), (c, a)):
            edges.add((u, v) if u < v else (v, u))
    return len(verts) - len(edges) + len(faces)


def loop_subdivide(verts: np.ndarray, faces: list[tuple[int, int, int]]) -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    verts = np.asarray(verts, dtype=np.float64)
    n_v = len(verts)
    edge_opp: dict[tuple[int, int], list[int]] = {}
    nbrs: list[set[int]] = [set() for _ in range(n_v)]
    for a, b, c in faces:
        for u, v, opp in ((a, b, c), (b, c, a), (c, a, b)):
            e = (u, v) if u < v else (v, u)
            edge_opp.setdefault(e, []).append(opp)
            nbrs[u].add(v)
            nbrs[v].add(u)

    # 1. Odd (edge) vertices
    edge_list = sorted(edge_opp.keys())
    edge_idx = {e: n_v + i for i, e in enumerate(edge_list)}
    odd_verts = np.zeros((len(edge_list), 3), dtype=np.float64)
    for i, (u, v) in enumerate(edge_list):
        opps = edge_opp[(u, v)]
        if len(opps) == 2:
            odd_verts[i] = 0.375 * (verts[u] + verts[v]) + 0.125 * (verts[opps[0]] + verts[opps[1]])
        else:
            odd_verts[i] = 0.5 * (verts[u] + verts[v])

    # 2. Even (original) vertices
    even_verts = np.zeros_like(verts)
    for vi in range(n_v):
        b_nbrs = [u for u in nbrs[vi] if len(edge_opp[(vi, u) if vi < u else (u, vi)]) == 1]
        if len(b_nbrs) == 2:
            even_verts[vi] = 0.75 * verts[vi] + 0.125 * (verts[b_nbrs[0]] + verts[b_nbrs[1]])
        else:
            k = len(nbrs[vi])
            beta = 3.0 / 16.0 if k == 3 else (1.0 / k) * (5.0 / 8.0 - (3.0 / 8.0 + 0.25 * math.cos(2.0 * math.pi / k)) ** 2)
            even_verts[vi] = (1.0 - k * beta) * verts[vi] + beta * np.sum([verts[u] for u in nbrs[vi]], axis=0)

    all_verts = np.vstack([even_verts, odd_verts])
    new_faces: list[tuple[int, int, int]] = []
    for a, b, c in faces:
        ab = edge_idx[(a, b) if a < b else (b, a)]
        bc = edge_idx[(b, c) if b < c else (c, b)]
        ca = edge_idx[(c, a) if c < a else (a, c)]
        new_faces.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
    return all_verts, new_faces
