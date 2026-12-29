#!/usr/bin/env python3
"""From-Scratch AVL-Balanced Rope Text Buffer Engine with Line Indexing & Fuzz Verification."""
import argparse
import json
import random
import sys
import time
from typing import Optional, Tuple

LEAF_MAX = 64


class RopeNode:
    __slots__ = ("left", "right", "text", "length", "newlines", "height")

    def __init__(self, text: Optional[str] = None, left: Optional["RopeNode"] = None, right: Optional["RopeNode"] = None):
        self.text = text
        self.left = left
        self.right = right
        if text is not None:
            self.length = len(text)
            self.newlines = text.count("\n")
            self.height = 1
        else:
            l_len = left.length if left else 0
            r_len = right.length if right else 0
            l_nl = left.newlines if left else 0
            r_nl = right.newlines if right else 0
            l_h = left.height if left else 0
            r_h = right.height if right else 0
            self.length = l_len + r_len
            self.newlines = l_nl + r_nl
            self.height = 1 + max(l_h, r_h)

    @property
    def is_leaf(self) -> bool:
        return self.text is not None


def _height(n: Optional[RopeNode]) -> int:
    return n.height if n else 0


def _balance_factor(n: Optional[RopeNode]) -> int:
    if not n or n.is_leaf:
        return 0
    return _height(n.left) - _height(n.right)


def _rotate_right(y: RopeNode) -> RopeNode:
    x = y.left
    assert x is not None
    new_y = RopeNode(left=x.right, right=y.right)
    return RopeNode(left=x.left, right=new_y)


def _rotate_left(x: RopeNode) -> RopeNode:
    y = x.right
    assert y is not None
    new_x = RopeNode(left=x.left, right=y.left)
    return RopeNode(left=new_x, right=y.right)


def _rebalance(n: RopeNode) -> RopeNode:
    bf = _balance_factor(n)
    if bf > 1:
        if _balance_factor(n.left) < 0:
            n = RopeNode(left=_rotate_left(n.left), right=n.right)
        return _rotate_right(n)
    if bf < -1:
        if _balance_factor(n.right) > 0:
            n = RopeNode(left=n.left, right=_rotate_right(n.right))
        return _rotate_left(n)
    return n


def _concat(a: Optional[RopeNode], b: Optional[RopeNode]) -> Optional[RopeNode]:
    if a is None:
        return b
    if b is None:
        return a
    if a.is_leaf and b.is_leaf and a.length + b.length <= LEAF_MAX:
        return RopeNode(text=a.text + b.text)
    if _height(a) > _height(b) + 1:
        return _rebalance(RopeNode(left=a.left, right=_concat(a.right, b)))
    if _height(b) > _height(a) + 1:
        return _rebalance(RopeNode(left=_concat(a, b.left), right=b.right))
    return _rebalance(RopeNode(left=a, right=b))


def _split(node: Optional[RopeNode], index: int) -> Tuple[Optional[RopeNode], Optional[RopeNode]]:
    if node is None:
        return None, None
    if index <= 0:
        return None, node
    if index >= node.length:
        return node, None
    if node.is_leaf:
        left = RopeNode(text=node.text[:index]) if index > 0 else None
        right = RopeNode(text=node.text[index:]) if index < node.length else None
        return left, right
    l_len = node.left.length if node.left else 0
    if index == l_len:
        return node.left, node.right
    if index < l_len:
        ll, lr = _split(node.left, index)
        return ll, _concat(lr, node.right)
    rl, rr = _split(node.right, index - l_len)
    return _concat(node.left, rl), rr


def _from_string(s: str) -> Optional[RopeNode]:
    if not s:
        return None
    if len(s) <= LEAF_MAX:
        return RopeNode(text=s)
    mid = len(s) // 2
    return _concat(_from_string(s[:mid]), _from_string(s[mid:]))


