#!/usr/bin/env python3
"""Radix Tree (Patricia Trie) Compressed Prefix Map Engine."""
import argparse
import random
import sys
from typing import Any, Dict, Iterator, List, Optional, Tuple


class RadixNode:
    __slots__ = ("edge", "children", "has_value", "value")

    def __init__(self, edge: str = "", has_value: bool = False, value: Any = None):
        self.edge: str = edge
        self.children: Dict[str, "RadixNode"] = {}
        self.has_value: bool = has_value
        self.value: Any = value


def _lcp_len(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


class RadixTree:
    """Compressed prefix tree supporting edge splitting, path merging, LPM, and prefix scan."""

    def __init__(self) -> None:
        self.root = RadixNode("")
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: str, value: Any) -> Optional[Any]:
        node = self.root
        rem = key
        while True:
            if not rem:
                old = node.value if node.has_value else None
                if not node.has_value:
                    self._size += 1
                node.has_value = True
                node.value = value
                return old

            ch = rem[0]
            child = node.children.get(ch)
            if child is None:
                node.children[ch] = RadixNode(rem, has_value=True, value=value)
                self._size += 1
                return None

            k = _lcp_len(rem, child.edge)
            if k == len(child.edge):
                node = child
                rem = rem[k:]
            else:
                # Split child edge at k
                split_node = RadixNode(child.edge[:k])
                child.edge = child.edge[k:]
                split_node.children[child.edge[0]] = child
                node.children[ch] = split_node
                if k == len(rem):
                    split_node.has_value = True
                    split_node.value = value
                    self._size += 1
                    return None
                new_rem = rem[k:]
                split_node.children[new_rem[0]] = RadixNode(new_rem, has_value=True, value=value)
                self._size += 1
                return None

    def get(self, key: str, default: Any = None) -> Any:
        node = self.root
        rem = key
        while rem:
            child = node.children.get(rem[0])
            if child is None or not rem.startswith(child.edge):
                return default
            rem = rem[len(child.edge):]
            node = child
        return node.value if node.has_value else default

    def __contains__(self, key: str) -> bool:
        node = self.root
        rem = key
        while rem:
            child = node.children.get(rem[0])
            if child is None or not rem.startswith(child.edge):
                return False
            rem = rem[len(child.edge):]
            node = child
        return node.has_value

    def delete(self, key: str) -> Tuple[bool, Any]:
        path: List[Tuple[RadixNode, str, RadixNode]] = []
        node = self.root
        rem = key
        while rem:
            ch = rem[0]
            child = node.children.get(ch)
            if child is None or not rem.startswith(child.edge):
                return False, None
            path.append((node, ch, child))
            rem = rem[len(child.edge):]
            node = child
        if not node.has_value:
            return False, None

        old_val = node.value
        node.has_value = False
        node.value = None
        self._size -= 1

        # Clean up & compress upwards
        while path:
            parent, ch, cur = path.pop()
            if not cur.has_value and len(cur.children) == 0:
                del parent.children[ch]
            elif not cur.has_value and len(cur.children) == 1:
                only_child = next(iter(cur.children.values()))
                only_child.edge = cur.edge + only_child.edge
                parent.children[ch] = only_child
            else:
                break
        return True, old_val

    def longest_prefix_match(self, query: str) -> Optional[Tuple[str, Any]]:
        node = self.root
        rem = query
        matched_len = 0
        best: Optional[Tuple[str, Any]] = ("", node.value) if node.has_value else None
        while rem:
            child = node.children.get(rem[0])
            if child is None or not rem.startswith(child.edge):
                break
            matched_len += len(child.edge)
            rem = rem[len(child.edge):]
            node = child
            if node.has_value:
                best = (query[:matched_len], node.value)
        return best

    def items_with_prefix(self, prefix: str) -> List[Tuple[str, Any]]:
        node = self.root
        rem = prefix
        acc = ""
        while rem:
            child = node.children.get(rem[0])
            if child is None:
                return []
            k = _lcp_len(rem, child.edge)
            if k == len(rem):
                # prefix ends inside or at end of child.edge
                acc += child.edge
                node = child
                rem = ""
                break
            if k == len(child.edge):
                acc += child.edge
                rem = rem[k:]
                node = child
            else:
                return []
        res: List[Tuple[str, Any]] = []
        self._collect(node, acc, res)
        return res

    def _collect(self, node: RadixNode, cur_key: str, out: List[Tuple[str, Any]]) -> None:
        if node.has_value:
            out.append((cur_key, node.value))
        for ch in sorted(node.children):
            child = node.children[ch]
            self._collect(child, cur_key + child.edge, out)

    def node_count(self) -> int:
        cnt = 0
        stack = [self.root]
        while stack:
            n = stack.pop()
            cnt += 1
            stack.extend(n.children.values())
        return cnt

    def check_invariants(self) -> None:
        """Verify strict Patricia compression invariants: no empty edges, no non-root unvalued 1-child nodes."""
        stack = [self.root]
        counted = 0
        while stack:
            n = stack.pop()
            if n.has_value:
                counted += 1
            if n is not self.root:
                assert len(n.edge) > 0, "Non-root node with empty edge!"
                assert n.has_value or len(n.children) >= 2, f"Uncompressed internal node edge={n.edge!r}"
            for ch, child in n.children.items():
                assert child.edge[0] == ch, "Child map key mismatch!"
                stack.append(child)
        assert counted == self._size, f"Size mismatch: {counted} != {self._size}"


