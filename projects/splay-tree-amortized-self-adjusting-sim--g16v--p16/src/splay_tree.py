"""Sleator-Tarjan (1985) Splay Tree Self-Adjusting BST with Rotation & Working-Set Telemetry."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SplayNode:
    key: int
    left: Optional["SplayNode"] = None
    right: Optional["SplayNode"] = None
    parent: Optional["SplayNode"] = None


class SplayTree:
    def __init__(self):
        self.root: Optional[SplayNode] = None
        self.rotations = 0
        self.size = 0

    def _rot_left(self, x: SplayNode):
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

    def _rot_right(self, x: SplayNode):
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
                # Zig
                if x is p.left:
                    self._rot_right(p)
                else:
                    self._rot_left(p)
            elif x is p.left and p is g.left:
                # Zig-Zig
                self._rot_right(g)
                self._rot_right(p)
            elif x is p.right and p is g.right:
                # Zig-Zig
                self._rot_left(g)
                self._rot_left(p)
            elif x is p.right and p is g.left:
                # Zig-Zag
                self._rot_left(p)
                self._rot_right(g)
            else:
                # Zig-Zag
                self._rot_right(p)
                self._rot_left(g)

    def insert(self, key: int) -> bool:
        if self.root is None:
            self.root = SplayNode(key)
            self.size = 1
            return True
        cur = self.root
        while True:
            if key == cur.key:
                self._splay(cur)
                return False
            if key < cur.key:
                if cur.left is None:
                    node = SplayNode(key, parent=cur)
                    cur.left = node
                    self.size += 1
                    self._splay(node)
                    return True
                cur = cur.left
            else:
                if cur.right is None:
                    node = SplayNode(key, parent=cur)
                    cur.right = node
                    self.size += 1
                    self._splay(node)
                    return True
                cur = cur.right

    def find(self, key: int) -> Tuple[bool, int]:
        cur = self.root
        last = None
        steps = 0
        while cur is not None:
            steps += 1
            last = cur
            if key == cur.key:
                self._splay(cur)
                return True, steps
            cur = cur.left if key < cur.key else cur.right
        if last is not None:
            self._splay(last)
        return False, steps

    def delete(self, key: int) -> bool:
        found, _ = self.find(key)
        if not found or self.root is None:
            return False
        left, right = self.root.left, self.root.right
        if left is not None:
            left.parent = None
        if right is not None:
            right.parent = None
        self.size -= 1
        if left is None:
            self.root = right
        else:
            self.root = left
            mx = left
            while mx.right is not None:
                mx = mx.right
            self._splay(mx)
            self.root.right = right
            if right is not None:
                right.parent = self.root
        return True

    def inorder(self) -> List[int]:
        out: List[int] = []
        stack: List[SplayNode] = []
        cur = self.root
        while cur is not None or stack:
            while cur is not None:
                stack.append(cur)
                cur = cur.left
            cur = stack.pop()
            out.append(cur.key)
            cur = cur.right
        return out
