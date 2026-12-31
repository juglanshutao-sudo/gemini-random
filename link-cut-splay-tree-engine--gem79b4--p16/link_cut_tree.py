#!/usr/bin/env python3
"""
P16: Link-Cut Tree (Sleator & Tarjan 1983) Dynamic Forest Engine
Batch: 20270101-gem-79b4 (gem79b4)
Supports O(log n) amortized link, cut, connected, path_sum, and point update.
"""
import random
import time
from collections import deque


class LCTNode:
    __slots__ = ("idx", "val", "agg", "rev", "ch", "parent")

    def __init__(self, idx: int, val: int = 0):
        self.idx = idx
        self.val = val
        self.agg = val
        self.rev = False
        self.ch = [None, None]
        self.parent = None


class LinkCutTree:
    def __init__(self, values):
        self.nodes = [LCTNode(i, v) for i, v in enumerate(values)]

    @staticmethod
    def _is_root(x: LCTNode) -> bool:
        p = x.parent
        return p is None or (p.ch[0] is not x and p.ch[1] is not x)

    @staticmethod
    def _pull(x: LCTNode):
        s = x.val
        if x.ch[0] is not None:
            s += x.ch[0].agg
        if x.ch[1] is not None:
            s += x.ch[1].agg
        x.agg = s

    @staticmethod
    def _push(x: LCTNode):
        if x.rev:
            x.ch[0], x.ch[1] = x.ch[1], x.ch[0]
            if x.ch[0] is not None:
                x.ch[0].rev = not x.ch[0].rev
            if x.ch[1] is not None:
                x.ch[1].rev = not x.ch[1].rev
            x.rev = False

    def _rotate(self, x: LCTNode):
        p = x.parent
        g = p.parent
        is_r = (p.ch[1] is x)
        if not self._is_root(p):
            g.ch[1 if g.ch[1] is p else 0] = x
        x.parent = g
        b = x.ch[0 if is_r else 1]
        p.ch[1 if is_r else 0] = b
        if b is not None:
            b.parent = p
        x.ch[0 if is_r else 1] = p
        p.parent = x
        self._pull(p)
        self._pull(x)

    def _splay(self, x: LCTNode):
        stk = [x]
        cur = x
        while not self._is_root(cur):
            cur = cur.parent
            stk.append(cur)
        while stk:
            self._push(stk.pop())
        while not self._is_root(x):
            p = x.parent
            g = p.parent
            if not self._is_root(p):
                if (g.ch[1] is p) == (p.ch[1] is x):
                    self._rotate(p)
                else:
                    self._rotate(x)
            self._rotate(x)

    def access(self, x: LCTNode):
        last = None
        cur = x
        while cur is not None:
            self._splay(cur)
            cur.ch[1] = last
            self._pull(cur)
            last = cur
            cur = cur.parent
        self._splay(x)

    def make_root(self, x: LCTNode):
        self.access(x)
        x.rev = not x.rev
        self._push(x)

    def find_root(self, x: LCTNode) -> LCTNode:
        self.access(x)
        while True:
            self._push(x)
            if x.ch[0] is None:
                break
            x = x.ch[0]
        self._splay(x)
        return x

    def connected(self, u: int, v: int) -> bool:
        if u == v:
            return True
        nu, nv = self.nodes[u], self.nodes[v]
        self.make_root(nu)
        return self.find_root(nv) is nu

    def link(self, u: int, v: int) -> bool:
        if self.connected(u, v):
            return False
        nu, nv = self.nodes[u], self.nodes[v]
        self.make_root(nu)
        nu.parent = nv
        return True

    def cut(self, u: int, v: int) -> bool:
        nu, nv = self.nodes[u], self.nodes[v]
        self.make_root(nu)
        self.access(nv)
        if nv.ch[0] is nu and nu.ch[1] is None:
            nv.ch[0] = None
            nu.parent = None
            self._pull(nv)
            return True
        return False

    def update(self, u: int, val: int):
        nu = self.nodes[u]
        self.access(nu)
        nu.val = val
        self._pull(nu)

    def path_sum(self, u: int, v: int):
        if not self.connected(u, v):
            return None
        nu, nv = self.nodes[u], self.nodes[v]
        self.make_root(nu)
        self.access(nv)
        return nv.agg


def self_test():
    rng = random.Random(7916)
    n = 40
    vals = [rng.randint(-50, 50) for _ in range(n)]
    lct = LinkCutTree(vals)
    adj = [set() for _ in range(n)]

    def ref_path_sum(u, v):
        q = deque([(u, vals[u])])
        vis = {u}
        while q:
            cur, s = q.popleft()
            if cur == v:
                return s
            for nxt in adj[cur]:
                if nxt not in vis:
                    vis.add(nxt)
                    q.append((nxt, s + vals[nxt]))
        return None

    for _ in range(2000):
        op = rng.randrange(4)
        u, v = rng.randrange(n), rng.randrange(n)
        if op == 0:  # link
            ref_ok = (u != v and ref_path_sum(u, v) is None)
            got = lct.link(u, v)
            assert got == ref_ok, f"link mismatch {u},{v}: {got} vs {ref_ok}"
            if ref_ok:
                adj[u].add(v); adj[v].add(u)
        elif op == 1:  # cut
            ref_ok = (v in adj[u])
            got = lct.cut(u, v)
            assert got == ref_ok, f"cut mismatch {u},{v}: {got} vs {ref_ok}"
            if ref_ok:
                adj[u].remove(v); adj[v].remove(u)
        elif op == 2:  # update
            nv = rng.randint(-100, 100)
            vals[u] = nv
            lct.update(u, nv)
        else:  # path_sum
            assert lct.path_sum(u, v) == ref_path_sum(u, v)

    # Benchmark 5000 ops on n=1000
    b_lct = LinkCutTree([1] * 1000)
    t0 = time.perf_counter()
    for i in range(999):
        b_lct.link(i, i + 1)
    for i in range(2000):
        assert b_lct.path_sum(0, 999) == 1000
    for i in range(0, 999, 2):
        b_lct.cut(i, i + 1)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(f"LINK-CUT TREE SELF-TEST PASS: fuzz=2000 steps (0 mismatches), bench_3500ops_ms={elapsed_ms:.2f}")


if __name__ == "__main__":
    self_test()
