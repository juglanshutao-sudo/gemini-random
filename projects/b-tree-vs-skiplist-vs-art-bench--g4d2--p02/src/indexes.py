"""Ordered Index Structures (V2): B+Tree (exact cmp counting, order>=3), SkipList, ART (bounded key validation)."""
from __future__ import annotations
import random


class BPlusNode:
    def __init__(self, is_leaf: bool = False):
        self.is_leaf = is_leaf
        self.keys: list[int] = []
        self.children: list = []
        self.next: BPlusNode | None = None


class BPlusTree:
    def __init__(self, order: int = 32):
        if order < 3:
            raise ValueError(f"BPlusTree order must be >= 3, got {order}")
        self.order = order
        self.root = BPlusNode(is_leaf=True)
        self.comparisons = 0
        self.node_count = 1

    def _bisect_left(self, keys: list[int], key: int) -> int:
        lo, hi = 0, len(keys)
        while lo < hi:
            mid = (lo + hi) // 2
            self.comparisons += 1
            if keys[mid] < key:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def _bisect_right(self, keys: list[int], key: int) -> int:
        lo, hi = 0, len(keys)
        while lo < hi:
            mid = (lo + hi) // 2
            self.comparisons += 1
            if key < keys[mid]:
                hi = mid
            else:
                lo = mid + 1
        return lo

    def insert(self, key: int, val: int) -> None:
        root = self.root
        if len(root.keys) >= self.order - 1:
            new_root = BPlusNode(is_leaf=False)
            new_root.children.append(root)
            self.node_count += 1
            self._split_child(new_root, 0)
            self.root = new_root
        self._insert_nonfull(self.root, key, val)

    def _split_child(self, parent: BPlusNode, idx: int) -> None:
        child = parent.children[idx]
        mid = len(child.keys) // 2
        sibling = BPlusNode(is_leaf=child.is_leaf)
        self.node_count += 1
        if child.is_leaf:
            sibling.keys = child.keys[mid:]
            sibling.children = child.children[mid:]
            child.keys = child.keys[:mid]
            child.children = child.children[:mid]
            sibling.next = child.next
            child.next = sibling
            parent.keys.insert(idx, sibling.keys[0])
            parent.children.insert(idx + 1, sibling)
        else:
            promote = child.keys[mid]
            sibling.keys = child.keys[mid + 1:]
            sibling.children = child.children[mid + 1:]
            child.keys = child.keys[:mid]
            child.children = child.children[:mid + 1]
            parent.keys.insert(idx, promote)
            parent.children.insert(idx + 1, sibling)

    def _insert_nonfull(self, node: BPlusNode, key: int, val: int) -> None:
        if node.is_leaf:
            i = self._bisect_left(node.keys, key)
            if i < len(node.keys) and node.keys[i] == key:
                node.children[i] = val
            else:
                node.keys.insert(i, key)
                node.children.insert(i, val)
        else:
            i = self._bisect_right(node.keys, key)
            if len(node.children[i].keys) >= self.order - 1:
                self._split_child(node, i)
                self.comparisons += 1
                if key >= node.keys[i]:
                    i += 1
            self._insert_nonfull(node.children[i], key, val)

    def get(self, key: int) -> int | None:
        node = self.root
        while not node.is_leaf:
            i = self._bisect_right(node.keys, key)
            node = node.children[i]
        i = self._bisect_left(node.keys, key)
        if i < len(node.keys) and node.keys[i] == key:
            return node.children[i]
        return None

    def range_scan(self, lo: int, hi: int) -> list[tuple[int, int]]:
        if lo > hi:
            return []
        node = self.root
        while not node.is_leaf:
            i = self._bisect_right(node.keys, lo)
            node = node.children[i]
        out: list[tuple[int, int]] = []
        i = self._bisect_left(node.keys, lo)
        while node is not None:
            while i < len(node.keys):
                k = node.keys[i]
                self.comparisons += 1
                if k > hi:
                    return out
                out.append((k, node.children[i]))
                i += 1
            node = node.next
            i = 0
        return out


class SkipNode:
    __slots__ = ("key", "val", "forward")
    def __init__(self, key: int, val: int, level: int):
        self.key = key
        self.val = val
        self.forward: list[SkipNode | None] = [None] * (level + 1)


class SkipList:
    def __init__(self, max_level: int = 16, p: float = 0.5, seed: int = 42):
        self.max_level = max_level
        self.p = p
        self.rng = random.Random(seed)
        self.header = SkipNode(-1, -1, max_level)
        self.level = 0
        self.comparisons = 0
        self.node_count = 1

    def _random_level(self) -> int:
        lvl = 0
        while self.rng.random() < self.p and lvl < self.max_level:
            lvl += 1
        return lvl

    def insert(self, key: int, val: int) -> None:
        update = [None] * (self.max_level + 1)
        cur = self.header
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None:
                self.comparisons += 1
                if cur.forward[i].key < key:
                    cur = cur.forward[i]
                else:
                    break
            update[i] = cur
        nxt = cur.forward[0]
        if nxt is not None and nxt.key == key:
            nxt.val = val
            return
        lvl = self._random_level()
        if lvl > self.level:
            for i in range(self.level + 1, lvl + 1):
                update[i] = self.header
            self.level = lvl
        node = SkipNode(key, val, lvl)
        self.node_count += 1
        for i in range(lvl + 1):
            node.forward[i] = update[i].forward[i]
            update[i].forward[i] = node

    def get(self, key: int) -> int | None:
        cur = self.header
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None:
                self.comparisons += 1
                if cur.forward[i].key < key:
                    cur = cur.forward[i]
                else:
                    break
        cur = cur.forward[0]
        if cur is not None and cur.key == key:
            return cur.val
        return None

    def range_scan(self, lo: int, hi: int) -> list[tuple[int, int]]:
        if lo > hi:
            return []
        cur = self.header
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None:
                self.comparisons += 1
                if cur.forward[i].key < lo:
                    cur = cur.forward[i]
                else:
                    break
        cur = cur.forward[0]
        out: list[tuple[int, int]] = []
        while cur is not None:
            self.comparisons += 1
            if cur.key > hi:
                break
            out.append((cur.key, cur.val))
            cur = cur.forward[0]
        return out


