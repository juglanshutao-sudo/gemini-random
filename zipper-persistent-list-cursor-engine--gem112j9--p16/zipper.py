#!/usr/bin/env python3
"""
P16: Huet (1997) Functional Persistent List Zipper Engine
Batch: 20270102-gem-112j9 (gem112j9)
"""
from __future__ import annotations
import random
import time
from dataclasses import dataclass
from typing import Generic, Optional, Sequence, Tuple, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class Cons(Generic[T]):
    head: T
    tail: Optional["Cons[T]"] = None


def _to_py_list(node: Optional[Cons[T]]) -> list[T]:
    out: list[T] = []
    cur = node
    while cur is not None:
        out.append(cur.head)
        cur = cur.tail
    return out


@dataclass(frozen=True)
class ListZipper(Generic[T]):
    """Immutable persistent list zipper with O(1) cursor move/insert/delete/replace."""
    left: Optional[Cons[T]]   # reversed prefix before cursor
    right: Optional[Cons[T]]  # suffix starting at cursor
    index: int = 0
    length: int = 0

    @classmethod
    def from_sequence(cls, seq: Sequence[T]) -> "ListZipper[T]":
        node: Optional[Cons[T]] = None
        for item in reversed(seq):
            node = Cons(item, node)
        return cls(left=None, right=node, index=0, length=len(seq))

    def focus(self) -> Optional[T]:
        return self.right.head if self.right is not None else None

    def move_right(self) -> "ListZipper[T]":
        if self.right is None:
            return self
        return ListZipper(Cons(self.right.head, self.left), self.right.tail, self.index + 1, self.length)

    def move_left(self) -> "ListZipper[T]":
        if self.left is None:
            return self
        return ListZipper(self.left.tail, Cons(self.left.head, self.right), self.index - 1, self.length)

    def insert_at_cursor(self, val: T) -> "ListZipper[T]":
        """Insert val immediately before current right-head; cursor points at new val."""
        return ListZipper(self.left, Cons(val, self.right), self.index, self.length + 1)

    def delete_at_cursor(self) -> "ListZipper[T]":
        """Delete current focus (right-head) if present."""
        if self.right is None:
            return self
        return ListZipper(self.left, self.right.tail, self.index, self.length - 1)

    def replace_focus(self, val: T) -> "ListZipper[T]":
        if self.right is None:
            raise IndexError("Cannot replace focus at end-of-list")
        return ListZipper(self.left, Cons(val, self.right.tail), self.index, self.length)

    def to_list(self) -> list[T]:
        left_rev = _to_py_list(self.left)
        left_rev.reverse()
        return left_rev + _to_py_list(self.right)


def self_test() -> int:
    rng = random.Random(112016)
    z = ListZipper.from_sequence([10, 20, 30])
    ref = [10, 20, 30]
    pos = 0
    snapshots: list[Tuple[ListZipper[int], list[int], int]] = [(z, list(ref), pos)]

    for step in range(3000):
        op = rng.choice(["L", "R", "I", "D", "U"])
        if op == "L":
            z = z.move_left()
            if pos > 0:
                pos -= 1
        elif op == "R":
            z = z.move_right()
            if pos < len(ref):
                pos += 1
        elif op == "I":
            v = rng.randint(0, 9999)
            z = z.insert_at_cursor(v)
            ref.insert(pos, v)
        elif op == "D":
            z = z.delete_at_cursor()
            if pos < len(ref):
                ref.pop(pos)
        elif op == "U" and pos < len(ref):
            v = rng.randint(0, 9999)
            z = z.replace_focus(v)
            ref[pos] = v

        assert z.index == pos and z.length == len(ref)
        assert z.focus() == (ref[pos] if pos < len(ref) else None)
        if step % 150 == 0:
            assert z.to_list() == ref
            snapshots.append((z, list(ref), pos))

    # Verify full persistence: all historical snapshots remain intact!
    for snap_z, snap_ref, snap_pos in snapshots:
        assert snap_z.to_list() == snap_ref and snap_z.index == snap_pos

    # Micro-benchmark: 10,000 persistent local edits
    t0 = time.perf_counter()
    zb = ListZipper.from_sequence(range(200))
    for i in range(10000):
        zb = zb.insert_at_cursor(i).move_right().delete_at_cursor()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(f"ZIPPER SELF-TEST PASS: fuzz=3000 steps, snapshots_verified={len(snapshots)}, local_10k_ops_ms={elapsed_ms:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
