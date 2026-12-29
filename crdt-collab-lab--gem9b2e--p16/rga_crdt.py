#!/usr/bin/env python3
"""CRDT Collaborative Text Lab (Batch 2 P16 - Category G)
From-scratch operation-based Replicated Growable Array (RGA) CRDT with Lamport clocks,
total-order tie-breaking, pending-delete tombstones, and causal-dependency buffering
for full Strong Eventual Consistency under arbitrary non-causal network reordering.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

OpID = Tuple[int, str]  # (lamport_ts, replica_id)
HEAD_ID: OpID = (0, "")


@dataclass
class Node:
    op_id: OpID
    char: str
    deleted: bool = False


class RGAReplica:
    def __init__(self, replica_id: str) -> None:
        self.replica_id = replica_id
        self.clock = 0
        self.nodes: List[Node] = [Node(HEAD_ID, "", deleted=True)]
        self.index: Dict[OpID, int] = {HEAD_ID: 0}
        self.seen_ops: Set[OpID] = {HEAD_ID}
        self.pending_deletes: Set[OpID] = set()
        self.pending_inserts: Dict[OpID, List[Dict[str, object]]] = {}

    def _rebuild_index(self) -> None:
        self.index = {n.op_id: i for i, n in enumerate(self.nodes)}

    def visible_nodes(self) -> List[Node]:
        return [n for n in self.nodes if not n.deleted]

    def text(self) -> str:
        return "".join(n.char for n in self.nodes if not n.deleted)

    def local_insert(self, visible_pos: int, char: str) -> Dict[str, object]:
        vis = self.visible_nodes()
        if not vis or visible_pos <= 0:
            after_id = HEAD_ID
        else:
            after_id = vis[min(visible_pos, len(vis)) - 1].op_id
        self.clock += 1
        op_id: OpID = (self.clock, self.replica_id)
        op = {"type": "ins", "op_id": op_id, "after_id": after_id, "char": char}
        self.apply(op)
        return op

    def local_delete(self, visible_pos: int) -> Dict[str, object] | None:
        vis = self.visible_nodes()
        if visible_pos < 0 or visible_pos >= len(vis):
            return None
        target_id = vis[visible_pos].op_id
        self.clock += 1
        op = {"type": "del", "op_id": (self.clock, self.replica_id), "target_id": target_id}
        self.apply(op)
        return op

    def _apply_insert_ready(self, op: Dict[str, object]) -> None:
        op_id: OpID = tuple(op["op_id"])  # type: ignore[arg-type]
        if op_id in self.seen_ops:
            return
        after_id: OpID = tuple(op["after_id"])  # type: ignore[arg-type]
        pos = self.index[after_id] + 1
        while pos < len(self.nodes) and self.nodes[pos].op_id > op_id:
            pos += 1
        is_deleted = op_id in self.pending_deletes
        if is_deleted:
            self.pending_deletes.discard(op_id)
        self.nodes.insert(pos, Node(op_id, str(op["char"]), deleted=is_deleted))
        self.seen_ops.add(op_id)
        self._rebuild_index()

        # Drain any buffered inserts that were waiting on op_id
        waiting = self.pending_inserts.pop(op_id, [])
        for child_op in waiting:
            self._apply_insert_ready(child_op)

    def apply(self, op: Dict[str, object]) -> None:
        op_id: OpID = tuple(op["op_id"])  # type: ignore[arg-type]
        self.clock = max(self.clock, op_id[0])
        if op["type"] == "ins":
            if op_id in self.seen_ops:
                return
            after_id: OpID = tuple(op["after_id"])  # type: ignore[arg-type]
            if after_id not in self.index:
                self.pending_inserts.setdefault(after_id, []).append(op)
                return
            self._apply_insert_ready(op)
        elif op["type"] == "del":
            target_id: OpID = tuple(op["target_id"])  # type: ignore[arg-type]
            if target_id in self.index:
                self.nodes[self.index[target_id]].deleted = True
            else:
                self.pending_deletes.add(target_id)
