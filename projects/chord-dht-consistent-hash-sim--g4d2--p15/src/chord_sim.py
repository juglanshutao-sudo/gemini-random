"""Chord DHT Finger-Table Routing & Bounded-Load Consistent Hashing Simulator."""
from __future__ import annotations
import bisect
import hashlib
import json
import math
import pathlib


def ring_hash(key: str, m_bits: int = 16) -> int:
    h = int(hashlib.sha1(key.encode("utf-8")).hexdigest(), 16)
    return h % (1 << m_bits)


def in_interval(x: int, a: int, b: int, inclusive_right: bool = True) -> bool:
    """Wrap-around-safe modular ring interval check (a, b] or (a, b)."""
    if a < b:
        return (a < x <= b) if inclusive_right else (a < x < b)
    if a > b:
        return (x > a or x <= b) if inclusive_right else (x > a or x < b)
    return inclusive_right


class ChordRing:
    def __init__(self, m_bits: int = 16):
        self.m_bits = m_bits
        self.ring_size = 1 << m_bits
        self.nodes: list[int] = []
        self.fingers: dict[int, list[int]] = {}

    def build(self, node_ids: list[int]) -> None:
        self.nodes = sorted(set(nid % self.ring_size for nid in node_ids))
        self.fingers = {}
        for n in self.nodes:
            table = []
            for i in range(self.m_bits):
                target = (n + (1 << i)) % self.ring_size
                table.append(self.successor(target))
            self.fingers[n] = table

    def successor(self, key_id: int) -> int:
        idx = bisect.bisect_left(self.nodes, key_id % self.ring_size)
        return self.nodes[idx % len(self.nodes)]

    def lookup(self, start_node: int, key_id: int) -> tuple[int, int]:
        """Route via finger tables, returning (owner_node, hops)."""
        cur = start_node
        hops = 0
        key_id %= self.ring_size
        for _ in range(self.m_bits * 2 + 2):
            succ = self.fingers[cur][0]
            if cur == key_id:
                return cur, hops
            if in_interval(key_id, cur, succ, inclusive_right=True):
                return succ, hops + 1
            # Closest preceding finger
            nxt = cur
            for f in reversed(self.fingers[cur]):
                if in_interval(f, cur, key_id, inclusive_right=False):
                    nxt = f
                    break
            if nxt == cur:
                return succ, hops + 1
            cur = nxt
            hops += 1
        return self.successor(key_id), hops


def bounded_load_assign(nodes: list[str], keys: list[str], epsilon: float = 0.25, vnodes: int = 16) -> dict:
    """Consistent hashing with bounded loads (Mirrokni et al. 2016)."""
    cap = math.ceil((1.0 + epsilon) * len(keys) / len(nodes))
    ring: list[tuple[int, str]] = []
    for n in nodes:
        for v in range(vnodes):
            ring.append((ring_hash(f"{n}#v{v}", 32), n))
    ring.sort()
    ring_pos = [p for p, _ in ring]
    loads = {n: 0 for n in nodes}
    overflows = 0
    for k in keys:
        kh = ring_hash(k, 32)
        idx = bisect.bisect_left(ring_pos, kh)
        placed = False
        for off in range(len(ring)):
            _, cand = ring[(idx + off) % len(ring)]
            if loads[cand] < cap:
                loads[cand] += 1
                placed = True
                break
        if not placed:
            overflows += 1
    vals = sorted(loads.values())
    n = len(vals)
    gini = sum((2 * i - n + 1) * v for i, v in enumerate(vals)) / (n * sum(vals)) if sum(vals) else 0.0
    return {"capacity_cap": cap, "max_load": max(vals), "min_load": min(vals), "gini": round(gini, 4), "overflows": overflows}


def run_demo() -> dict:
    ring = ChordRing(m_bits=16)
    node_ids = [ring_hash(f"node-{i}", 16) for i in range(64)]
    ring.build(node_ids)
    hops_list = []
    for i in range(500):
        k = ring_hash(f"key-{i}", 16)
        owner, hops = ring.lookup(ring.nodes[i % len(ring.nodes)], k)
        assert owner == ring.successor(k)
        hops_list.append(hops)
    bl = bounded_load_assign([f"srv-{i}" for i in range(16)], [f"obj-{j}" for j in range(1600)], epsilon=0.25)
    out = {
        "chord_nodes": len(ring.nodes),
        "avg_hops": round(sum(hops_list) / len(hops_list), 3),
        "max_hops": max(hops_list),
        "theoretical_half_log2_n": round(0.5 * math.log2(len(ring.nodes)), 3),
        "bounded_load": bl,
    }
    res_dir = pathlib.Path(__file__).resolve().parents[1] / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