class Rope:
    """Immutable-node AVL-balanced Rope text buffer with O(log n) edits and line queries."""

    def __init__(self, text: str = "", _root: Optional[RopeNode] = None):
        self._root = _root if _root is not None else _from_string(text)

    def __len__(self) -> int:
        return self._root.length if self._root else 0

    @property
    def height(self) -> int:
        return _height(self._root)

    @property
    def line_count(self) -> int:
        return (self._root.newlines if self._root else 0) + 1

    def to_string(self) -> str:
        out = []

        def walk(n: Optional[RopeNode]):
            if not n:
                return
            if n.is_leaf:
                out.append(n.text)
            else:
                walk(n.left)
                walk(n.right)

        walk(self._root)
        return "".join(out)

    def char_at(self, index: int) -> str:
        if index < 0 or index >= len(self):
            raise IndexError(index)
        cur = self._root
        while cur and not cur.is_leaf:
            l_len = cur.left.length if cur.left else 0
            if index < l_len:
                cur = cur.left
            else:
                index -= l_len
                cur = cur.right
        return cur.text[index]

    def insert(self, index: int, text: str) -> "Rope":
        index = max(0, min(len(self), index))
        if not text:
            return self
        left, right = _split(self._root, index)
        mid = _from_string(text)
        return Rope(_root=_concat(_concat(left, mid), right))

    def delete(self, start: int, end: int) -> "Rope":
        start = max(0, min(len(self), start))
        end = max(start, min(len(self), end))
        if start == end:
            return self
        left, rest = _split(self._root, start)
        _, right = _split(rest, end - start)
        return Rope(_root=_concat(left, right))

    def slice(self, start: int, end: int) -> str:
        start = max(0, min(len(self), start))
        end = max(start, min(len(self), end))
        if start == end:
            return ""
        _, rest = _split(self._root, start)
        mid, _ = _split(rest, end - start)
        return Rope(_root=mid).to_string()

    def line_to_offset(self, line_no: int) -> int:
        """Return 0-based character offset of 0-based line_no."""
        if line_no <= 0:
            return 0
        if line_no >= self.line_count:
            return len(self)
        cur = self._root
        offset = 0
        rem_nl = line_no
        while cur and not cur.is_leaf:
            l_nl = cur.left.newlines if cur.left else 0
            if rem_nl <= l_nl:
                cur = cur.left
            else:
                rem_nl -= l_nl
                offset += cur.left.length if cur.left else 0
                cur = cur.right
        assert cur and cur.text is not None
        pos = -1
        for _ in range(rem_nl):
            pos = cur.text.find("\n", pos + 1)
        return offset + pos + 1


def verify_avl_invariant(node: Optional[RopeNode]) -> int:
    if node is None:
        return 0
    if node.is_leaf:
        assert node.height == 1 and node.length == len(node.text) and node.newlines == node.text.count("\n")
        return 1
    lh = verify_avl_invariant(node.left)
    rh = verify_avl_invariant(node.right)
    assert abs(lh - rh) <= 1, f"AVL imbalance: {lh} vs {rh}"
    assert node.height == 1 + max(lh, rh)
    assert node.length == (node.left.length if node.left else 0) + (node.right.length if node.right else 0)
    assert node.newlines == (node.left.newlines if node.left else 0) + (node.right.newlines if node.right else 0)
    return node.height


def run_self_tests() -> int:
    rng = random.Random(2026)
    ref = "alpha\nbeta\ngamma\n"
    rope = Rope(ref)
    for step in range(400):
        op = rng.choice(["insert", "delete", "slice", "line"])
        if op == "insert":
            pos = rng.randint(0, len(ref))
            chunk = "".join(rng.choices("abcde\n01234", k=rng.randint(1, 90)))
            ref = ref[:pos] + chunk + ref[pos:]
            rope = rope.insert(pos, chunk)
        elif op == "delete" and len(ref) > 0:
            a = rng.randint(0, len(ref))
            b = rng.randint(a, min(len(ref), a + 80))
            ref = ref[:a] + ref[b:]
            rope = rope.delete(a, b)
        elif op == "slice":
            a = rng.randint(0, len(ref))
            b = rng.randint(a, len(ref))
            assert rope.slice(a, b) == ref[a:b]
        else:
            lines = ref.split("\n")
            assert rope.line_count == len(lines)
            ln = rng.randint(0, len(lines) - 1)
            expected_off = sum(len(x) + 1 for x in lines[:ln])
            assert rope.line_to_offset(ln) == expected_off
        if step % 25 == 0:
            assert rope.to_string() == ref
            verify_avl_invariant(rope._root)

    assert rope.to_string() == ref
    verify_avl_invariant(rope._root)

    # Benchmark 2000 random mid-document inserts on a 200KB document
    big = "x" * 200_000
    t0 = time.perf_counter()
    r = Rope(big)
    for i in range(1000):
        r = r.insert((i * 197) % len(r), "hello\n")
    rope_ms = (time.perf_counter() - t0) * 1000

    t1 = time.perf_counter()
    s = big
    for i in range(1000):
        pos = (i * 197) % len(s)
        s = s[:pos] + "hello\n" + s[pos:]
    str_ms = (time.perf_counter() - t1) * 1000
    assert r.to_string() == s

    print(json.dumps({
        "fuzz_ops": 400,
        "avl_invariant": "PASS",
        "bench_200kb_1000_inserts_rope_ms": round(rope_ms, 2),
        "bench_200kb_1000_inserts_str_ms": round(str_ms, 2),
        "speedup_vs_str": round(str_ms / max(rope_ms, 0.01), 2),
        "final_height": r.height,
        "status": "PASS",
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="AVL-Balanced Rope Text Buffer Engine.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    return run_self_tests()


if __name__ == "__main__":
    sys.exit(main())
