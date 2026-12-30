import math

class GCRALimiter:
    def __init__(self, rate_per_sec, burst):
        if not (math.isfinite(rate_per_sec) and math.isfinite(burst)) or rate_per_sec <= 0 or burst < 1:
            raise ValueError("rate_per_sec must be > 0 and burst >= 1")
        self.emission_interval = 1.0 / float(rate_per_sec)
        self.delay_variation_tolerance = self.emission_interval * float(burst)
        self.tat = {}

    def allow(self, key, now_s, cost=1):
        if not math.isfinite(now_s) or cost <= 0 or not math.isfinite(cost):
            raise ValueError("now_s and cost must be finite (cost > 0)")
        inc = self.emission_interval * float(cost)
        prev_tat = self.tat.get(key, now_s)
        base = max(prev_tat, now_s)
        allow_at = (base + inc) - self.delay_variation_tolerance
        if now_s < allow_at:
            return False, allow_at - now_s
        new_tat = base + inc
        self.tat[key] = new_tat
        return True, 0.0

class TokenBucketLimiter:
    def __init__(self, rate_per_sec, capacity):
        if not (math.isfinite(rate_per_sec) and math.isfinite(capacity)) or rate_per_sec <= 0 or capacity < 1:
            raise ValueError("rate_per_sec must be > 0 and capacity >= 1")
        self.rate = float(rate_per_sec)
        self.capacity = float(capacity)
        self.state = {}

    def allow(self, key, now_s, cost=1.0):
        if not math.isfinite(now_s) or not math.isfinite(cost) or cost <= 0:
            raise ValueError("Invalid now_s or cost")
        tokens, last = self.state.get(key, (self.capacity, now_s))
        if now_s > last:
            tokens = min(self.capacity, tokens + (now_s - last) * self.rate)
            last = now_s
        if tokens + 1e-12 >= cost:
            self.state[key] = (tokens - cost, last)
            return True, 0.0
        retry = (cost - tokens) / self.rate
        self.state[key] = (tokens, last)
        return False, retry
