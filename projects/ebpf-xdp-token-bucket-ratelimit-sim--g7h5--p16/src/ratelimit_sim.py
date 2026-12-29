import json
from collections import deque

class TokenBucket:
    def __init__(self, rate_pps, burst):
        if rate_pps <= 0 or burst < 1.0:
            raise ValueError("rate_pps must be > 0 and burst >= 1.0")
        self.rate = float(rate_pps)
        self.burst = float(burst)
        self.tokens = float(burst)
        self.last_t = None
    def allow(self, t, cost=1.0):
        if cost <= 0:
            raise ValueError("cost must be > 0")
        if self.last_t is None:
            self.last_t = float(t)
        elif t > self.last_t:
            self.tokens = min(self.burst, self.tokens + (t - self.last_t) * self.rate)
            self.last_t = float(t)
        # Out-of-order t < last_t never moves clock backward
        if self.tokens + 1e-9 >= cost:
            self.tokens = max(0.0, self.tokens - cost)
            return True
        return False

class GCRA:
    def __init__(self, rate_pps, burst):
        if rate_pps <= 0 or burst < 1.0:
            raise ValueError("rate_pps must be > 0 and burst >= 1.0")
        self.emission_interval = 1.0 / float(rate_pps)
        self.delay_tolerance = (float(burst) - 1.0) * self.emission_interval
        self.tat = None
    def allow(self, t, cost=1.0):
        if cost <= 0:
            raise ValueError("cost must be > 0")
        t = float(t)
        if self.tat is None:
            self.tat = t
        inc = cost * self.emission_interval
        allow_at = self.tat - self.delay_tolerance + (cost - 1.0) * self.emission_interval
        if t + 1e-9 < allow_at:
            return False
        self.tat = max(self.tat, t) + inc
        return True

def simulate_drr(flows_pkts, quantum=1500):
    if quantum <= 0:
        raise ValueError("quantum must be > 0")
    queues = {fid: deque(pkts) for fid, pkts in flows_pkts.items()}
    for fid, q in queues.items():
        if any(p <= 0 for p in q):
            raise ValueError(f"Packet sizes in flow {fid} must be > 0")
    deficit = {fid: 0 for fid in flows_pkts}
    served_bytes = {fid: 0 for fid in flows_pkts}
    order = list(flows_pkts.keys())
    while any(queues[f] for f in order):
        for f in order:
            if not queues[f]:
                deficit[f] = 0
                continue
            deficit[f] += quantum
            while queues[f] and queues[f][0] <= deficit[f]:
                pkt = queues[f].popleft()
                deficit[f] -= pkt
                served_bytes[f] += pkt
    vals = list(served_bytes.values())
    jain = (sum(vals) ** 2) / (len(vals) * sum(v * v for v in vals)) if vals else 1.0
    return {"served_bytes": served_bytes, "jains_fairness": round(jain, 4)}

def run_demo():
    times = [0.0] * 25 + [0.05 * i for i in range(1, 41)]
    tb = TokenBucket(rate_pps=10.0, burst=10.0)
    gcra = GCRA(rate_pps=10.0, burst=10.0)
    tb_dec = [tb.allow(t) for t in times]
    gcra_dec = [gcra.allow(t) for t in times]
    drr = simulate_drr({"small_64B": [64] * 200, "large_1500B": [1500] * 9, "mid_512B": [512] * 25}, quantum=1500)
    out = {
        "total_pkts": len(times),
        "token_bucket_allowed": sum(tb_dec),
        "gcra_allowed": sum(gcra_dec),
        "per_packet_exact_match": tb_dec == gcra_dec,
        "drr": drr,
    }
    print(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    run_demo()
