import hashlib
import math
import struct


class WeightedHRWRouter:
    """Weighted Highest-Random-Weight (Rendezvous) consistent hashing router."""

    def __init__(self, nodes: dict[str, float] | None = None):
        self._nodes: dict[str, float] = {}
        if nodes:
            for k, w in nodes.items():
                self.add_node(k, w)

    def add_node(self, node_id: str, weight: float = 1.0) -> None:
        if not isinstance(node_id, str) or not node_id:
            raise ValueError("node_id must be a non-empty string")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight <= 0.0:
            raise ValueError("weight must be a finite positive number")
        self._nodes[node_id] = float(weight)

    def remove_node(self, node_id: str) -> None:
        if node_id not in self._nodes:
            raise KeyError(f"Unknown node: {node_id}")
        del self._nodes[node_id]

    @staticmethod
    def _score(key: str, node_id: str, weight: float) -> float:
        payload = node_id.encode("utf-8") + b"\x00" + key.encode("utf-8")
        digest = hashlib.blake2b(payload, digest_size=8).digest()
        # 53-bit strictly-open uniform u in (0, 1): prevents u == 0.0 and u == 1.0 (ZeroDivisionError)
        val53 = struct.unpack(">Q", digest)[0] >> 11
        u = (val53 + 0.5) / float(1 << 53)
        return -weight / math.log(u)

    def route(self, key: str, k: int = 1) -> list[str]:
        if not self._nodes:
            raise ValueError("Router has no nodes")
        if isinstance(k, bool) or not isinstance(k, int) or k < 1:
            raise ValueError("k must be an integer >= 1")
        scored = [(self._score(key, nid, w), nid) for nid, w in self._nodes.items()]
        scored.sort(key=lambda t: (-t[0], t[1]))
        return [nid for _, nid in scored[: min(k, len(scored))]]
