import bisect, hashlib, math
from collections import defaultdict
from typing import Dict, List, Optional, Tuple


def hash64(key: str) -> int:
    return int.from_bytes(hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest(), "big")


class ConsistentHashRing:
    """Consistent Hashing with Virtual Nodes & Mirrokni-Thorup-Zadimoghaddam (2016) Bounded Loads."""

    def __init__(self, vnodes_per_node: int = 128, load_factor: float = 1.25):
        if vnodes_per_node < 1:
            raise ValueError("vnodes_per_node must be >= 1")
        if load_factor < 1.0:
            raise ValueError("load_factor must be >= 1.0")
        self.vnodes_per_node = vnodes_per_node
        self.load_factor = load_factor
        self._ring_hashes: List[int] = []
        self._hash_to_node: Dict[int, str] = {}
        self._nodes: Dict[str, int] = {}  # node -> weight
        self._loads: Dict[str, int] = defaultdict(int)
        self._total_load: int = 0

    def add_node(self, node: str, weight: int = 1) -> None:
        if node in self._nodes:
            return
        if weight < 1:
            raise ValueError("weight must be >= 1")
        self._nodes[node] = int(weight)
        self._loads.setdefault(node, 0)
        total_vnodes = self.vnodes_per_node * self._nodes[node]
        for i in range(total_vnodes):
            h = hash64(f"{node}#vn{i}")
            while h in self._hash_to_node:
                h = (h + 1) & ((1 << 64) - 1)
            self._hash_to_node[h] = node
            bisect.insort(self._ring_hashes, h)

    def remove_node(self, node: str) -> None:
        if node not in self._nodes:
            return
        del self._nodes[node]
        self._total_load -= self._loads.pop(node, 0)
        kept_hashes = []
        for h in self._ring_hashes:
            if self._hash_to_node[h] == node:
                del self._hash_to_node[h]
            else:
                kept_hashes.append(h)
        self._ring_hashes = kept_hashes

    def capacity_bound(self) -> int:
        n = len(self._nodes)
        if n == 0:
            return 0
        avg = (self._total_load + 1) / n
        return int(math.ceil(self.load_factor * avg))

    def capacity_bound_for(self, node: str) -> int:
        total_w = sum(self._nodes.values())
        if total_w == 0:
            return 0
        share = (self._total_load + 1) * (self._nodes[node] / total_w)
        return int(math.ceil(self.load_factor * share))

    def get_node(self, key: str, bounded: bool = False) -> Optional[str]:
        if not self._ring_hashes:
            return None
        h = hash64(key)
        idx = bisect.bisect_left(self._ring_hashes, h)
        if idx == len(self._ring_hashes):
            idx = 0
        if not bounded:
            return self._hash_to_node[self._ring_hashes[idx]]

        cap = self.capacity_bound()
        visited = set()
        n_ring = len(self._ring_hashes)
        for step in range(n_ring):
            node = self._hash_to_node[self._ring_hashes[(idx + step) % n_ring]]
            if node in visited:
                continue
            visited.add(node)
            if self._loads[node] < self.capacity_bound_for(node):
                return node
            if len(visited) == len(self._nodes):
                break
        return min(self._nodes, key=lambda n: self._loads[n] / self._nodes[n])

    def assign(self, key: str, bounded: bool = True) -> str:
        node = self.get_node(key, bounded=bounded)
        if node is None:
            raise RuntimeError("No nodes in ring")
        self._loads[node] += 1
        self._total_load += 1
        return node

    def release(self, node: str) -> None:
        if self._loads.get(node, 0) > 0:
            self._loads[node] -= 1
            self._total_load -= 1

    def load_snapshot(self) -> Dict[str, int]:
        return {n: self._loads[n] for n in sorted(self._nodes)}
