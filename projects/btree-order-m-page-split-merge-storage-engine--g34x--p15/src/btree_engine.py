"""Order-m B-Tree storage engine with strict invariants, None-value delete & CRC WAL checkpointing (V2)."""
from __future__ import annotations
import argparse
import json
import os
import tempfile
import zlib
from typing import Any, List, Optional, Tuple

_MISSING = object()


class BTreeNode:
    def __init__(self, leaf: bool = True):
        self.leaf = leaf
        self.keys: List[Any] = []
        self.values: List[Any] = []
        self.children: List["BTreeNode"] = []


class BTreeEngine:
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
        payload = json.dumps({"op": op, "k": key, "v": value}, separators=(",", ":"))
        crc = zlib.crc32(payload.encode("utf-8")) & 0xFFFFFFFF
        with open(self.wal_path, "a", encoding="utf-8") as f:
            f.write(f"{crc:08x}|{payload}\n")
            f.flush()
            os.fsync(f.fileno())

    def _replay_wal(self) -> None:
        saved = self.wal_path
        self.wal_path = None
        try:
            with open(saved, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or "|" not in line:
                        continue  # Gracefully skip torn/truncated tail
                    crc_hex, payload = line.split("|", 1)
                    try:
                        expected_crc = int(crc_hex, 16)
                        actual_crc = zlib.crc32(payload.encode("utf-8")) & 0xFFFFFFFF
                        if expected_crc != actual_crc:
                            continue
                        rec = json.loads(payload)
                    except Exception:
                        continue
                    if rec.get("op") == "PUT":
                        self.put(rec["k"], rec["v"])
                    elif rec.get("op") == "DEL":
                        self.delete(rec["k"])
        finally:
            self.wal_path = saved

    def checkpoint(self) -> None:
        """Atomically compact the WAL to only live key-value pairs via temp file + os.replace."""
        if not self.wal_path:
            return
        entries = self.items()
        d = os.path.dirname(os.path.abspath(self.wal_path))
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".wal_ckpt_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                for k, v in entries:
                    payload = json.dumps({"op": "PUT", "k": k, "v": v}, separators=(",", ":"))
                    crc = zlib.crc32(payload.encode("utf-8")) & 0xFFFFFFFF
                    f.write(f"{crc:08x}|{payload}\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.wal_path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _lookup(self, key: Any) -> Any:
        node = self.root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and node.keys[i] == key:
                return node.values[i]
            if node.leaf:
                return _MISSING
            node = node.children[i]

    def get(self, key: Any, default: Any = None) -> Any:
        val = self._lookup(key)
        return default if val is _MISSING else val

    def contains(self, key: Any) -> bool:
        return self._lookup(key) is not _MISSING

    def put(self, key: Any, value: Any) -> None:
        # Update in-place first (also validates key comparability before WAL write)
        node = self.root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and node.keys[i] == key:
                node.values[i] = value
                self._log_wal("PUT", key, value)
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
        self._log_wal("PUT", key, value)

    def _split_child(self, parent: BTreeNode, idx: int) -> None:
        t = self.t
        y = parent.children[idx]
        z = BTreeNode(leaf=y.leaf)
        mid_k, mid_v = y.keys[t - 1], y.values[t - 1]
        z.keys, z.values = y.keys[t:], y.values[t:]
        y.keys, y.values = y.keys[:t - 1], y.values[:t - 1]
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
        if not self.contains(key):
            return False
        self._delete_from_node(self.root, key)
        if not self.root.leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]
        self._log_wal("DEL", key)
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
            child, sib = node.children[idx], node.children[idx - 1]
            child.keys.insert(0, node.keys[idx - 1])
            child.values.insert(0, node.values[idx - 1])
            if not child.leaf:
                child.children.insert(0, sib.children.pop())
            node.keys[idx - 1], node.values[idx - 1] = sib.keys.pop(), sib.values.pop()
        elif idx < len(node.keys) and len(node.children[idx + 1].keys) >= self.t:
            child, sib = node.children[idx], node.children[idx + 1]
            child.keys.append(node.keys[idx])
            child.values.append(node.values[idx])
            if not child.leaf:
                child.children.append(sib.children.pop(0))
            node.keys[idx], node.values[idx] = sib.keys.pop(0), sib.values.pop(0)
        else:
            self._merge(node, idx if idx < len(node.keys) else idx - 1)

    def _merge(self, node: BTreeNode, idx: int) -> None:
        child = node.children[idx]
        sib = node.children.pop(idx + 1)
        child.keys.append(node.keys.pop(idx))
        child.values.append(node.values.pop(idx))
        child.keys.extend(sib.keys)
        child.values.extend(sib.values)
        if not child.leaf:
            child.children.extend(sib.children)

    def items(self) -> List[Tuple[Any, Any]]:
        out: List[Tuple[Any, Any]] = []
        def _walk(n: BTreeNode):
            for i, k in enumerate(n.keys):
                if not n.leaf:
                    _walk(n.children[i])
                out.append((k, n.values[i]))
            if not n.leaf:
                _walk(n.children[len(n.keys)])
        _walk(self.root)
        return out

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
        """Verify strict B-Tree invariants (strict uniqueness, recursive (low, high) subtree bounds, uniform leaf depth)."""
        leaf_depths = set()
        def _check(n: BTreeNode, depth: int, is_root: bool, low: Any, high: Any):
            assert len(n.keys) == len(n.values)
            assert len(n.keys) <= 2 * self.t - 1, "Node overflow"
            if not is_root:
                assert len(n.keys) >= self.t - 1, "Node underflow"
            for j in range(len(n.keys) - 1):
                assert n.keys[j] < n.keys[j + 1], f"Keys not strictly sorted / duplicate: {n.keys}"
            for k in n.keys:
                if low is not None:
                    assert k > low, f"Key {k} violates lower bound {low}"
                if high is not None:
                    assert k < high, f"Key {k} violates upper bound {high}"
            if n.leaf:
                leaf_depths.add(depth)
            else:
                assert len(n.children) == len(n.keys) + 1
                for i, ch in enumerate(n.children):
                    ch_low = n.keys[i - 1] if i > 0 else low
                    ch_high = n.keys[i] if i < len(n.keys) else high
                    _check(ch, depth + 1, False, ch_low, ch_high)
        _check(self.root, 1, True, None, None)
        assert len(leaf_depths) == 1, f"Unbalanced leaves: {leaf_depths}"
        return next(iter(leaf_depths))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Order-m B-Tree Engine Demo")
    ap.add_argument("--degree", type=int, default=3)
    ap.add_argument("--keys", type=int, default=50)
    args = ap.parse_args()
    bt = BTreeEngine(min_degree=args.degree)
    for k in range(args.keys):
        bt.put(k, k * 2)
    h = bt.verify_invariants()
    print(json.dumps({"degree": args.degree, "keys": args.keys, "height": h}))
