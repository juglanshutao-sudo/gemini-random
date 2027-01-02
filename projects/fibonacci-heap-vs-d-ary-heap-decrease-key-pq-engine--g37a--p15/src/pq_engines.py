import math
from typing import Any, Dict, List, Optional, Tuple


class _FibNode:
    __slots__ = ("key", "val", "degree", "mark", "parent", "child", "left", "right", "owner", "active")

    def __init__(self, key: float, val: Any, owner: "FibonacciHeap"):
        self.key = key
        self.val = val
        self.degree = 0
        self.mark = False
        self.parent: Optional["_FibNode"] = None
        self.child: Optional["_FibNode"] = None
        self.left = self
        self.right = self
        self.owner = owner
        self.active = True


class FibonacciHeap:
    def __init__(self):
        self.min_node: Optional[_FibNode] = None
        self.n = 0

    def __len__(self) -> int:
        return self.n

    def _add_root(self, node: _FibNode):
        node.parent = None
        if self.min_node is None:
            node.left = node.right = node
            self.min_node = node
        else:
            node.right = self.min_node.right
            node.left = self.min_node
            self.min_node.right.left = node
            self.min_node.right = node
            if node.key < self.min_node.key:
                self.min_node = node

    def _remove_from_list(self, node: _FibNode):
        node.left.right = node.right
        node.right.left = node.left

    def push(self, key: float, val: Any = None) -> _FibNode:
        if math.isnan(key):
            raise ValueError("key must not be NaN")
        node = _FibNode(key, val, self)
        self._add_root(node)
        self.n += 1
        return node

    def pop(self) -> Tuple[float, Any]:
        z = self.min_node
        if z is None:
            raise IndexError("pop from empty FibonacciHeap")
        if z.child is not None:
            children = []
            c = z.child
            while True:
                children.append(c)
                c = c.right
                if c is z.child:
                    break
            for c in children:
                c.parent = None
                self._add_root(c)
        self._remove_from_list(z)
        z.active = False
        z.parent = z.child = None
        if z is z.right:
            self.min_node = None
        else:
            self.min_node = z.right
            self._consolidate()
        self.n -= 1
        return z.key, z.val

    def _link(self, y: _FibNode, x: _FibNode):
        self._remove_from_list(y)
        y.parent = x
        y.mark = False
        if x.child is None:
            x.child = y
            y.left = y.right = y
        else:
            y.right = x.child.right
            y.left = x.child
            x.child.right.left = y
            x.child.right = y
        x.degree += 1

    def _consolidate(self):
        max_deg = int(math.log2(max(2, self.n))) + 4
        A: List[Optional[_FibNode]] = [None] * max_deg
        roots = []
        w = self.min_node
        while True:
            roots.append(w)
            w = w.right
            if w is self.min_node:
                break
        for w in roots:
            x = w
            d = x.degree
            while d >= len(A):
                A.append(None)
            while A[d] is not None:
                y = A[d]
                if x.key > y.key:
                    x, y = y, x
                self._link(y, x)
                A[d] = None
                d += 1
                if d >= len(A):
                    A.append(None)
            A[d] = x
        self.min_node = None
        for node in A:
            if node is not None:
                self._add_root(node)

    def decrease_key(self, x: _FibNode, new_key: float):
        if not x.active or x.owner is not self:
            raise ValueError("Node is not active in this FibonacciHeap")
        if math.isnan(new_key):
            raise ValueError("new_key must not be NaN")
        if new_key > x.key:
            raise ValueError("new_key must be <= current key")
        x.key = new_key
        y = x.parent
        if y is not None and x.key < y.key:
            self._cut(x, y)
            self._cascading_cut(y)
        if self.min_node is None or x.key < self.min_node.key:
            self.min_node = x

    def _cut(self, x: _FibNode, y: _FibNode):
        if x.right is x:
            y.child = None
        else:
            if y.child is x:
                y.child = x.right
            self._remove_from_list(x)
        y.degree -= 1
        x.mark = False
        self._add_root(x)

    def _cascading_cut(self, y: _FibNode):
        z = y.parent
        if z is not None:
            if not y.mark:
                y.mark = True
            else:
                self._cut(y, z)
                self._cascading_cut(z)


class DaryHeap:
    def __init__(self, d: int = 4):
        if isinstance(d, bool) or not isinstance(d, int) or d < 2:
            raise ValueError("d must be an integer >= 2")
        self.d = d
        self._heap: List[List[Any]] = []
        self._pos: Dict[Any, int] = {}

    def __len__(self) -> int:
        return len(self._heap)

    def _swap(self, i: int, j: int):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]
        self._pos[self._heap[i][1]] = i
        self._pos[self._heap[j][1]] = j

    def _sift_up(self, i: int):
        while i > 0:
            p = (i - 1) // self.d
            if self._heap[i][0] < self._heap[p][0]:
                self._swap(i, p)
                i = p
            else:
                break

    def _sift_down(self, i: int):
        n = len(self._heap)
        while True:
            best = i
            first = self.d * i + 1
            for c in range(first, min(n, first + self.d)):
                if self._heap[c][0] < self._heap[best][0]:
                    best = c
            if best == i:
                break
            self._swap(i, best)
            i = best

    def push(self, key: float, val: Any):
        if math.isnan(key):
            raise ValueError("key must not be NaN")
        if val in self._pos:
            raise ValueError(f"Duplicate item {val}")
        idx = len(self._heap)
        self._heap.append([key, val])
        self._pos[val] = idx
        self._sift_up(idx)

    def decrease_key(self, val: Any, new_key: float):
        if math.isnan(new_key):
            raise ValueError("new_key must not be NaN")
        idx = self._pos[val]
        if new_key > self._heap[idx][0]:
            raise ValueError("new_key must be <= current key")
        self._heap[idx][0] = new_key
        self._sift_up(idx)

    def pop(self) -> Tuple[float, Any]:
        if not self._heap:
            raise IndexError("pop from empty DaryHeap")
        key, val = self._heap[0]
        last = self._heap.pop()
        del self._pos[val]
        if self._heap:
            self._heap[0] = last
            self._pos[last[1]] = 0
            self._sift_down(0)
        return key, val
