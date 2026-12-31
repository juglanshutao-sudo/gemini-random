import bisect
import json
import os
import tempfile
from pathlib import Path
from typing import Any, List, Optional, Tuple


class BPlusNode:
    def __init__(self, is_leaf: bool = False):
        self.is_leaf = is_leaf
        self.keys: List[Any] = []
        self.values: List[Any] = []
        self.children: List["BPlusNode"] = []
        self.next: Optional["BPlusNode"] = None


def _encode_key(k: Any) -> List[Any]:
    if isinstance(k, bool):
        return ["bool", k]
    if isinstance(k, int):
        return ["int", k]
    if isinstance(k, float):
        return ["float", k]
    return ["str", str(k)]


def _decode_key(pair: List[Any]) -> Any:
    t, v = pair
    if t == "int":
        return int(v)
    if t == "float":
        return float(v)
    if t == "bool":
        return bool(v)
    return str(v)


class PagedBPlusTree:
    """V2 fix (R5 #16-18): leaf merge/rebalance on delete, real WAL replay, persisted order, fsync atomic flush."""

    def __init__(self, order: int = 4, db_path: Optional[Path] = None):
        if order < 3:
            raise ValueError("order must be >= 3")
        self.order = order
        self.min_leaf_keys = max(1, (order - 1) // 2)
        self.root = BPlusNode(is_leaf=True)
        self.db_path = Path(db_path) if db_path else None
        self.wal_path = self.db_path.with_suffix(".wal") if self.db_path else None
        if self.db_path and (self.db_path.exists() or (self.wal_path and self.wal_path.exists())):
            self._load()

    def _append_wal(self, op: str, key: Any, value: Any = None) -> None:
        if not self.wal_path:
            return
        self.wal_path.parent.mkdir(parents=True, exist_ok=True)
        rec = {"op": op, "key": _encode_key(key), "value": value}
        with open(self.wal_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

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

    def put(self, key: Any, value: Any, _log: bool = True) -> None:
        if _log:
            self._append_wal("put", key, value)
        res = self._insert(self.root, key, value)
        if res is not None:
            sep, right = res
            new_root = BPlusNode(is_leaf=False)
            new_root.keys = [sep]
            new_root.children = [self.root, right]
            self.root = new_root

    def _insert(self, node: BPlusNode, key: Any, value: Any) -> Optional[Tuple[Any, BPlusNode]]:
        if node.is_leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.values[idx] = value
                return None
            node.keys.insert(idx, key)
            node.values.insert(idx, value)
            if len(node.keys) >= self.order:
                mid = len(node.keys) // 2
                right = BPlusNode(is_leaf=True)
                right.keys = node.keys[mid:]
                right.values = node.values[mid:]
                node.keys = node.keys[:mid]
                node.values = node.values[:mid]
                right.next = node.next
                node.next = right
                return (right.keys[0], right)
            return None

        idx = bisect.bisect_right(node.keys, key)
        res = self._insert(node.children[idx], key, value)
        if res is not None:
            sep, right = res
            node.keys.insert(idx, sep)
            node.children.insert(idx + 1, right)
            if len(node.keys) >= self.order:
                mid = len(node.keys) // 2
                up_key = node.keys[mid]
                rnode = BPlusNode(is_leaf=False)
                rnode.keys = node.keys[mid + 1:]
                rnode.children = node.children[mid + 1:]
                node.keys = node.keys[:mid]
                node.children = node.children[:mid + 1]
                return (up_key, rnode)
        return None

    def delete(self, key: Any, _log: bool = True) -> bool:
        """Delete key and rebalance/merge underflowed leaves & collapse redundant root."""
        path: List[Tuple[BPlusNode, int]] = []
        node = self.root
        while not node.is_leaf:
            idx = bisect.bisect_right(node.keys, key)
            path.append((node, idx))
            node = node.children[idx]
        idx = bisect.bisect_left(node.keys, key)
        if idx >= len(node.keys) or node.keys[idx] != key:
            return False
        if _log:
            self._append_wal("del", key)
        node.keys.pop(idx)
        node.values.pop(idx)

        # Rebalance leaf if underflowed and not root (keeping uniform B+Tree height)
        if path and len(node.keys) < self.min_leaf_keys:
            parent, cidx = path[-1]
            # Try borrow from right leaf sibling
            if cidx + 1 < len(parent.children) and len(parent.children[cidx + 1].keys) > self.min_leaf_keys:
                rsib = parent.children[cidx + 1]
                node.keys.append(rsib.keys.pop(0))
                node.values.append(rsib.values.pop(0))
                parent.keys[cidx] = rsib.keys[0]
            # Try borrow from left leaf sibling
            elif cidx - 1 >= 0 and len(parent.children[cidx - 1].keys) > self.min_leaf_keys:
                lsib = parent.children[cidx - 1]
                node.keys.insert(0, lsib.keys.pop())
                node.values.insert(0, lsib.values.pop())
                parent.keys[cidx - 1] = node.keys[0]
            # Merge with right leaf sibling
            elif cidx + 1 < len(parent.children):
                rsib = parent.children[cidx + 1]
                node.keys.extend(rsib.keys)
                node.values.extend(rsib.values)
                node.next = rsib.next
                parent.children.pop(cidx + 1)
                parent.keys.pop(cidx)
            # Merge into left leaf sibling
            elif cidx - 1 >= 0:
                lsib = parent.children[cidx - 1]
                lsib.keys.extend(node.keys)
                lsib.values.extend(node.values)
                lsib.next = node.next
                parent.children.pop(cidx)
                parent.keys.pop(cidx - 1)

            # Rebalance internal nodes bottom-up to preserve uniform height
            for p_idx in range(len(path) - 1, 0, -1):
                cur_p, _ = path[p_idx]
                if len(cur_p.children) >= 2:
                    break
                gp, g_cidx = path[p_idx - 1]
                if g_cidx + 1 < len(gp.children):
                    rsib = gp.children[g_cidx + 1]
                    if len(rsib.children) > 2:
                        cur_p.keys.append(gp.keys[g_cidx])
                        gp.keys[g_cidx] = rsib.keys.pop(0)
                        cur_p.children.append(rsib.children.pop(0))
                    else:
                        cur_p.keys.append(gp.keys.pop(g_cidx))
                        cur_p.keys.extend(rsib.keys)
                        cur_p.children.extend(rsib.children)
                        gp.children.pop(g_cidx + 1)
                elif g_cidx - 1 >= 0:
                    lsib = gp.children[g_cidx - 1]
                    if len(lsib.children) > 2:
                        cur_p.keys.insert(0, gp.keys[g_cidx - 1])
                        gp.keys[g_cidx - 1] = lsib.keys.pop()
                        cur_p.children.insert(0, lsib.children.pop())
                    else:
                        lsib.keys.append(gp.keys.pop(g_cidx - 1))
                        lsib.keys.extend(cur_p.keys)
                        lsib.children.extend(cur_p.children)
                        gp.children.pop(g_cidx)

        while not self.root.is_leaf and len(self.root.children) == 1:
            self.root = self.root.children[0]
        return True

    def count_empty_leaves(self) -> int:
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        empty = 0
        while node is not None:
            if not node.keys:
                empty += 1
            node = node.next
        return empty

    def range_query(self, low: Any, high: Any) -> List[Tuple[Any, Any]]:
        leaf = self._find_leaf(low)
        out: List[Tuple[Any, Any]] = []
        while leaf is not None:
            for k, v in zip(leaf.keys, leaf.values):
                if k < low:
                    continue
                if k > high:
                    return out
                out.append((k, v))
            leaf = leaf.next
        return out

    def items(self) -> List[Tuple[Any, Any]]:
        node = self.root
        while not node.is_leaf:
            node = node.children[0]
        out: List[Tuple[Any, Any]] = []
        while node is not None:
            out.extend(zip(node.keys, node.values))
            node = node.next
        return out

    def flush(self) -> None:
        if not self.db_path:
            return
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"order": self.order, "items": [[_encode_key(k), v] for k, v in self.items()]}
        fd, tmp_name = tempfile.mkstemp(dir=str(self.db_path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_name, self.db_path)
        finally:
            if os.path.exists(tmp_name):
                os.remove(tmp_name)
        if self.wal_path and self.wal_path.exists():
            self.wal_path.unlink()

    def _load(self) -> None:
        if self.db_path and self.db_path.exists():
            data = json.loads(self.db_path.read_text(encoding="utf-8"))
            self.order = int(data.get("order", self.order))
            self.min_leaf_keys = max(1, (self.order - 1) // 2)
            self.root = BPlusNode(is_leaf=True)
            for ek, v in data.get("items", []):
                self.put(_decode_key(ek), v, _log=False)
        if self.wal_path and self.wal_path.exists():
            for line in self.wal_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                k = _decode_key(rec["key"])
                if rec["op"] == "put":
                    self.put(k, rec["value"], _log=False)
                elif rec["op"] == "del":
                    self.delete(k, _log=False)
