"""Lowest Common Ancestor (LCA) query engines for rooted trees (V2 hardened)."""
from __future__ import annotations
import random
from typing import List, Tuple


def generate_tree(n: int, shape: str = "random", seed: int = 42) -> Tuple[List[int], List[List[int]]]:
    """Generate a rooted tree on 0..n-1 rooted at 0. Returns (parent, children)."""
    if n < 1:
        raise ValueError(f"Tree size n must be >= 1, got {n}")
    rng = random.Random(seed)
    parent = [-1] * n
    children: List[List[int]] = [[] for _ in range(n)]
    if n == 1:
        return parent, children
    if shape == "random":
        for i in range(1, n):
            p = rng.randrange(0, i)
            parent[i] = p
            children[p].append(i)
    elif shape == "balanced":
        for i in range(1, n):
            p = (i - 1) // 2
            parent[i] = p
            children[p].append(i)
    elif shape == "skewed":
        for i in range(1, n):
            p = i - 1 if rng.random() < 0.85 else rng.randrange(0, i)
            parent[i] = p
            children[p].append(i)
    elif shape == "caterpillar":
        spine = min(n, max(2, n // 2))
        for i in range(1, spine):
            parent[i] = i - 1
            children[i - 1].append(i)
        for i in range(spine, n):
            p = rng.randrange(0, spine)
            parent[i] = p
            children[p].append(i)
    elif shape == "chain":
        for i in range(1, n):
            parent[i] = i - 1
            children[i - 1].append(i)
    else:
        raise ValueError(f"Unknown shape: {shape}")
    return parent, children


class NaiveLCA:
    """O(N) preprocessing, O(depth) per query via parent walk."""
    name = "Naive Parent Walk"

    def __init__(self, parent: List[int], children: List[List[int]]):
        if not parent:
            raise ValueError("Tree must be non-empty")
        self.parent = parent
        n = len(parent)
        self.depth = [0] * n
        stack = [0]
        while stack:
            u = stack.pop()
            du = self.depth[u] + 1
            for v in children[u]:
                self.depth[v] = du
                stack.append(v)

    def lca(self, u: int, v: int) -> int:
        depth = self.depth
        parent = self.parent
        while depth[u] > depth[v]:
            u = parent[u]
        while depth[v] > depth[u]:
            v = parent[v]
        while u != v:
            u = parent[u]
            v = parent[v]
        return u


class BinaryLiftingLCA:
    """O(N log N) preprocessing, O(log N) per query."""
    name = "Binary Lifting"

    def __init__(self, parent: List[int], children: List[List[int]]):
        if not parent:
            raise ValueError("Tree must be non-empty")
        n = len(parent)
        self.log = max(1, (n - 1).bit_length())
        self.depth = [0] * n
        up0 = [0] * n
        stack = [0]
        while stack:
            u = stack.pop()
            du = self.depth[u] + 1
            for v in children[u]:
                self.depth[v] = du
                up0[v] = u
                stack.append(v)
        up = [up0]
        for k in range(1, self.log):
            prev = up[k - 1]
            cur = [prev[prev[i]] for i in range(n)]
            up.append(cur)
        self.up = up

    def lca(self, u: int, v: int) -> int:
        depth = self.depth
        up = self.up
        if depth[u] < depth[v]:
            u, v = v, u
        diff = depth[u] - depth[v]
        k = 0
        while diff:
            if diff & 1:
                u = up[k][u]
            diff >>= 1
            k += 1
        if u == v:
            return u
        for k in range(self.log - 1, -1, -1):
            pu = up[k][u]
            pv = up[k][v]
            if pu != pv:
                u = pu
                v = pv
        return up[0][u]


class EulerRMQLCA:
    """O(N log N) Euler Tour + Sparse Table RMQ, O(1) per query."""
    name = "Euler-Tour RMQ"

    def __init__(self, parent: List[int], children: List[List[int]]):
        if not parent:
            raise ValueError("Tree must be non-empty")
        n = len(parent)
        euler: List[int] = []
        depth_arr: List[int] = []
        first = [-1] * n
        stack = [(0, 0, 0)]
        while stack:
            u, d, idx = stack[-1]
            if first[u] == -1:
                first[u] = len(euler)
                euler.append(u)
                depth_arr.append(d)
            if idx < len(children[u]):
                v = children[u][idx]
                stack[-1] = (u, d, idx + 1)
                stack.append((v, d + 1, 0))
            else:
                stack.pop()
                if stack:
                    pu, pd, _ = stack[-1]
                    euler.append(pu)
                    depth_arr.append(pd)
        self.first = first
        self.euler = euler
        self.depth_arr = depth_arr
        m = len(euler)
        lg = [0] * (m + 1)
        for i in range(2, m + 1):
            lg[i] = lg[i >> 1] + 1
        self.lg = lg
        K = lg[m] + 1
        st = [list(range(m))]
        for k in range(1, K):
            prev = st[k - 1]
            half = 1 << (k - 1)
            limit = m - (1 << k) + 1
            cur = [0] * limit
            for i in range(limit):
                a = prev[i]
                b = prev[i + half]
                cur[i] = a if depth_arr[a] <= depth_arr[b] else b
            st.append(cur)
        self.st = st

    def lca(self, u: int, v: int) -> int:
        l = self.first[u]
        r = self.first[v]
        if l > r:
            l, r = r, l
        k = self.lg[r - l + 1]
        a = self.st[k][l]
        b = self.st[k][r - (1 << k) + 1]
        idx = a if self.depth_arr[a] <= self.depth_arr[b] else b
        return self.euler[idx]


class HLDLCA:
    """O(N) Heavy-Light Decomposition preprocessing, O(log N) per query."""
    name = "Heavy-Light Decomp"

    def __init__(self, parent: List[int], children: List[List[int]]):
        if not parent:
            raise ValueError("Tree must be non-empty")
        n = len(parent)
        self.parent = parent
        self.depth = [0] * n
        size = [1] * n
        heavy = [-1] * n
        order: List[int] = []
        stack = [0]
        while stack:
            u = stack.pop()
            order.append(u)
            du = self.depth[u] + 1
            for v in children[u]:
                self.depth[v] = du
                stack.append(v)
        for u in reversed(order):
            max_sz = 0
            best = -1
            for v in children[u]:
                sz = size[v]
                size[u] += sz
                if sz > max_sz:
                    max_sz = sz
                    best = v
            heavy[u] = best
        head = [0] * n
        stack_h = [(0, 0)]
        while stack_h:
            u, h = stack_h.pop()
            head[u] = h
            hv = heavy[u]
            for v in children[u]:
                if v != hv:
                    stack_h.append((v, v))
            if hv != -1:
                stack_h.append((hv, h))
        self.head = head

    def lca(self, u: int, v: int) -> int:
        head = self.head
        depth = self.depth
        parent = self.parent
        while head[u] != head[v]:
            if depth[head[u]] < depth[head[v]]:
                u, v = v, u
            u = parent[head[u]]
        return u if depth[u] < depth[v] else v


ALL_ENGINES = [NaiveLCA, BinaryLiftingLCA, EulerRMQLCA, HLDLCA]
