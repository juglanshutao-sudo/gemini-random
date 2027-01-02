"""Distributed logical clock simulator (V2: exact per-event HLC skew, strict VC length guards, arbitrary n_nodes)."""
from __future__ import annotations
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
        if n_nodes < 1 or not (0 <= node_id < n_nodes):
            raise ValueError("Invalid n_nodes or node_id")
        self.n = n_nodes
        self.id = node_id
        self.v = [0] * n_nodes

    def local_event(self) -> Tuple[int, ...]:
        self.v[self.id] += 1
        return tuple(self.v)

    def send(self) -> Tuple[int, ...]:
        return self.local_event()

    def recv(self, msg_v: Tuple[int, ...]) -> Tuple[int, ...]:
        if len(msg_v) != self.n:
            raise ValueError(f"Expected vector length {self.n}, got {len(msg_v)}")
        for i in range(self.n):
            self.v[i] = max(self.v[i], msg_v[i])
        self.v[self.id] += 1
        return tuple(self.v)

    @staticmethod
    def compare(a: Tuple[int, ...], b: Tuple[int, ...]) -> str:
        if len(a) != len(b):
            raise ValueError(f"Mismatched vector clock lengths: {len(a)} vs {len(b)}")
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
    def __init__(self):
        self.l = 0
        self.c = 0

    def local_event(self, pt: int) -> Tuple[int, int]:
        l_old = self.l
        self.l = max(l_old, pt)
        self.c = self.c + 1 if self.l == l_old else 0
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
    if n_nodes < 2:
        raise ValueError("n_nodes must be >= 2")
    lc = [LamportClock() for _ in range(n_nodes)]
    vc = [VectorClock(n_nodes, i) for i in range(n_nodes)]
    hlc = [HybridLogicalClock() for _ in range(n_nodes)]
    base_skews = [0, 15, -10, 25]
    skew = [base_skews[i % len(base_skews)] for i in range(n_nodes)]

    events = []  # (id, node, pt, lc_ts, vc_ts, hlc_ts)

    def rec_local(node: int, base_pt: int):
        pt = base_pt + skew[node]
        events.append((len(events), node, pt, lc[node].local_event(), vc[node].local_event(), hlc[node].local_event(pt)))

    def rec_send_recv(src: int, dst: int, base_pt: int):
        pt_s = base_pt + skew[src]
        pt_d = base_pt + 2 + skew[dst]
        ls, vs, hs = lc[src].send(), vc[src].send(), hlc[src].send(pt_s)
        events.append((len(events), src, pt_s, ls, vs, hs))
        lr, vr, hr = lc[dst].recv(ls), vc[dst].recv(vs), hlc[dst].recv(pt_d, hs)
        events.append((len(events), dst, pt_d, lr, vr, hr))

    for i in range(n_nodes):
        rec_local(i, 100)
    rec_send_recv(0, 1, 105)
    if n_nodes >= 3:
        rec_send_recv(1, 2, 110)
    rec_local(n_nodes - 1, 112)

    true_concurrent = 0
    vc_detected_concurrent = 0
    lc_false_order = 0
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            if VectorClock.compare(events[i][4], events[j][4]) == "CONCURRENT":
                true_concurrent += 1
                vc_detected_concurrent += 1
                if events[i][3] != events[j][3]:
                    lc_false_order += 1

    hlc_max_drift = max(abs(e[5][0] - e[2]) for e in events)
    return {
        "n_events": len(events),
        "true_concurrent_pairs": true_concurrent,
        "vc_conflict_recall": vc_detected_concurrent / max(true_concurrent, 1),
        "lamport_false_ordering_pairs": lc_false_order,
        "vc_metadata_ints": n_nodes,
        "hlc_metadata_ints": 2,
        "hlc_max_drift_from_pt": hlc_max_drift,
    }
