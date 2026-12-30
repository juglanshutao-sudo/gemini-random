"""String Index & Multi-Pattern Matching V2: Trie, Radix Tree (with delete & edge merge), Aho-Corasick (dedup)."""
from __future__ import annotations
from collections import deque
from typing import Dict, List, Tuple


class TrieNode:
    __slots__ = ("children", "is_end")
    def __init__(self):
        self.children: Dict[str, "TrieNode"] = {}
        self.is_end = False


class StandardTrie:
    def __init__(self):
        self.root = TrieNode()
        self.node_count = 1

    def insert(self, word: str) -> None:
        cur = self.root
        for ch in word:
            if ch not in cur.children:
                cur.children[ch] = TrieNode()
                self.node_count += 1
            cur = cur.children[ch]
        cur.is_end = True

    def contains(self, word: str) -> bool:
        cur = self.root
        for ch in word:
            if ch not in cur.children:
                return False
            cur = cur.children[ch]
        return cur.is_end


class RadixNode:
    __slots__ = ("edges", "is_end")
    def __init__(self):
        self.edges: Dict[str, "RadixNode"] = {}
        self.is_end = False


class RadixTree:
    def __init__(self):
        self.root = RadixNode()
        self.node_count = 1

    def insert(self, word: str) -> None:
        cur = self.root
        rem = word
        while True:
            matched_edge = None
            lcp = 0
            for edge in cur.edges:
                k = 0
                lim = min(len(edge), len(rem))
                while k < lim and edge[k] == rem[k]:
                    k += 1
                if k > 0:
                    matched_edge = edge
                    lcp = k
                    break
            if matched_edge is None:
                if rem:
                    nxt = RadixNode()
                    nxt.is_end = True
                    cur.edges[rem] = nxt
                    self.node_count += 1
                else:
                    cur.is_end = True
                return
            child = cur.edges[matched_edge]
            if lcp == len(matched_edge):
                rem = rem[lcp:]
                cur = child
                if not rem:
                    cur.is_end = True
                    return
            else:
                split = RadixNode()
                self.node_count += 1
                del cur.edges[matched_edge]
                cur.edges[matched_edge[:lcp]] = split
                split.edges[matched_edge[lcp:]] = child
                rest = rem[lcp:]
                if rest:
                    leaf = RadixNode()
                    leaf.is_end = True
                    split.edges[rest] = leaf
                    self.node_count += 1
                else:
                    split.is_end = True
                return

    def contains(self, word: str) -> bool:
        cur = self.root
        rem = word
        while rem:
            found = False
            for edge, child in cur.edges.items():
                if rem.startswith(edge):
                    rem = rem[len(edge):]
                    cur = child
                    found = True
                    break
            if not found:
                return False
        return cur.is_end

    def delete(self, word: str) -> bool:
        """Delete a word and compress redundant single-child internal nodes."""
        deleted = False

        def _del(node: RadixNode, rem: str) -> bool:
            nonlocal deleted
            if not rem:
                if not node.is_end:
                    return False
                node.is_end = False
                deleted = True
                return len(node.edges) == 0
            for edge, child in list(node.edges.items()):
                if rem.startswith(edge):
                    prune_child = _del(child, rem[len(edge):])
                    if prune_child:
                        del node.edges[edge]
                        self.node_count -= 1
                    elif not child.is_end and len(child.edges) == 1:
                        sub_edge, grand = next(iter(child.edges.items()))
                        del node.edges[edge]
                        node.edges[edge + sub_edge] = grand
                        self.node_count -= 1
                    return not node.is_end and len(node.edges) == 0
            return False

        _del(self.root, word)
        return deleted


class AhoCorasick:
    def __init__(self, patterns: List[str]):
        self.goto: List[Dict[str, int]] = [{}]
        self.fail: List[int] = [0]
        self.out: List[List[str]] = [[]]
        # Deduplicate patterns while preserving order
        seen = set()
        for pat in patterns:
            if not pat or pat in seen:
                continue
            seen.add(pat)
            u = 0
            for ch in pat:
                if ch not in self.goto[u]:
                    self.goto[u][ch] = len(self.goto)
                    self.goto.append({})
                    self.fail.append(0)
                    self.out.append([])
                u = self.goto[u][ch]
            self.out[u].append(pat)
        q = deque()
        for ch, v in self.goto[0].items():
            self.fail[v] = 0
            q.append(v)
        while q:
            u = q.popleft()
            for ch, v in self.goto[u].items():
                q.append(v)
                f = self.fail[u]
                while f and ch not in self.goto[f]:
                    f = self.fail[f]
                self.fail[v] = self.goto[f].get(ch, 0)
                self.out[v].extend(self.out[self.fail[v]])

    def search(self, text: str) -> List[Tuple[int, str]]:
        hits = []
        u = 0
        for i, ch in enumerate(text):
            while u and ch not in self.goto[u]:
                u = self.fail[u]
            u = self.goto[u].get(ch, 0)
            for pat in self.out[u]:
                hits.append((i - len(pat) + 1, pat))
        return hits
