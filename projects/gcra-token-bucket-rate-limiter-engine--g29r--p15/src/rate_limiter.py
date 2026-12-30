import math


def _check_num(v, name, positive=True):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{name} must be a finite number, not bool")
    if positive and v <= 0.0:
        raise ValueError(f"{name} must be > 0")
    return float(v)


class GCRALimiter:
    def __init__(self, rate_per_sec: float, burst: float):
        rate_per_sec = _check_num(rate_per_sec, "rate_per_sec", True)
        burst = _check_num(burst, "burst", True)
        self.burst = burst
        self.emission_interval = 1.0 / rate_per_sec
        self.delay_variation_tolerance = self.emission_interval * burst
        self._tat = {}
        self._last_now = {}

    def allow(self, key: str, now_s: float, cost: float = 1.0):
        now_s = _check_num(now_s, "now_s", False)
        cost = _check_num(cost, "cost", True)
        if key in self._last_now and now_s < self._last_now[key]:
            raise ValueError("Non-monotonic clock detected: now_s < previous timestamp")
        self._last_now[key] = now_s
        if cost > self.burst:
            return False, float("inf")
        tat = self._tat.get(key, now_s)
        inc = self.emission_interval * cost
        base = max(tat, now_s)
        allow_at = (base + inc) - self.delay_variation_tolerance
        if now_s < allow_at - 1e-12:
            return False, float(allow_at - now_s)
        self._tat[key] = base + inc
        return True, 0.0


class TokenBucketLimiter:
    def __init__(self, rate_per_sec: float, capacity: float):
        self.rate = _check_num(rate_per_sec, "rate_per_sec", True)
        self.capacity = _check_num(capacity, "capacity", True)
        self._state = {}

    def allow(self, key: str, now_s: float, cost: float = 1.0):
        now_s = _check_num(now_s, "now_s", False)
        cost = _check_num(cost, "cost", True)
        if cost > self.capacity:
            return False, float("inf")
        tokens, last = self._state.get(key, (self.capacity, now_s))
        if now_s < last:
            raise ValueError("Non-monotonic clock detected: now_s < previous timestamp")
        tokens = min(self.capacity, tokens + (now_s - last) * self.rate)
        if tokens + 1e-12 >= cost:
            self._state[key] = (max(0.0, tokens - cost), now_s)
            return True, 0.0
        self._state[key] = (tokens, now_s)
        return False, float((cost - tokens) / self.rate)