def run_self_test() -> None:
    rng = random.Random(20261230)
    rt = RadixTree()
    ref: Dict[str, int] = {}

    # Edge cases: empty key, shared prefixes, splits, merges
    for k, v in [("", 0), ("romane", 1), ("romanus", 2), ("romulus", 3), ("rubens", 4), ("ruber", 5), ("rubicon", 6)]:
        rt.insert(k, v)
        ref[k] = v
    rt.check_invariants()
    assert rt.longest_prefix_match("romanus_rex") == ("romanus", 2)
    assert rt.longest_prefix_match("xyz") == ("", 0)
    assert [k for k, _ in rt.items_with_prefix("rom")] == ["romane", "romanus", "romulus"]

    # 1500 randomized differential operations
    alphabet = ["a", "b", "c", "ab", "ba", "cab", "/api/", "/v1/", "/users/", "0", "1"]
    for step in range(1500):
        op = rng.choice(["ins", "ins", "del", "get", "lpm", "pfx"])
        if op == "ins":
            key = "".join(rng.choices(alphabet, k=rng.randint(0, 5)))
            val = step
            rt.insert(key, val)
            ref[key] = val
        elif op == "del":
            key = rng.choice(list(ref.keys())) if (ref and rng.random() < 0.7) else "".join(rng.choices(alphabet, k=3))
            ok, old = rt.delete(key)
            if key in ref:
                assert ok and old == ref.pop(key)
            else:
                assert not ok and old is None
        elif op == "get":
            key = rng.choice(list(ref.keys())) if (ref and rng.random() < 0.7) else "missing"
            assert rt.get(key) == ref.get(key)
        elif op == "lpm":
            q = "".join(rng.choices(alphabet, k=rng.randint(1, 6)))
            got = rt.longest_prefix_match(q)
            cands = [(k, v) for k, v in ref.items() if q.startswith(k)]
            exp = max(cands, key=lambda kv: len(kv[0])) if cands else None
            assert got == exp, f"LPM mismatch for {q!r}: {got} != {exp}"
        else:
            pfx = "".join(rng.choices(alphabet, k=rng.randint(0, 3)))
            got = rt.items_with_prefix(pfx)
            exp = sorted((k, v) for k, v in ref.items() if k.startswith(pfx))
            assert got == exp, f"Prefix mismatch for {pfx!r}"
        if step % 150 == 0:
            rt.check_invariants()

    rt.check_invariants()
    assert len(rt) == len(ref)
    print(f"PASS radix_tree self-test: 1500 ops verified, final_size={len(rt)}, nodes={rt.node_count()}, invariants=OK")


def main() -> int:
    ap = argparse.ArgumentParser(description="Radix Tree (Patricia Trie) Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    print("Run with --self-test to execute the 1,500-op differential verification suite.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
