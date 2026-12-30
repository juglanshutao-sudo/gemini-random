"""From-scratch Standard Trie, Compressed Radix/Patricia Tree, and Aho-Corasick Automaton."""

from collections import deque
from typing import Dict, List, Tuple


class StandardTrie:
    def __init__(self):
        self.children: List[Dict[str, int]] = [{}]
        self.terminal: List[bool] = [False]

    def insert(self, word: str):
        u = 0
        for ch in word:
            nxt = self.children[u].get(ch)
            if nxt is None:
                nxt = len(self.children)
                self.children[u][ch] = nxt
                self.children.append({})
                self.terminal.append(False)
            u = nxt
        self.terminal[u] = True

    def contains(self, word: str) -> bool:
        u = 0
        for ch in word:
            u = self.children[u].get(ch)
            if u is None:
                return False
        return self.terminal[u]

    @property
    def node_count(self) -> int:
        return len(self.children)


class RadixNode:
    __slots__ = ("edges", "is_end")

    def __init__(self, is_end: bool = False):
        self.edges: Dict[str, Tuple[str, "RadixNode"]] = {}
        self.is_end = is_end


class RadixTree:
    """Compressed Radix (Patricia) Tree collapsing single-child edge chains."""

    def __init__(self):
        self.root = RadixNode()

    def insert(self, word: str):
        node = self.root
        i = 0
        n = len(word)
        while i < n:
            ch = word[i]
            if ch not in node.edges:
                node.edges[ch] = (word[i:], RadixNode(is_end=True))
                return
            label, child = node.edges[ch]
            k = 0
            while k < len(label) and i + k < n and label[k] == word[i + k]:
                k += 1
            if k == len(label):
                node = child
                i += k
            else:
                # Split edge at k
                mid = RadixNode(is_end=(i + k == n))
                mid.edges[label[k]] = (label[k:], child)
                if i + k < n:
                    mid.edges[word[i + k]] = (word[i + k:], RadixNode(is_end=True))
                node.edges[ch] = (label[:k], mid)
                return
        node.is_end = True

    def contains(self, word: str) -> bool:
        node = self.root
        i = 0
        n = len(word)
        while i < n:
            ch = word[i]
            if ch not in node.edges:
                return False
            label, child = node.edges[ch]
            if not word.startswith(label, i):
                return False
            i += len(label)
            node = child
        return node.is_end

    @property
    def node_count(self) -> int:
        cnt = 0
        stack = [self.root]
        while stack:
            u = stack.pop()
            cnt += 1
            for _, child in u.edges.values():
                stack.append(child)
        return cnt


class AhoCorasick:
    """Aho & Corasick (1975) linear-time multi-pattern string matching automaton."""

    def __init__(self, patterns: List[str]):
        self.goto: List[Dict[str, int]] = [{}]
        self.fail: List[int] = [0]
        self.out: List[List[str]] = [[]]
        for pat in patterns:
            if not pat:
                continue
            u = 0
            for ch in pat:
                nxt = self.goto[u].get(ch)
                if nxt is None:
                    nxt = len(self.goto)
                    self.goto[u][ch] = nxt
                    self.goto.append({})
                    self.fail.append(0)
                    self.out.append([])
                u = nxt
            self.out[u].append(pat)
        self._build_links()

    def _build_links(self):
        q = deque()
        for ch, nxt in self.goto[0].items():
            self.fail[nxt] = 0
            q.append(nxt)
        while q:
            u = q.popleft()
            for ch, v in self.goto[u].items():
                f = self.fail[u]
                while f > 0 and ch not in self.goto[f]:
                    f = self.fail[f]
                self.fail[v] = self.goto[f].get(ch, 0)
                self.out[v].extend(self.out[self.fail[v]])
                q.append(v)

    def search(self, text: str) -> List[Tuple[int, str]]:
        """Return list of (start_index, pattern) for all overlapping occurrences."""
        res: List[Tuple[int, str]] = []
        u = 0
        for idx, ch in enumerate(text):
            while u > 0 and ch not in self.goto[u]:
                u = self.fail[u]
            u = self.goto[u].get(ch, 0)
            for pat in self.out[u]:
                res.append((idx - len(pat) + 1, pat))
        return res
