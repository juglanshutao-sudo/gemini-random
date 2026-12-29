import json
from collections import deque

class TokenBucket:
    def __init__(self, rate_pps, burst):
        self.rate = float(rate_pps)
        self.burst = float(burst)
        self.tokens = float(burst)
        self.last_t = 0.0
    def allow(self, t, cost=1.0):
        dt = max(0.0, t - self.last_t)
        self.tokens = min(self.burst, self.tokens + dt * self.rate)
        self.last_t = t
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

class GCRA:
    # Generic Cell Rate Algorithm (virtual scheduling)
    def __init__(self, rate_pps, burst):
        self.emission_interval = 1.0 / float(rate_pps)
        self.delay_tolerance = (float(burst) - 1.0) * self.emission_interval
        self.tat = 0.0
    def allow(self, t):
        if t + 1e-9 < self.tat - self.delay_tolerance:
            return False
        self.tat = max(self.tat, t) + self.emission_interval
        return True

def simulate_drr(flows_pkts, quantum=1500):
    # Deficit Round Robin packet scheduler across flows
    queues = {fid: deque(pkts) for fid, pkts in flows_pkts.items()}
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
    # Bursty traffic: 25 packets at t=0, then 1 packet every 0.05s for 2s
    times = [0.0] * 25 + [0.05 * i for i in range(1, 41)]
    tb = TokenBucket(rate_pps=10.0, burst=10.0)
    gcra = GCRA(rate_pps=10.0, burst=10.0)
    tb_ok = sum(1 for t in times if tb.allow(t))
    gcra_ok = sum(1 for t in times if gcra.allow(t))
    drr = simulate_drr({"small_64B": [64] * 200, "large_1500B": [1500] * 9, "mid_512B": [512] * 25}, quantum=1500)
    out = {"total_pkts": len(times), "token_bucket_allowed": tb_ok, "gcra_allowed": gcra_ok, "drr": drr}
    print(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    run_demo()
