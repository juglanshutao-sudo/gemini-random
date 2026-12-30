"""Dynamic graph/forest connectivity structures (V2): Quick-Find, DSU, Link-Cut Tree, and Dynamic BFS."""
from collections import deque


def _check_vertex(n, x):
    if not isinstance(x, int) or x < 0 or x >= n:
        raise IndexError(f"Vertex {x} out of bounds [0, {n})")


class QuickFind:
    """Eager component-id array: O(1) connected, O(N) union."""
    def __init__(self, n):
        if n <= 0:
            raise ValueError("n must be positive")
        self.n = n
        self.comp = list(range(n))
        self.ops = 0

    def connected(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        self.ops += 1
        return self.comp[u] == self.comp[v]

    def union(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        cu, cv = self.comp[u], self.comp[v]
        if cu == cv:
            self.ops += 1
            return False
        for i in range(self.n):
            self.ops += 1
            if self.comp[i] == cu:
                self.comp[i] = cv
        return True


class DSU:
    """Disjoint Set Union with path halving and union by rank: O(alpha(N)) amortized."""
    def __init__(self, n):
        if n <= 0:
            raise ValueError("n must be positive")
        self.n = n
        self.parent = list(range(n))
        self.rank = [0] * n
        self.ops = 0

    def find(self, x):
        _check_vertex(self.n, x)
        while self.parent[x] != x:
            self.ops += 1
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        self.ops += 1
        return x

    def connected(self, u, v):
        return self.find(u) == self.find(v)

    def union(self, u, v):
        ru, rv = self.find(u), self.find(v)
        if ru == rv:
            return False
        if self.rank[ru] < self.rank[rv]:
            ru, rv = rv, ru
        self.parent[rv] = ru
        if self.rank[ru] == self.rank[rv]:
            self.rank[ru] += 1
        return True


class DynamicBFS:
    """Adjacency-set graph supporting dynamic edge insert/delete with O(V+E) BFS queries."""
    def __init__(self, n):
        if n <= 0:
            raise ValueError("n must be positive")
        self.n = n
        self.adj = [set() for _ in range(n)]
        self.ops = 0

    def link(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            return False
        if v not in self.adj[u]:
            self.adj[u].add(v)
            self.adj[v].add(u)
            self.ops += 1
            return True
        return False

    def cut(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            return False
        if v in self.adj[u]:
            self.adj[u].remove(v)
            self.adj[v].remove(u)
            self.ops += 1
            return True
        return False

    def connected(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            self.ops += 1
            return True
        visited = {u}
        q = deque([u])
        while q:
            cur = q.popleft()
            self.ops += 1
            for nxt in self.adj[cur]:
                self.ops += 1
                if nxt == v:
                    return True
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        return False


class LinkCutTree:
    """Sleator-Tarjan Link-Cut Tree supporting O(log N) amortized link, cut, and connected on forests."""
    def __init__(self, n):
        if n <= 0:
            raise ValueError("n must be positive")
        self.n = n
        self.left = [-1] * n
        self.right = [-1] * n
        self.parent = [-1] * n
        self.rev = [False] * n
        self.ops = 0

    def _is_root(self, x):
        p = self.parent[x]
        return p == -1 or (self.left[p] != x and self.right[p] != x)

    def _push(self, x):
        if self.rev[x]:
            self.ops += 1
            self.left[x], self.right[x] = self.right[x], self.left[x]
            if self.left[x] != -1:
                self.rev[self.left[x]] = not self.rev[self.left[x]]
            if self.right[x] != -1:
                self.rev[self.right[x]] = not self.rev[self.right[x]]
            self.rev[x] = False

    def _rotate(self, x):
        p = self.parent[x]
        g = self.parent[p]
        self.ops += 1
        if not self._is_root(p):
            if self.left[g] == p:
                self.left[g] = x
            else:
                self.right[g] = x
        self.parent[x] = g
        if self.left[p] == x:
            b = self.right[x]
            self.left[p] = b
            if b != -1:
                self.parent[b] = p
            self.right[x] = p
        else:
            b = self.left[x]
            self.right[p] = b
            if b != -1:
                self.parent[b] = p
            self.left[x] = p
        self.parent[p] = x

    def _splay(self, x):
        stack = [x]
        cur = x
        while not self._is_root(cur):
            cur = self.parent[cur]
            stack.append(cur)
            self.ops += 1
        for node in reversed(stack):
            self._push(node)
        while not self._is_root(x):
            p = self.parent[x]
            g = self.parent[p]
            if not self._is_root(p):
                if (self.left[p] == x) == (self.left[g] == p):
                    self._rotate(p)
                else:
                    self._rotate(x)
            self._rotate(x)

    def _access(self, x):
        last = -1
        cur = x
        while cur != -1:
            self._splay(cur)
            self.right[cur] = last
            last = cur
            cur = self.parent[cur]
            self.ops += 1
        self._splay(x)
        return last

    def make_root(self, x):
        _check_vertex(self.n, x)
        self._access(x)
        self.rev[x] = not self.rev[x]
        self._push(x)

    def find_root(self, x):
        _check_vertex(self.n, x)
        self._access(x)
        while True:
            self._push(x)
            if self.left[x] == -1:
                break
            x = self.left[x]
            self.ops += 1
        self._splay(x)
        return x

    def connected(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            self.ops += 1
            return True
        return self.find_root(u) == self.find_root(v)

    def link(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            return False
        self.make_root(u)
        if self.find_root(v) == u:
            return False
        self.parent[u] = v
        self.ops += 1
        return True

    def cut(self, u, v):
        _check_vertex(self.n, u)
        _check_vertex(self.n, v)
        if u == v:
            return False
        self.make_root(u)
        self._access(v)
        if self.left[v] == u and self.right[u] == -1:
            self.left[v] = -1
            self.parent[u] = -1
            self.ops += 1
            return True
        return False
