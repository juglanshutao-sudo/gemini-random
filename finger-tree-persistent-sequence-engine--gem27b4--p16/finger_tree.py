#!/usr/bin/env python3
"""Persistent 2-3 Finger Tree Indexed Sequence Engine (Hinze & Paterson 2006, Batch 27 P16).

Provides immutable, structurally shared persistent sequences with:
  - push_left / push_right / pop_left / pop_right: amortized O(1)
  - concat / split_at / get: O(log n) using cached subtree sizes
"""
import argparse, random, sys
from dataclasses import dataclass
from typing import Any, Iterator, List, Tuple, Union


@dataclass(frozen=True)
class Leaf:
    val: Any
    size: int = 1


@dataclass(frozen=True)
class Node2:
    a: Any
    b: Any
    size: int


@dataclass(frozen=True)
class Node3:
    a: Any
    b: Any
    c: Any
    size: int


def sz(x: Any) -> int:
    return x.size


def make_node2(a: Any, b: Any) -> Node2:
    return Node2(a, b, sz(a) + sz(b))


def make_node3(a: Any, b: Any, c: Any) -> Node3:
    return Node3(a, b, c, sz(a) + sz(b) + sz(c))


def node_to_list(node: Union[Node2, Node3]) -> Tuple[Any, ...]:
    if isinstance(node, Node2):
        return (node.a, node.b)
    return (node.a, node.b, node.c)


def nodes(xs: List[Any]) -> List[Union[Node2, Node3]]:
    n = len(xs)
    if n == 2:
        return [make_node2(xs[0], xs[1])]
    if n == 3:
        return [make_node3(xs[0], xs[1], xs[2])]
    if n == 4:
        return [make_node2(xs[0], xs[1]), make_node2(xs[2], xs[3])]
    return [make_node3(xs[0], xs[1], xs[2])] + nodes(xs[3:])


@dataclass(frozen=True)
class Empty:
    size: int = 0


@dataclass(frozen=True)
class Single:
    elem: Any
    size: int


@dataclass(frozen=True)
class Deep:
    left: Tuple[Any, ...]
    mid: Any
    right: Tuple[Any, ...]
    size: int


EMPTY = Empty()


def make_deep(left: Tuple[Any, ...], mid: Any, right: Tuple[Any, ...]) -> Deep:
    total = sum(sz(x) for x in left) + mid.size + sum(sz(x) for x in right)
    return Deep(left, mid, right, total)


def _push_left(tree: Any, x: Any) -> Any:
    if isinstance(tree, Empty):
        return Single(x, sz(x))
    if isinstance(tree, Single):
        return make_deep((x,), EMPTY, (tree.elem,))
    if len(tree.left) < 4:
        return make_deep((x,) + tree.left, tree.mid, tree.right)
    a, b, c, d = tree.left
    return make_deep((x, a), _push_left(tree.mid, make_node3(b, c, d)), tree.right)


def _push_right(tree: Any, x: Any) -> Any:
    if isinstance(tree, Empty):
        return Single(x, sz(x))
    if isinstance(tree, Single):
        return make_deep((tree.elem,), EMPTY, (x,))
    if len(tree.right) < 4:
        return make_deep(tree.left, tree.mid, tree.right + (x,))
    a, b, c, d = tree.right
    return make_deep(tree.left, _push_right(tree.mid, make_node3(a, b, c)), (d, x))


def _from_digit(d: Tuple[Any, ...]) -> Any:
    t: Any = EMPTY
    for x in d:
        t = _push_right(t, x)
    return t


def _pop_left(tree: Any) -> Tuple[Any, Any]:
    if isinstance(tree, Empty):
        raise IndexError("pop_left from empty FingerTree")
    if isinstance(tree, Single):
        return tree.elem, EMPTY
    head = tree.left[0]
    rest = tree.left[1:]
    if rest:
        return head, make_deep(rest, tree.mid, tree.right)
    if isinstance(tree.mid, Empty):
        return head, _from_digit(tree.right)
    node, new_mid = _pop_left(tree.mid)
    return head, make_deep(node_to_list(node), new_mid, tree.right)


