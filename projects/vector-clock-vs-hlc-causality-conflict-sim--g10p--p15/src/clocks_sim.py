"""Distributed logical clock simulator: Lamport vs Vector Clocks vs Hybrid Logical Clocks (HLC)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple


class LamportClock:
    def __init__(self):
        self.t = 0

    def local_event(self) -> int:
        self.t += 1
        return self.t

    def send(self) -> int:
        return self.local_event()

    def recv(self, msg_t: int) -> int:
        self.t = max(self.t, msg_t) + 1
        return self.t


class VectorClock:
    def __init__(self, n_nodes: int, node_id: int):
        self.n = n_nodes
        self.id = node_id
        self.v = [0] * n_nodes

    def local_event(self) -> Tuple[int, ...]:
        self.v[self.id] += 1
        return tuple(self.v)

    def send(self) -> Tuple[int, ...]:
        return self.local_event()

    def recv(self, msg_v: Tuple[int, ...]) -> Tuple[int, ...]:
        for i in range(self.n):
            self.v[i] = max(self.v[i], msg_v[i])
        self.v[self.id] += 1
        return tuple(self.v)

    @staticmethod
    def compare(a: Tuple[int, ...], b: Tuple[int, ...]) -> str:
        if a == b:
            return "EQUAL"
        le = all(x <= y for x, y in zip(a, b))
        ge = all(x >= y for x, y in zip(a, b))
        if le:
            return "BEFORE"
        if ge:
            return "AFTER"
        return "CONCURRENT"


class HybridLogicalClock:
    """Kulkarni et al. (2014) Hybrid Logical Clock (l, c)."""
    def __init__(self):
        self.l = 0
        self.c = 0

    def local_event(self, pt: int) -> Tuple[int, int]:
        l_old = self.l
        self.l = max(l_old, pt)
        if self.l == l_old:
            self.c += 1
        else:
            self.c = 0
        return (self.l, self.c)

    def send(self, pt: int) -> Tuple[int, int]:
        return self.local_event(pt)

    def recv(self, pt: int, msg_hlc: Tuple[int, int]) -> Tuple[int, int]:
        ml, mc = msg_hlc
        l_old = self.l
        self.l = max(l_old, ml, pt)
        if self.l == l_old and self.l == ml:
            self.c = max(self.c, mc) + 1
        elif self.l == l_old:
            self.c += 1
        elif self.l == ml:
            self.c = mc + 1
        else:
            self.c = 0
        return (self.l, self.c)


def run_causality_benchmark(n_nodes: int = 4) -> Dict[str, object]:
    """Simulate concurrent writes + cross-node messages under physical clock skew."""
    lc = [LamportClock() for _ in range(n_nodes)]
    vc = [VectorClock(n_nodes, i) for i in range(n_nodes)]
    hlc = [HybridLogicalClock() for _ in range(n_nodes)]
    skew = [0, 15, -10, 25]  # ms skew per node

    events = []  # (id, node, lc_ts, vc_ts, hlc_ts)

    def rec_local(node: int, base_pt: int):
        pt = base_pt + skew[node]
        ev = (len(events), node, lc[node].local_event(), vc[node].local_event(), hlc[node].local_event(pt))
        events.append(ev)
        return ev

    def rec_send_recv(src: int, dst: int, base_pt: int):
        pt_s = base_pt + skew[src]
        pt_d = base_pt + 2 + skew[dst]
        ls, vs, hs = lc[src].send(), vc[src].send(), hlc[src].send(pt_s)
        events.append((len(events), src, ls, vs, hs))
        lr, vr, hr = lc[dst].recv(ls), vc[dst].recv(vs), hlc[dst].recv(pt_d, hs)
        events.append((len(events), dst, lr, vr, hr))

    # Concurrent local writes on all 4 nodes
    for i in range(n_nodes):
        rec_local(i, 100)
    # Causal chain 0 -> 1 -> 2
    rec_send_recv(0, 1, 105)
    rec_send_recv(1, 2, 110)
    # Concurrent write on node 3
    rec_local(3, 112)

    true_concurrent = 0
    vc_detected_concurrent = 0
    lc_false_order = 0
    hlc_max_drift = max(abs(e[4][0] - (100 + skew[e[1]])) for e in events[:n_nodes])
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            rel = VectorClock.compare(events[i][3], events[j][3])
            if rel == "CONCURRENT":
                true_concurrent += 1
                vc_detected_concurrent += 1
                if events[i][2] != events[j][2]:
                    lc_false_order += 1

    return {
        "n_events": len(events),
        "true_concurrent_pairs": true_concurrent,
        "vc_conflict_recall": vc_detected_concurrent / max(true_concurrent, 1),
        "lamport_false_ordering_pairs": lc_false_order,
        "vc_metadata_ints": n_nodes,
        "hlc_metadata_ints": 2,
        "hlc_max_skew_bound": max(abs(e[4][0] - (112 + skew[e[1]])) for e in events),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_causality_benchmark(), indent=2))
