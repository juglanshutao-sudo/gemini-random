#!/usr/bin/env python3
"""Consistent Hash Ring with Virtual Nodes & Bounded Load (Batch 3 P16 - Category G)
Implements Karger et al. (1997) consistent hashing with SHA-256 virtual nodes and
Mirrokni et al. (2018) bounded-load fallback to cap max server load <= ceil((1+eps)*avg).
"""
from __future__ import annotations

import bisect
import hashlib
import math
from typing import Dict, List, Tuple


class ConsistentHashRing:
    def __init__(self, vnodes: int = 128) -> None:
        self.vnodes = vnodes
        self.ring: List[Tuple[int, str]] = []
        self.keys_sorted: List[int] = []
        self.nodes: set[str] = set()

    @staticmethod
    def _hash(key: str) -> int:
        return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)

    def add_node(self, node: str) -> None:
        if node in self.nodes:
            return
        self.nodes.add(node)
        for i in range(self.vnodes):
            h = self._hash(f"{node}#vn{i}")
            entry = (h, node)
            idx = bisect.bisect_left(self.ring, entry)
            self.ring.insert(idx, entry)
            self.keys_sorted.insert(idx, h)

    def remove_node(self, node: str) -> None:
        if node not in self.nodes:
            return
        self.nodes.remove(node)
        self.ring = [(h, n) for h, n in self.ring if n != node]
        self.keys_sorted = [h for h, _ in self.ring]

    def get_node(self, key: str) -> str:
        if not self.ring:
            raise ValueError("Hash ring is empty")
        h = self._hash(key)
        idx = bisect.bisect_left(self.keys_sorted, h)
        if idx == len(self.ring):
            idx = 0
        return self.ring[idx][1]

    def assign_bounded_load_stream(self, keys: List[str], epsilon: float = 0.25) -> List[Tuple[str, str]]:
        """Assigns an arbitrary request stream (including duplicate/skewed hot keys) with bounded load."""
        if not self.nodes:
            raise ValueError("Hash ring is empty")
        if epsilon < 0:
            raise ValueError("epsilon must be non-negative")
        if not keys:
            return []
        cap = math.ceil(round((1.0 + epsilon) * len(keys) / len(self.nodes), 9))
        loads: Dict[str, int] = {n: 0 for n in self.nodes}
        assignments: List[Tuple[str, str]] = []
        n_ring = len(self.ring)
        for k in keys:
            h = self._hash(k)
            idx = bisect.bisect_left(self.keys_sorted, h) % n_ring
            chosen = None
            seen: set[str] = set()
            for step in range(n_ring):
                cand = self.ring[(idx + step) % n_ring][1]
                if cand in seen:
                    continue
                seen.add(cand)
                if loads[cand] < cap:
                    chosen = cand
                    break
                if len(seen) == len(self.nodes):
                    break
            if chosen is None:
                chosen = min(loads, key=loads.get)
            loads[chosen] += 1
            assignments.append((k, chosen))
        return assignments

    def assign_bounded_load(self, keys: List[str], epsilon: float = 0.25) -> Dict[str, str]:
        """Assigns unique keys with bounded load (for duplicate/skewed streams, use assign_bounded_load_stream)."""
        return dict(self.assign_bounded_load_stream(keys, epsilon=epsilon))