def _pop_right(tree: Any) -> Tuple[Any, Any]:
    if isinstance(tree, Empty):
        raise IndexError("pop_right from empty FingerTree")
    if isinstance(tree, Single):
        return tree.elem, EMPTY
    last = tree.right[-1]
    rest = tree.right[:-1]
    if rest:
        return last, make_deep(tree.left, tree.mid, rest)
    if isinstance(tree.mid, Empty):
        return last, _from_digit(tree.left)
    node, new_mid = _pop_right(tree.mid)
    return last, make_deep(tree.left, new_mid, node_to_list(node))


def _app3(t1: Any, mid_elems: List[Any], t2: Any) -> Any:
    if isinstance(t1, Empty):
        res = t2
        for x in reversed(mid_elems):
            res = _push_left(res, x)
        return res
    if isinstance(t2, Empty):
        res = t1
        for x in mid_elems:
            res = _push_right(res, x)
        return res
    if isinstance(t1, Single):
        return _push_left(_app3(EMPTY, mid_elems, t2), t1.elem)
    if isinstance(t2, Single):
        return _push_right(_app3(t1, mid_elems, EMPTY), t2.elem)
    return make_deep(
        t1.left,
        _app3(t1.mid, nodes(list(t1.right) + mid_elems + list(t2.left)), t2.mid),
        t2.right,
    )


def _deep_left(left: Tuple[Any, ...], mid: Any, right: Tuple[Any, ...]) -> Any:
    if left:
        return make_deep(left, mid, right)
    if isinstance(mid, Empty):
        return _from_digit(right)
    node, new_mid = _pop_left(mid)
    return make_deep(node_to_list(node), new_mid, right)


def _deep_right(left: Tuple[Any, ...], mid: Any, right: Tuple[Any, ...]) -> Any:
    if right:
        return make_deep(left, mid, right)
    if isinstance(mid, Empty):
        return _from_digit(left)
    node, new_mid = _pop_right(mid)
    return make_deep(left, new_mid, node_to_list(node))


def _split_digit(idx: int, d: Tuple[Any, ...]) -> Tuple[Tuple[Any, ...], Any, Tuple[Any, ...], int]:
    acc = 0
    for i, x in enumerate(d):
        s = sz(x)
        if acc + s > idx:
            return d[:i], x, d[i + 1:], idx - acc
        acc += s
    raise IndexError("split_digit index out of range")


def _split_tree(idx: int, tree: Any) -> Tuple[Any, Any, Any, int]:
    if isinstance(tree, Single):
        return EMPTY, tree.elem, EMPTY, idx
    l_sz = sum(sz(x) for x in tree.left)
    if idx < l_sz:
        l, x, r, rem = _split_digit(idx, tree.left)
        return _from_digit(l), x, _deep_left(r, tree.mid, tree.right), rem
    m_sz = l_sz + tree.mid.size
    if idx < m_sz:
        ml, xs_node, mr, rem_m = _split_tree(idx - l_sz, tree.mid)
        l, x, r, rem = _split_digit(rem_m, node_to_list(xs_node))
        return _deep_right(tree.left, ml, l), x, _deep_left(r, mr, tree.right), rem
    l, x, r, rem = _split_digit(idx - m_sz, tree.right)
    return _deep_right(tree.left, tree.mid, l), x, _from_digit(r), rem


def _iter_elem(x: Any) -> Iterator[Any]:
    if isinstance(x, Leaf):
        yield x.val
    elif isinstance(x, Node2):
        yield from _iter_elem(x.a)
        yield from _iter_elem(x.b)
    elif isinstance(x, Node3):
        yield from _iter_elem(x.a)
        yield from _iter_elem(x.b)
        yield from _iter_elem(x.c)


def _iter_tree(tree: Any) -> Iterator[Any]:
    if isinstance(tree, Empty):
        return
    if isinstance(tree, Single):
        yield from _iter_elem(tree.elem)
        return
    for x in tree.left:
        yield from _iter_elem(x)
    yield from _iter_tree(tree.mid)
    for x in tree.right:
        yield from _iter_elem(x)


