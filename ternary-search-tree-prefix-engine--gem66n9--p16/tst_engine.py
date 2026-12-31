#!/usr/bin/env python3
"""Ternary Search Tree (TST) Prefix, Wildcard & Near-Neighbor Engine (gem66n9-p16).

Implements Bentley & Sedgewick's Ternary Search Tree (1997) with:
- Exact insert / get / delete (with empty-branch pruning)
- Lexicographically sorted prefix search
- Longest-prefix-of query
- Single-character wildcard search ('.')
- Near-neighbor (Hamming distance <= d) search
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple


@dataclass
class _Node:
    char: str
    left: Optional["_Node"] = None
    mid: Optional["_Node"] = None
    right: Optional["_Node"] = None
    has_val: bool = False
    val: Any = None


class TernarySearchTree:
    def __init__(self) -> None:
        self._root: Optional[_Node] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: str, value: Any = True) -> None:
        if not key:
            raise ValueError("Empty string keys are not supported in TST")
        self._root = self._put(self._root, key, value, 0)

    def _put(self, node: Optional[_Node], key: str, val: Any, idx: int) -> _Node:
        ch = key[idx]
        if node is None:
            node = _Node(char=ch)
        if ch < node.char:
            node.left = self._put(node.left, key, val, idx)
        elif ch > node.char:
            node.right = self._put(node.right, key, val, idx)
        elif idx < len(key) - 1:
            node.mid = self._put(node.mid, key, val, idx + 1)
        else:
            if not node.has_val:
                self._size += 1
            node.has_val = True
            node.val = val
        return node

    def _get_node(self, node: Optional[_Node], key: str, idx: int) -> Optional[_Node]:
        while node is not None:
            ch = key[idx]
            if ch < node.char:
                node = node.left
            elif ch > node.char:
                node = node.right
            elif idx < len(key) - 1:
                node = node.mid
                idx += 1
            else:
                return node
        return None

    def get(self, key: str, default: Any = None) -> Any:
        if not key:
            return default
        node = self._get_node(self._root, key, 0)
        return node.val if (node is not None and node.has_val) else default

    def contains(self, key: str) -> bool:
        if not key:
            return False
        node = self._get_node(self._root, key, 0)
        return node is not None and node.has_val

    def delete(self, key: str) -> bool:
        if not key or not self.contains(key):
            return False
        self._root = self._delete(self._root, key, 0)
        self._size -= 1
        return True

    def _delete(self, node: Optional[_Node], key: str, idx: int) -> Optional[_Node]:
        if node is None:
            return None
        ch = key[idx]
        if ch < node.char:
            node.left = self._delete(node.left, key, idx)
        elif ch > node.char:
            node.right = self._delete(node.right, key, idx)
        elif idx < len(key) - 1:
            node.mid = self._delete(node.mid, key, idx + 1)
        else:
            node.has_val = False
            node.val = None
        if not node.has_val and node.left is None and node.mid is None and node.right is None:
            return None
        return node

    def _collect(self, node: Optional[_Node], prefix: List[str], out: List[Tuple[str, Any]]) -> None:
        if node is None:
            return
        self._collect(node.left, prefix, out)
        prefix.append(node.char)
        if node.has_val:
            out.append(("".join(prefix), node.val))
        self._collect(node.mid, prefix, out)
        prefix.pop()
        self._collect(node.right, prefix, out)

    def keys_with_prefix(self, prefix: str) -> List[Tuple[str, Any]]:
        out: List[Tuple[str, Any]] = []
        if not prefix:
            self._collect(self._root, [], out)
            return out
        node = self._get_node(self._root, prefix, 0)
        if node is None:
            return out
        if node.has_val:
            out.append((prefix, node.val))
        self._collect(node.mid, list(prefix), out)
        return out

    def longest_prefix_of(self, query: str) -> str:
        if not query:
            return ""
        best_len = 0
        node = self._root
        idx = 0
        while node is not None and idx < len(query):
            ch = query[idx]
            if ch < node.char:
                node = node.left
            elif ch > node.char:
                node = node.right
            else:
                idx += 1
                if node.has_val:
                    best_len = idx
                node = node.mid
        return query[:best_len]

    def wildcard_match(self, pattern: str) -> List[Tuple[str, Any]]:
        """Match keys of exact len(pattern) where '.' matches any single character."""
        out: List[Tuple[str, Any]] = []
        if not pattern:
            return out

        def _dfs(node: Optional[_Node], idx: int, acc: List[str]) -> None:
            if node is None:
                return
            ch = pattern[idx]
            if ch == "." or ch < node.char:
                _dfs(node.left, idx, acc)
            if ch == "." or ch == node.char:
                acc.append(node.char)
                if idx == len(pattern) - 1:
                    if node.has_val:
                        out.append(("".join(acc), node.val))
                else:
                    _dfs(node.mid, idx + 1, acc)
                acc.pop()
            if ch == "." or ch > node.char:
                _dfs(node.right, idx, acc)

        _dfs(self._root, 0, [])
        return out

    def near_search(self, target: str, max_hamming: int) -> List[Tuple[str, Any]]:
        """Return all keys of len(target) within Hamming distance <= max_hamming."""
        out: List[Tuple[str, Any]] = []
        if not target or max_hamming < 0:
            return out

        def _dfs(node: Optional[_Node], idx: int, rem: int, acc: List[str]) -> None:
            if node is None or rem < 0:
                return
            ch = target[idx]
            if rem > 0 or ch < node.char:
                _dfs(node.left, idx, rem, acc)
            cost = 0 if ch == node.char else 1
            if rem >= cost:
                acc.append(node.char)
                if idx == len(target) - 1:
                    if node.has_val:
                        out.append(("".join(acc), node.val))
                else:
                    _dfs(node.mid, idx + 1, rem - cost, acc)
                acc.pop()
            if rem > 0 or ch > node.char:
                _dfs(node.right, idx, rem, acc)

        _dfs(self._root, 0, max_hamming, [])
        return out


def run_self_tests() -> None:
    tst = TernarySearchTree()
    words = [
        ("she", 1), ("sells", 2), ("sea", 3), ("shells", 4),
        ("by", 5), ("the", 6), ("shore", 7), ("shell", 8), ("shores", 9),
    ]
    for w, v in words:
        tst.insert(w, v)
    assert len(tst) == 9
    assert tst.get("shells") == 4
    assert tst.get("missing", -1) == -1

    pref = [k for k, _ in tst.keys_with_prefix("sh")]
    assert pref == ["she", "shell", "shells", "shore", "shores"], f"Bad prefix: {pref}"
    assert tst.longest_prefix_of("shellsort") == "shells"
    assert tst.longest_prefix_of("shoreline") == "shore"

    wc = [k for k, _ in tst.wildcard_match("sh..e")]
    assert wc == ["shore"], f"Bad wildcard: {wc}"
    wc2 = [k for k, _ in tst.wildcard_match("s.a")]
    assert wc2 == ["sea"]

    near = [k for k, _ in tst.near_search("shall", 1)]
    assert near == ["shell"], f"Bad near search: {near}"

    assert tst.delete("shells") is True
    assert tst.contains("shells") is False
    assert tst.contains("shell") is True
    assert len(tst) == 8
    assert tst.longest_prefix_of("shellsort") == "shell"
    print(f"SELF_TEST_PASS: size={len(tst)}, prefix_sh={len(pref)}, wildcard={wc}, near={near}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Ternary Search Tree Prefix & Wildcard Engine")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()
    if args.self_test:
        run_self_tests()
        return 0
    run_self_tests()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
