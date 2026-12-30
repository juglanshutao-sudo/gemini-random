"""Self-Adjusting Splay Tree (Sleator-Tarjan) with Granular Rotation & Working-Set Telemetry (V2)."""
from __future__ import annotations
from typing import Dict, List, Optional, Tuple


class SplayNode:
    __slots__ = ("key", "left", "right", "parent")
    def __init__(self, key: int):
        self.key = key
        self.left: Optional[SplayNode] = None
        self.right: Optional[SplayNode] = None
        self.parent: Optional[SplayNode] = None


class SplayTree:
    def __init__(self):
        self.root: Optional[SplayNode] = None
        self.rotations: int = 0
        self.zig_count: int = 0
        self.zig_zig_count: int = 0
        self.zig_zag_count: int = 0

    def reset_stats(self) -> None:
        self.rotations = 0
        self.zig_count = 0
        self.zig_zig_count = 0
        self.zig_zag_count = 0

    def stats(self) -> Dict[str, int]:
        return {
            "rotations": self.rotations,
            "zig": self.zig_count,
            "zig_zig": self.zig_zig_count,
            "zig_zag": self.zig_zag_count,
        }

    def _rotate_left(self, x: SplayNode):
        y = x.right
        if y is None:
            return
        x.right = y.left
        if y.left is not None:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y
        self.rotations += 1

    def _rotate_right(self, x: SplayNode):
        y = x.left
        if y is None:
            return
        x.left = y.right
        if y.right is not None:
            y.right.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.right:
            x.parent.right = y
        else:
            x.parent.left = y
        y.right = x
        x.parent = y
        self.rotations += 1

    def _splay(self, x: SplayNode):
        while x.parent is not None:
            p = x.parent
            g = p.parent
            if g is None:
                self.zig_count += 1
                if x is p.left:
                    self._rotate_right(p)
                else:
                    self._rotate_left(p)
            elif x is p.left and p is g.left:
                self.zig_zig_count += 1
                self._rotate_right(g)
                self._rotate_right(p)
            elif x is p.right and p is g.right:
                self.zig_zig_count += 1
                self._rotate_left(g)
                self._rotate_left(p)
            elif x is p.right and p is g.left:
                self.zig_zag_count += 1
                self._rotate_left(p)
                self._rotate_right(g)
            else:
                self.zig_zag_count += 1
                self._rotate_right(p)
                self._rotate_left(g)

    def insert(self, key: int) -> None:
        if self.root is None:
            self.root = SplayNode(key)
            return
        cur = self.root
        while True:
            if key < cur.key:
                if cur.left is None:
                    cur.left = SplayNode(key)
                    cur.left.parent = cur
                    self._splay(cur.left)
                    return
                cur = cur.left
            elif key > cur.key:
                if cur.right is None:
                    cur.right = SplayNode(key)
                    cur.right.parent = cur
                    self._splay(cur.right)
                    return
                cur = cur.right
            else:
                self._splay(cur)
                return

    def find(self, key: int) -> Tuple[bool, int]:
        cur = self.root
        last = None
        depth = 0
        while cur is not None:
            last = cur
            depth += 1
            if key == cur.key:
                self._splay(cur)
                return True, depth
            cur = cur.left if key < cur.key else cur.right
        if last is not None:
            self._splay(last)
        return False, depth

    def delete(self, key: int) -> bool:
        found, _ = self.find(key)
        if not found or self.root is None:
            return False
        left, right = self.root.left, self.root.right
        if left is not None:
            left.parent = None
        if right is not None:
            right.parent = None
        if left is None:
            self.root = right
        else:
            self.root = left
            m = left
            while m.right is not None:
                m = m.right
            self._splay(m)
            m.right = right
            if right is not None:
                right.parent = m
        return True

    def inorder(self) -> List[int]:
        res: List[int] = []
        stack: List[SplayNode] = []
        cur = self.root
        while cur is not None or stack:
            while cur is not None:
                stack.append(cur)
                cur = cur.left
            cur = stack.pop()
            res.append(cur.key)
            cur = cur.right
        return res
