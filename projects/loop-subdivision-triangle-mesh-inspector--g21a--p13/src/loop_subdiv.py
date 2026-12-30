"""Loop (1987) subdivision surface for triangle meshes with manifold checks (V2)."""

from __future__ import annotations

import math
from collections import defaultdict
import numpy as np


def octahedron_mesh() -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    verts = np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]], dtype=np.float64)
    faces = [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    return verts, faces


def euler_characteristic(verts: np.ndarray, faces: list[tuple[int, int, int]], count_isolated: bool = False) -> int:
    used_v = {v for f in faces for v in f}
    v_cnt = len(verts) if count_isolated else len(used_v)
    edges = {tuple(sorted((f[i], f[(i + 1) % 3]))) for f in faces for i in range(3)}
    return v_cnt - len(edges) + len(faces)


def loop_subdivide(verts: np.ndarray, faces: list[tuple[int, int, int]]) -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    edge_opp: dict[tuple[int, int], list[int]] = defaultdict(list)
    v_nbrs: dict[int, set[int]] = defaultdict(set)
    b_nbrs: dict[int, set[int]] = defaultdict(set)
    for a, b, c in faces:
        for u, v, opp in ((a, b, c), (b, c, a), (c, a, b)):
            edge_opp[tuple(sorted((u, v)))].append(opp)
            v_nbrs[u].add(v)
            v_nbrs[v].add(u)
    for e, opps in edge_opp.items():
        if len(opps) > 2:
            raise ValueError(f"Non-manifold edge {e} shared by {len(opps)} faces")
        if len(opps) == 1:
            b_nbrs[e[0]].add(e[1])
            b_nbrs[e[1]].add(e[0])

    edge_mid: dict[tuple[int, int], int] = {}
    new_verts = [v.copy() for v in verts]
    for e, opps in edge_opp.items():
        u, v = e
        if len(opps) == 2:
            pos = 0.375 * (verts[u] + verts[v]) + 0.125 * (verts[opps[0]] + verts[opps[1]])
        else:
            pos = 0.5 * (verts[u] + verts[v])
        edge_mid[e] = len(new_verts)
        new_verts.append(pos)

    for i in range(len(verts)):
        if i in b_nbrs:
            if len(b_nbrs[i]) != 2:
                raise ValueError(f"Non-manifold boundary vertex {i} with {len(b_nbrs[i])} boundary neighbors")
            n0, n1 = list(b_nbrs[i])
            new_verts[i] = 0.75 * verts[i] + 0.125 * (verts[n0] + verts[n1])
        else:
            nbrs = list(v_nbrs[i])
            k = len(nbrs)
            if k == 0:
                continue
            beta = 3.0 / 16.0 if k == 3 else (1.0 / k) * (0.625 - (0.375 + 0.25 * math.cos(2.0 * math.pi / k)) ** 2)
            new_verts[i] = (1.0 - k * beta) * verts[i] + beta * sum(verts[j] for j in nbrs)

    new_faces = []
    for a, b, c in faces:
        ab = edge_mid[tuple(sorted((a, b)))]
        bc = edge_mid[tuple(sorted((b, c)))]
        ca = edge_mid[tuple(sorted((c, a)))]
        new_faces.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
    return np.asarray(new_verts, dtype=np.float64), new_faces
