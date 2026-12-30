"""Skip List vs Randomized Treap vs Strict AVL Tree Ordered Set Implementations."""
import random
from typing import List, Optional


class SkipNode:
    __slots__ = ("key", "forward")
    def __init__(self, key: Optional[int], level: int):
        self.key = key
        self.forward: List[Optional["SkipNode"]] = [None] * (level + 1)


class SkipListSet:
    def __init__(self, max_level: int = 16, p: float = 0.5, seed: int = 42):
        self.max_level = max_level
        self.p = p
        self.rng = random.Random(seed)
        self.level = 0
        self.header = SkipNode(None, max_level)
        self.size = 0

    def _random_level(self) -> int:
        lvl = 0
        while self.rng.random() < self.p and lvl < self.max_level:
            lvl += 1
        return lvl

    def contains(self, key: int) -> bool:
        curr = self.header
        for i in range(self.level, -1, -1):
            while curr.forward[i] and curr.forward[i].key < key:
                curr = curr.forward[i]
        curr = curr.forward[0]
        return curr is not None and curr.key == key

    def insert(self, key: int) -> bool:
        update = [None] * (self.max_level + 1)
        curr = self.header
        for i in range(self.level, -1, -1):
            while curr.forward[i] and curr.forward[i].key < key:
                curr = curr.forward[i]
            update[i] = curr
        nxt = curr.forward[0]
        if nxt and nxt.key == key:
            return False
        lvl = self._random_level()
        if lvl > self.level:
            for i in range(self.level + 1, lvl + 1):
                update[i] = self.header
            self.level = lvl
        node = SkipNode(key, lvl)
        for i in range(lvl + 1):
            node.forward[i] = update[i].forward[i]
            update[i].forward[i] = node
        self.size += 1
        return True

    def delete(self, key: int) -> bool:
        update = [None] * (self.max_level + 1)
        curr = self.header
        for i in range(self.level, -1, -1):
            while curr.forward[i] and curr.forward[i].key < key:
                curr = curr.forward[i]
            update[i] = curr
        target = curr.forward[0]
        if not target or target.key != key:
            return False
        for i in range(self.level + 1):
            if update[i].forward[i] != target:
                break
            update[i].forward[i] = target.forward[i]
        while self.level > 0 and self.header.forward[self.level] is None:
            self.level -= 1
        self.size -= 1
        return True

    def range_query(self, lo: int, hi: int) -> List[int]:
        curr = self.header
        for i in range(self.level, -1, -1):
            while curr.forward[i] and curr.forward[i].key < lo:
                curr = curr.forward[i]
        curr = curr.forward[0]
        out = []
        while curr and curr.key <= hi:
            out.append(curr.key)
            curr = curr.forward[0]
        return out


class TreapNode:
    __slots__ = ("key", "prio", "left", "right")
    def __init__(self, key: int, prio: float):
        self.key = key
        self.prio = prio
        self.left: Optional["TreapNode"] = None
        self.right: Optional["TreapNode"] = None


class TreapSet:
    def __init__(self, seed: int = 42):
        self.root: Optional[TreapNode] = None
        self.rng = random.Random(seed)
        self.size = 0

    def _split(self, node: Optional[TreapNode], key: int):
        if not node:
            return None, None
        if node.key < key:
            l, r = self._split(node.right, key)
            node.right = l
            return node, r
        else:
            l, r = self._split(node.left, key)
            node.left = r
            return l, node

    def _merge(self, a: Optional[TreapNode], b: Optional[TreapNode]) -> Optional[TreapNode]:
        if not a or not b:
            return a or b
        if a.prio > b.prio:
            a.right = self._merge(a.right, b)
            return a
        b.left = self._merge(a, b.left)
        return b

    def contains(self, key: int) -> bool:
        curr = self.root
        while curr:
            if key == curr.key:
                return True
            curr = curr.left if key < curr.key else curr.right
        return False

    def insert(self, key: int) -> bool:
        if self.contains(key):
            return False
        l, r = self._split(self.root, key)
        self.root = self._merge(self._merge(l, TreapNode(key, self.rng.random())), r)
        self.size += 1
        return True

    def delete(self, key: int) -> bool:
        if not self.contains(key):
            return False
        l, r = self._split(self.root, key)
        _, r2 = self._split(r, key + 1)
        self.root = self._merge(l, r2)
        self.size -= 1
        return True

    def range_query(self, lo: int, hi: int) -> List[int]:
        out: List[int] = []
        def dfs(n):
            if not n:
                return
            if n.key > lo:
                dfs(n.left)
            if lo <= n.key <= hi:
                out.append(n.key)
            if n.key < hi:
                dfs(n.right)
        dfs(self.root)
        return out