class ARTNode:
    __slots__ = ("prefix", "children", "is_leaf", "key", "val")
    def __init__(self, prefix: bytes = b"", is_leaf: bool = False, key: int = -1, val: int = -1):
        self.prefix = prefix
        self.children: dict[int, ARTNode] = {}
        self.is_leaf = is_leaf
        self.key = key
        self.val = val

    def tier_bytes(self) -> int:
        if self.is_leaf:
            return 24
        n = len(self.children)
        if n <= 4: return 48
        if n <= 16: return 160
        if n <= 48: return 640
        return 2048


class AdaptiveRadixTree:
    """Big-endian uint64 ART with explicit range validation and bounded subtree range_scan."""
    def __init__(self):
        self.root: ARTNode | None = None
        self.comparisons = 0
        self.node_count = 0

    @staticmethod
    def _encode(key: int) -> bytes:
        if not isinstance(key, int) or key < 0 or key >= (1 << 64):
            raise ValueError(f"ART uint64 key out of range [0, 2^64-1]: {key}")
        return key.to_bytes(8, "big", signed=False)

    def insert(self, key: int, val: int) -> None:
        kb = self._encode(key)
        if self.root is None:
            self.root = ARTNode(prefix=kb, is_leaf=True, key=key, val=val)
            self.node_count = 1
            return
        self.root = self._insert(self.root, kb, 0, key, val)

    def _insert(self, node: ARTNode, kb: bytes, depth: int, key: int, val: int) -> ARTNode:
        rem = kb[depth:]
        cpl = 0
        lim = min(len(node.prefix), len(rem))
        while cpl < lim:
            self.comparisons += 1
            if node.prefix[cpl] != rem[cpl]:
                break
            cpl += 1
        if node.is_leaf:
            if cpl == len(node.prefix) and cpl == len(rem):
                node.val = val
                return node
            split = ARTNode(prefix=node.prefix[:cpl], is_leaf=False)
            self.node_count += 1
            old_b, new_b = node.prefix[cpl], rem[cpl]
            node.prefix = node.prefix[cpl + 1:]
            new_leaf = ARTNode(prefix=rem[cpl + 1:], is_leaf=True, key=key, val=val)
            self.node_count += 1
            split.children[old_b] = node
            split.children[new_b] = new_leaf
            return split
        if cpl < len(node.prefix):
            split = ARTNode(prefix=node.prefix[:cpl], is_leaf=False)
            self.node_count += 1
            old_b, new_b = node.prefix[cpl], rem[cpl]
            node.prefix = node.prefix[cpl + 1:]
            new_leaf = ARTNode(prefix=rem[cpl + 1:], is_leaf=True, key=key, val=val)
            self.node_count += 1
            split.children[old_b] = node
            split.children[new_b] = new_leaf
            return split
        next_depth = depth + cpl
        b = kb[next_depth]
        self.comparisons += 1
        if b in node.children:
            node.children[b] = self._insert(node.children[b], kb, next_depth + 1, key, val)
        else:
            node.children[b] = ARTNode(prefix=kb[next_depth + 1:], is_leaf=True, key=key, val=val)
            self.node_count += 1
        return node

    def get(self, key: int) -> int | None:
        if key < 0 or key >= (1 << 64):
            return None
        kb = self._encode(key)
        node = self.root
        depth = 0
        while node is not None:
            rem = kb[depth:]
            self.comparisons += max(1, len(node.prefix))
            if not rem.startswith(node.prefix):
                return None
            if node.is_leaf:
                return node.val if len(rem) == len(node.prefix) else None
            depth += len(node.prefix)
            b = kb[depth]
            self.comparisons += 1
            node = node.children.get(b)
            depth += 1
        return None

    def range_scan(self, lo: int, hi: int) -> list[tuple[int, int]]:
        if self.root is None or lo > hi:
            return []
        lo_b = self._encode(max(0, lo))
        hi_b = self._encode(min((1 << 64) - 1, hi))
        out: list[tuple[int, int]] = []

        def dfs(node: ARTNode, depth: int, tight_lo: bool, tight_hi: bool):
            p = node.prefix
            if node.is_leaf:
                self.comparisons += 1
                if lo <= node.key <= hi:
                    out.append((node.key, node.val))
                return
            if tight_lo and p < lo_b[depth:depth + len(p)]:
                return
            if tight_hi and p > hi_b[depth:depth + len(p)]:
                return
            new_tlo = tight_lo and (p == lo_b[depth:depth + len(p)])
            new_thi = tight_hi and (p == hi_b[depth:depth + len(p)])
            nd = depth + len(p)
            lo_byte = lo_b[nd] if new_tlo else 0
            hi_byte = hi_b[nd] if new_thi else 255
            for b in sorted(node.children.keys()):
                if b < lo_byte:
                    continue
                if b > hi_byte:
                    break
                self.comparisons += 1
                dfs(node.children[b], nd + 1, new_tlo and (b == lo_byte), new_thi and (b == hi_byte))

        dfs(self.root, 0, True, True)
        return out

    def estimated_bytes(self) -> int:
        if self.root is None:
            return 0
        total = 0
        stack = [self.root]
        while stack:
            n = stack.pop()
            total += n.tier_bytes()
            stack.extend(n.children.values())
        return total
