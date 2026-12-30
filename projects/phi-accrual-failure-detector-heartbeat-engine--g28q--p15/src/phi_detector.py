from collections import deque
import math

class PhiAccrualFailureDetector:
    def __init__(self, threshold=8.0, max_sample_size=200, min_std_ms=10.0, initial_interval_ms=1000.0):
        if isinstance(max_sample_size, bool) or not isinstance(max_sample_size, int) or max_sample_size < 2:
            raise ValueError("max_sample_size must be an integer >= 2")
        for val in (threshold, min_std_ms, initial_interval_ms):
            if not math.isfinite(val) or val <= 0:
                raise ValueError("Detector parameters must be finite and > 0")
        self.threshold = float(threshold)
        self.max_sample_size = max_sample_size
        self.min_std_ms = float(min_std_ms)
        self.intervals = deque(maxlen=self.max_sample_size)
        self.intervals.append(float(initial_interval_ms))
        self.last_ts = None

    def heartbeat(self, ts_ms):
        ts = float(ts_ms)
        if not math.isfinite(ts):
            raise ValueError("Timestamp must be finite")
        if self.last_ts is not None:
            if ts <= self.last_ts:
                raise ValueError("Heartbeat timestamp must be strictly increasing")
            self.intervals.append(ts - self.last_ts)
        self.last_ts = ts

    def mean_and_std(self):
        n = len(self.intervals)
        mean = sum(self.intervals) / n
        if n > 1:
            var = sum((x - mean) ** 2 for x in self.intervals) / (n - 1)
        else:
            var = 0.0
        std = max(self.min_std_ms, math.sqrt(var))
        return mean, std

    def phi(self, now_ms):
        now = float(now_ms)
        if not math.isfinite(now):
            raise ValueError("now_ms must be finite")
        if self.last_ts is None:
            return 0.0
        dt = now - self.last_ts
        if dt <= 0.0:
            return 0.0
        mean, std = self.mean_and_std()
        z = (dt - mean) / (std * math.sqrt(2.0))
        p_later = 0.5 * math.erfc(z)
        if p_later <= 1e-300:
            return 300.0
        return -math.log10(p_later)

    def is_available(self, now_ms):
        return self.phi(now_ms) < self.threshold