class AVLNode:
    __slots__ = ("key", "height", "left", "right")
    def __init__(self, key: int):
        self.key = key
        self.height = 1
        self.left: Optional["AVLNode"] = None
        self.right: Optional["AVLNode"] = None


class AVLSet:
    def __init__(self):
        self.root: Optional[AVLNode] = None
        self.size = 0
        self.rotations = 0

    @staticmethod
    def _h(n: Optional[AVLNode]) -> int:
        return n.height if n else 0

    def _upd(self, n: AVLNode):
        n.height = 1 + max(self._h(n.left), self._h(n.right))

    def _bf(self, n: AVLNode) -> int:
        return self._h(n.left) - self._h(n.right)

    def _rot_right(self, y: AVLNode) -> AVLNode:
        self.rotations += 1
        x = y.left
        y.left = x.right
        x.right = y
        self._upd(y)
        self._upd(x)
        return x

    def _rot_left(self, x: AVLNode) -> AVLNode:
        self.rotations += 1
        y = x.right
        x.right = y.left
        y.left = x
        self._upd(x)
        self._upd(y)
        return y

    def _rebalance(self, n: AVLNode) -> AVLNode:
        self._upd(n)
        bf = self._bf(n)
        if bf > 1:
            if self._bf(n.left) < 0:
                n.left = self._rot_left(n.left)
            return self._rot_right(n)
        if bf < -1:
            if self._bf(n.right) > 0:
                n.right = self._rot_right(n.right)
            return self._rot_left(n)
        return n

    def contains(self, key: int) -> bool:
        curr = self.root
        while curr:
            if key == curr.key:
                return True
            curr = curr.left if key < curr.key else curr.right
        return False

    def insert(self, key: int) -> bool:
        inserted = [False]
        def _ins(n: Optional[AVLNode]) -> AVLNode:
            if not n:
                inserted[0] = True
                return AVLNode(key)
            if key < n.key:
                n.left = _ins(n.left)
            elif key > n.key:
                n.right = _ins(n.right)
            else:
                return n
            return self._rebalance(n)
        self.root = _ins(self.root)
        if inserted[0]:
            self.size += 1
        return inserted[0]

    def delete(self, key: int) -> bool:
        deleted = [False]
        def _min(n: AVLNode) -> AVLNode:
            while n.left:
                n = n.left
            return n
        def _del(n: Optional[AVLNode], k: int) -> Optional[AVLNode]:
            if not n:
                return None
            if k < n.key:
                n.left = _del(n.left, k)
            elif k > n.key:
                n.right = _del(n.right, k)
            else:
                deleted[0] = True
                if not n.left or not n.right:
                    return n.left or n.right
                succ = _min(n.right)
                n.key = succ.key
                n.right = _del(n.right, succ.key)
            return self._rebalance(n)
        self.root = _del(self.root, key)
        if deleted[0]:
            self.size -= 1
        return deleted[0]

    def range_query(self, lo: int, hi: int) -> List[int]:
        out: List[int] = []
        def dfs(n):
            if not n:
                return
            if n.key > lo:
                dfs(n.left)
            if lo <= n.key <= hi:
                out.append(n.key)
            if n.key < hi:
                dfs(n.right)
        dfs(self.root)
        return out

    def verify_balance(self) -> bool:
        def check(n):
            if not n:
                return True, 0
            okl, hl = check(n.left)
            okr, hr = check(n.right)
            return (okl and okr and abs(hl - hr) <= 1 and n.height == 1 + max(hl, hr)), n.height
        return check(self.root)[0]