class FingerSeq:
    """Immutable persistent indexed sequence backed by a 2-3 Finger Tree."""

    def __init__(self, _root: Any = EMPTY):
        self._root = _root

    @classmethod
    def from_iterable(cls, items) -> "FingerSeq":
        t: Any = EMPTY
        for v in items:
            t = _push_right(t, Leaf(v))
        return cls(t)

    def __len__(self) -> int:
        return self._root.size

    def push_left(self, val: Any) -> "FingerSeq":
        return FingerSeq(_push_left(self._root, Leaf(val)))

    def push_right(self, val: Any) -> "FingerSeq":
        return FingerSeq(_push_right(self._root, Leaf(val)))

    def pop_left(self) -> Tuple[Any, "FingerSeq"]:
        leaf, rest = _pop_left(self._root)
        return leaf.val, FingerSeq(rest)

    def pop_right(self) -> Tuple[Any, "FingerSeq"]:
        leaf, rest = _pop_right(self._root)
        return leaf.val, FingerSeq(rest)

    def concat(self, other: "FingerSeq") -> "FingerSeq":
        return FingerSeq(_app3(self._root, [], other._root))

    def split_at(self, idx: int) -> Tuple["FingerSeq", "FingerSeq"]:
        n = len(self)
        if idx < 0 or idx > n:
            raise IndexError(f"split_at index {idx} out of range [0, {n}]")
        if idx == 0:
            return FingerSeq(EMPTY), self
        if idx == n:
            return self, FingerSeq(EMPTY)
        l, x, r, _ = _split_tree(idx, self._root)
        return FingerSeq(l), FingerSeq(_push_left(r, x))

    def get(self, idx: int) -> Any:
        n = len(self)
        if idx < 0:
            idx += n
        if idx < 0 or idx >= n:
            raise IndexError(f"index {idx} out of range")
        _, x, _, _ = _split_tree(idx, self._root)
        return x.val

    def to_list(self) -> List[Any]:
        return list(_iter_tree(self._root))


def run_self_test() -> int:
    rng = random.Random(202627)
    # Keep a history of immutable snapshots to verify true persistence!
    versions: List[Tuple[FingerSeq, Tuple[Any, ...]]] = [(FingerSeq(), ())]
    for step in range(2000):
        seq, ref = versions[-1]
        op = rng.choice(["push_l", "push_r", "pop_l", "pop_r", "get", "split_concat"])
        if op == "push_l":
            v = step
            seq2, ref2 = seq.push_left(v), (v,) + ref
            versions.append((seq2, ref2))
        elif op == "push_r":
            v = step
            seq2, ref2 = seq.push_right(v), ref + (v,)
            versions.append((seq2, ref2))
        elif op == "pop_l" and len(ref) > 0:
            val, seq2 = seq.pop_left()
            assert val == ref[0]
            versions.append((seq2, ref[1:]))
        elif op == "pop_r" and len(ref) > 0:
            val, seq2 = seq.pop_right()
            assert val == ref[-1]
            versions.append((seq2, ref[:-1]))
        elif op == "get" and len(ref) > 0:
            idx = rng.randrange(len(ref))
            assert seq.get(idx) == ref[idx]
        elif op == "split_concat":
            idx = rng.randint(0, len(ref))
            l, r = seq.split_at(idx)
            assert len(l) == idx and len(r) == len(ref) - idx
            # Re-concatenate in swapped order to exercise both split and concat
            seq2 = r.concat(l)
            ref2 = ref[idx:] + ref[:idx]
            versions.append((seq2, ref2))
        # Periodically verify an older snapshot was NEVER mutated
        if step % 100 == 0:
            old_seq, old_ref = rng.choice(versions)
            assert tuple(old_seq.to_list()) == old_ref, "Persistence violated!"
    final_seq, final_ref = versions[-1]
    assert tuple(final_seq.to_list()) == final_ref
    print(f"[PASS] finger_tree self-test passed (2,000-op persistence & differential fuzz test vs tuple, final len={len(final_seq)}).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Persistent 2-3 Finger Tree Sequence Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    s = FingerSeq.from_iterable(range(10))
    l, r = s.split_at(4)
    print("Original:", s.to_list(), "Split@4:", l.to_list(), r.to_list(), "Concat(r,l):", r.concat(l).to_list())
    return 0


if __name__ == "__main__":
    sys.exit(main())
