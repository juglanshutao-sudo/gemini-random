import bisect
import json
import os
from pathlib import Path
from typing import Any, List, Optional, Tuple


class BPlusNode:
    def __init__(self, is_leaf: bool = True):
        self.is_leaf = is_leaf
        self.keys: List[Any] = []
        self.values: List[Any] = []       # leaf only
        self.children: List["BPlusNode"] = []  # internal only
        self.next_leaf: Optional["BPlusNode"] = None


class PagedBPlusTree:
    """Order-m B+Tree with linked-leaf range scans and atomic JSON-page persistence."""

    def __init__(self, order: int = 4, db_path: Optional[str] = None):
        if order < 3:
            raise ValueError("B+Tree order must be >= 3")
        self.order = int(order)
        self.max_keys = self.order - 1
        self.root = BPlusNode(is_leaf=True)
        self.db_path = Path(db_path) if db_path else None
        if self.db_path and self.db_path.exists():
            self._load()

    def _find_leaf(self, key: Any) -> BPlusNode:
        node = self.root
        while not node.is_leaf:
            idx = bisect.bisect_right(node.keys, key)
            node = node.children[idx]
        return node

    def get(self, key: Any) -> Optional[Any]:
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            return leaf.values[idx]
        return None

    def put(self, key: Any, value: Any) -> None:
        split = self._insert(self.root, key, value)
        if split is not None:
            sep_key, right_node = split
            new_root = BPlusNode(is_leaf=False)
            new_root.keys = [sep_key]
            new_root.children = [self.root, right_node]
            self.root = new_root

    def _insert(self, node: BPlusNode, key: Any, value: Any) -> Optional[Tuple[Any, BPlusNode]]:
        if node.is_leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.values[idx] = value
                return None
            node.keys.insert(idx, key)
            node.values.insert(idx, value)
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                right = BPlusNode(is_leaf=True)
                right.keys = node.keys[mid:]
                right.values = node.values[mid:]
                node.keys = node.keys[:mid]
                node.values = node.values[:mid]
                right.next_leaf = node.next_leaf
                node.next_leaf = right
                return (right.keys[0], right)
            return None

        idx = bisect.bisect_right(node.keys, key)
        split = self._insert(node.children[idx], key, value)
        if split is not None:
            sep_key, right_child = split
            node.keys.insert(idx, sep_key)
            node.children.insert(idx + 1, right_child)
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                up_key = node.keys[mid]
                right = BPlusNode(is_leaf=False)
                right.keys = node.keys[mid + 1:]
                right.children = node.children[mid + 1:]
                node.keys = node.keys[:mid]
                node.children = node.children[:mid + 1]
                return (up_key, right)
        return None

    def delete(self, key: Any) -> bool:
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            del leaf.keys[idx]
            del leaf.values[idx]
            return True
        return False

    def range_scan(self, low: Any, high: Any) -> List[Tuple[Any, Any]]:
        out: List[Tuple[Any, Any]] = []
        leaf = self._find_leaf(low)
        while leaf is not None:
            for k, v in zip(leaf.keys, leaf.values):
                if k > high:
                    return out
                if k >= low:
                    out.append((k, v))
            leaf = leaf.next_leaf
        return out

    def flush(self) -> None:
        if not self.db_path:
            return
        items = []
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        while node is not None:
            items.extend(zip(node.keys, node.values))
            node = node.next_leaf
        tmp = self.db_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"order": self.order, "items": items}), encoding="utf-8")
        os.replace(tmp, self.db_path)

    def _load(self) -> None:
        data = json.loads(self.db_path.read_text(encoding="utf-8"))
        for k, v in data.get("items", []):
            self.put(k, v)
