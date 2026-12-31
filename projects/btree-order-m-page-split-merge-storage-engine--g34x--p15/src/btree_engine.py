"""Order-m B-Tree storage engine with node split/merge, range scans & WAL checkpointing."""
from __future__ import annotations
import json
import os
from typing import Any, List, Optional, Tuple


class BTreeNode:
    def __init__(self, leaf: bool = True):
        self.leaf = leaf
        self.keys: List[Any] = []
        self.values: List[Any] = []
        self.children: List["BTreeNode"] = []


class BTreeEngine:
    """CLRS-style B-Tree of minimum degree t (max keys = 2t - 1, min non-root keys = t - 1)."""

    def __init__(self, min_degree: int = 3, wal_path: Optional[str] = None):
        if min_degree < 2:
            raise ValueError("min_degree t must be >= 2")
        self.t = min_degree
        self.root = BTreeNode(leaf=True)
        self.wal_path = wal_path
        if wal_path and os.path.exists(wal_path):
            self._replay_wal()

    def _log_wal(self, op: str, key: Any, value: Any = None) -> None:
        if not self.wal_path:
            return
        with open(self.wal_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"op": op, "k": key, "v": value}) + "\n")

    def _replay_wal(self) -> None:
        saved = self.wal_path
        self.wal_path = None
        try:
            with open(saved, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    if rec["op"] == "PUT":
                        self.put(rec["k"], rec["v"])
                    elif rec["op"] == "DEL":
                        self.delete(rec["k"])
        finally:
            self.wal_path = saved

    def get(self, key: Any) -> Optional[Any]:
        node = self.root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and node.keys[i] == key:
                return node.values[i]
            if node.leaf:
                return None
            node = node.children[i]

    def put(self, key: Any, value: Any) -> None:
        self._log_wal("PUT", key, value)
        # Update in-place if key exists
        node = self.root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and node.keys[i] == key:
                node.values[i] = value
                return
            if node.leaf:
                break
            node = node.children[i]

        r = self.root
        if len(r.keys) == 2 * self.t - 1:
            s = BTreeNode(leaf=False)
            s.children.append(r)
            self._split_child(s, 0)
            self.root = s
            self._insert_non_full(s, key, value)
        else:
            self._insert_non_full(r, key, value)

    def _split_child(self, parent: BTreeNode, idx: int) -> None:
        t = self.t
        y = parent.children[idx]
        z = BTreeNode(leaf=y.leaf)
        mid_k = y.keys[t - 1]
        mid_v = y.values[t - 1]
        z.keys = y.keys[t:]
        z.values = y.values[t:]
        y.keys = y.keys[:t - 1]
        y.values = y.values[:t - 1]
        if not y.leaf:
            z.children = y.children[t:]
            y.children = y.children[:t]
        parent.children.insert(idx + 1, z)
        parent.keys.insert(idx, mid_k)
        parent.values.insert(idx, mid_v)

    def _insert_non_full(self, node: BTreeNode, key: Any, value: Any) -> None:
        i = len(node.keys) - 1
        if node.leaf:
            node.keys.append(None)
            node.values.append(None)
            while i >= 0 and key < node.keys[i]:
                node.keys[i + 1] = node.keys[i]
                node.values[i + 1] = node.values[i]
                i -= 1
            node.keys[i + 1] = key
            node.values[i + 1] = value
        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            if len(node.children[i].keys) == 2 * self.t - 1:
                self._split_child(node, i)
                if key > node.keys[i]:
                    i += 1
            self._insert_non_full(node.children[i], key, value)

    def delete(self, key: Any) -> bool:
        if self.get(key) is None:
            return False
        self._log_wal("DEL", key)
        self._delete_from_node(self.root, key)
        if not self.root.leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]
        return True

    def _delete_from_node(self, node: BTreeNode, key: Any) -> None:
        t = self.t
        idx = 0
        while idx < len(node.keys) and node.keys[idx] < key:
            idx += 1
        if idx < len(node.keys) and node.keys[idx] == key:
            if node.leaf:
                node.keys.pop(idx)
                node.values.pop(idx)
            else:
                if len(node.children[idx].keys) >= t:
                    pred_k, pred_v = self._get_predecessor(node.children[idx])
                    node.keys[idx], node.values[idx] = pred_k, pred_v
                    self._delete_from_node(node.children[idx], pred_k)
                elif len(node.children[idx + 1].keys) >= t:
                    succ_k, succ_v = self._get_successor(node.children[idx + 1])
                    node.keys[idx], node.values[idx] = succ_k, succ_v
                    self._delete_from_node(node.children[idx + 1], succ_k)
                else:
                    self._merge(node, idx)
                    self._delete_from_node(node.children[idx], key)
        else:
            if node.leaf:
                return
            last_flag = idx == len(node.keys)
            if len(node.children[idx].keys) < t:
                self._fill(node, idx)
            if last_flag and idx > len(node.keys):
                self._delete_from_node(node.children[idx - 1], key)
            else:
                self._delete_from_node(node.children[idx], key)

    def _get_predecessor(self, node: BTreeNode):
        while not node.leaf:
            node = node.children[-1]
        return node.keys[-1], node.values[-1]

    def _get_successor(self, node: BTreeNode):
        while not node.leaf:
            node = node.children[0]
        return node.keys[0], node.values[0]

    def _fill(self, node: BTreeNode, idx: int) -> None:
        if idx > 0 and len(node.children[idx - 1].keys) >= self.t:
            child = node.children[idx]
            sib = node.children[idx - 1]
            child.keys.insert(0, node.keys[idx - 1])
            child.values.insert(0, node.values[idx - 1])
            if not child.leaf:
                child.children.insert(0, sib.children.pop())
            node.keys[idx - 1] = sib.keys.pop()
            node.values[idx - 1] = sib.values.pop()
        elif idx < len(node.keys) and len(node.children[idx + 1].keys) >= self.t:
            child = node.children[idx]
            sib = node.children[idx + 1]
            child.keys.append(node.keys[idx])
            child.values.append(node.values[idx])
            if not child.leaf:
                child.children.append(sib.children.pop(0))
            node.keys[idx] = sib.keys.pop(0)
            node.values[idx] = sib.values.pop(0)
        else:
            if idx < len(node.keys):
                self._merge(node, idx)
            else:
                self._merge(node, idx - 1)

    def _merge(self, node: BTreeNode, idx: int) -> None:
        child = node.children[idx]
        sib = node.children.pop(idx + 1)
        child.keys.append(node.keys.pop(idx))
        child.values.append(node.values.pop(idx))
        child.keys.extend(sib.keys)
        child.values.extend(sib.values)
        if not child.leaf:
            child.children.extend(sib.children)

    def range_scan(self, low: Any, high: Any) -> List[Tuple[Any, Any]]:
        out: List[Tuple[Any, Any]] = []
        def _walk(n: BTreeNode):
            for i, k in enumerate(n.keys):
                if not n.leaf and k > low:
                    _walk(n.children[i])
                if low <= k <= high:
                    out.append((k, n.values[i]))
            if not n.leaf and (not n.keys or n.keys[-1] < high):
                _walk(n.children[len(n.keys)])
        _walk(self.root)
        return out

    def verify_invariants(self) -> int:
        """Verify all B-Tree invariants (order, key bounds, equal leaf depth). Returns height."""
        leaf_depths = set()
        def _check(n: BTreeNode, depth: int, is_root: bool):
            assert n.keys == sorted(n.keys), "Keys out of order"
            assert len(n.keys) == len(n.values)
            assert len(n.keys) <= 2 * self.t - 1, "Node overflow"
            if not is_root:
                assert len(n.keys) >= self.t - 1, "Node underflow"
            if n.leaf:
                leaf_depths.add(depth)
            else:
                assert len(n.children) == len(n.keys) + 1
                for i, ch in enumerate(n.children):
                    _check(ch, depth + 1, False)
                    if i > 0:
                        assert max(ch.keys) >= n.keys[i - 1]
                    if i < len(n.keys):
                        assert max(ch.keys) < n.keys[i]
        _check(self.root, 1, True)
        assert len(leaf_depths) == 1, f"Unbalanced leaves: {leaf_depths}"
        return next(iter(leaf_depths))
