#!/usr/bin/env python3
"""
P16: Hybrid Logical Clock (HLC, Kulkarni et al. 2014) Distributed Timestamp Engine
Batch: 20270102-gem-108f5 (gem108f5)
"""
from dataclasses import dataclass
import random
import time


@dataclass(frozen=True, order=True)
class HLCTimestamp:
    l: int      # logical physical time (ms)
    c: int      # logical counter for events at same l
    node: str   # deterministic tie-breaker for total order

    def pack(self) -> str:
        return f"{self.l:016d}-{self.c:06d}-{self.node}"

    @classmethod
    def unpack(cls, s: str) -> "HLCTimestamp":
        lp, cp, node = s.split("-", 2)
        return cls(int(lp), int(cp), node)


class HybridLogicalClock:
    def __init__(self, node_id: str, init_pt: int = 0, max_drift_ms: int = 60_000):
        self.node_id = node_id
        self.l = init_pt
        self.c = 0
        self.max_drift_ms = max_drift_ms

    def local_or_send(self, pt: int) -> HLCTimestamp:
        l_prev = self.l
        self.l = max(l_prev, pt)
        if self.l == l_prev:
            self.c += 1
        else:
            self.c = 0
        return HLCTimestamp(self.l, self.c, self.node_id)

    def receive(self, pt: int, remote: HLCTimestamp) -> HLCTimestamp:
        if remote.l - pt > self.max_drift_ms:
            raise ValueError(f"Clock drift exceeded: remote.l={remote.l} vs pt={pt} (max {self.max_drift_ms}ms)")
        l_prev = self.l
        self.l = max(l_prev, remote.l, pt)
        if self.l == l_prev == remote.l:
            self.c = max(self.c, remote.c) + 1
        elif self.l == l_prev:
            self.c += 1
        elif self.l == remote.l:
            self.c = remote.c + 1
        else:
            self.c = 0
        return HLCTimestamp(self.l, self.c, self.node_id)


def self_test() -> int:
    rng = random.Random(108)
    n_nodes = 5
    clocks = [HybridLogicalClock(f"n{i}", init_pt=1000, max_drift_ms=500) for i in range(n_nodes)]
    # Simulated physical clocks with bounded skew (-80..+80ms)
    base_t = 1000
    last_ts = [HLCTimestamp(0, 0, f"n{i}") for i in range(n_nodes)]
    in_flight = []
    max_observed_drift = 0

    t0 = time.perf_counter()
    for step in range(3000):
        base_t += rng.randint(0, 3)
        idx = rng.randrange(n_nodes)
        pt = base_t + rng.randint(-80, 80)
        if in_flight and rng.random() < 0.45:
            msg_ts, dst = in_flight.pop(rng.randrange(len(in_flight)))
            pt_dst = base_t + rng.randint(-80, 80)
            new_ts = clocks[dst].receive(pt_dst, msg_ts)
            # Causality invariant: receive timestamp strictly > both local prev and sender msg_ts
            assert (new_ts.l, new_ts.c) > (last_ts[dst].l, last_ts[dst].c)
            assert (new_ts.l, new_ts.c) > (msg_ts.l, msg_ts.c)
            assert HLCTimestamp.unpack(new_ts.pack()) == new_ts
            last_ts[dst] = new_ts
            max_observed_drift = max(max_observed_drift, abs(new_ts.l - pt_dst))
        else:
            new_ts = clocks[idx].local_or_send(pt)
            assert (new_ts.l, new_ts.c) > (last_ts[idx].l, last_ts[idx].c)
            last_ts[idx] = new_ts
            max_observed_drift = max(max_observed_drift, abs(new_ts.l - pt))
            if rng.random() < 0.6:
                dst = rng.randrange(n_nodes)
                if dst != idx:
                    in_flight.append((new_ts, dst))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Verify drift guard rejects rogue future timestamp
    rejected = False
    try:
        clocks[0].receive(base_t, HLCTimestamp(base_t + 10_000, 0, "rogue"))
    except ValueError:
        rejected = True
    assert rejected, "Drift guard failed to reject rogue timestamp"
    print(f"HLC SELF-TEST PASS: steps=3000, max_drift_ms={max_observed_drift}, drift_guard=True, ms={elapsed_ms:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
