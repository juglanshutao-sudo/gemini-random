import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MASK64 = (1 << 64) - 1

def splitmix64(x, seed=0):
    z = (x + seed + 0x9E3779B97F4A7C15) & MASK64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return (z ^ (z >> 31)) & MASK64

class LinearProbingTable:
    TOMB = -2
    EMPTY = -1
    def __init__(self, cap, seed=0):
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.keys = [self.EMPTY] * cap
        self.size = 0
    def insert(self, k):
        if k < 0:
            raise ValueError("Keys must be non-negative")
        idx = splitmix64(k, self.seed) & self.mask
        first_tomb = -1
        for _ in range(self.cap):
            cur = self.keys[idx]
            if cur == k:
                return True
            if cur == self.TOMB and first_tomb == -1:
                first_tomb = idx
            if cur == self.EMPTY:
                self.keys[first_tomb if first_tomb != -1 else idx] = k
                self.size += 1
                return True
            idx = (idx + 1) & self.mask
        if first_tomb != -1:
            self.keys[first_tomb] = k
            self.size += 1
            return True
        return False
    def delete(self, k):
        idx = splitmix64(k, self.seed) & self.mask
        for _ in range(self.cap):
            cur = self.keys[idx]
            if cur == self.EMPTY:
                return False
            if cur == k:
                self.keys[idx] = self.TOMB
                self.size -= 1
                return True
            idx = (idx + 1) & self.mask
        return False
    def lookup_cache_lines(self, k):
        # 64B cache line holds 8x 8-byte keys
        idx = splitmix64(k, self.seed) & self.mask
        lines = 0
        last_line = -1
        for _ in range(self.cap):
            cur_line = idx >> 3
            if cur_line != last_line:
                lines += 1
                last_line = cur_line
            cur = self.keys[idx]
            if cur == k:
                return True, lines
            if cur == self.EMPTY:
                return False, lines
            idx = (idx + 1) & self.mask
        return False, lines

class RobinHoodTable:
    EMPTY = -1
    def __init__(self, cap, seed=0):
        self.cap = cap
        self.mask = cap - 1
        self.seed = seed
        self.keys = [self.EMPTY] * cap
        self.dibs = [-1] * cap
        self.size = 0
    def insert(self, k):
        if k < 0:
            raise ValueError("Keys must be non-negative")
        # Check duplicate first or capacity guard to prevent data corruption on full table
        found, _ = self.lookup_cache_lines(k)
        if found:
            return True
        if self.size >= self.cap:
            return False
        idx = splitmix64(k, self.seed) & self.mask
        dib = 0
        for _ in range(self.cap):
            cur = self.keys[idx]
            if cur == self.EMPTY:
                self.keys[idx] = k
                self.dibs[idx] = dib
                self.size += 1
                return True
            if self.dibs[idx] < dib:
                self.keys[idx], k = k, self.keys[idx]
                self.dibs[idx], dib = dib, self.dibs[idx]
            idx = (idx + 1) & self.mask
            dib += 1
        return False
    def delete(self, k):
        idx = splitmix64(k, self.seed) & self.mask
        dib = 0
        for _ in range(self.cap):
            if self.keys[idx] == self.EMPTY or self.dibs[idx] < dib:
                return False
            if self.keys[idx] == k:
                while True:
                    nxt = (idx + 1) & self.mask
                    if self.keys[nxt] == self.EMPTY or self.dibs[nxt] == 0:
                        self.keys[idx] = self.EMPTY
                        self.dibs[idx] = -1
                        self.size -= 1
                        return True
                    self.keys[idx] = self.keys[nxt]
                    self.dibs[idx] = self.dibs[nxt] - 1
                    idx = nxt
            idx = (idx + 1) & self.mask
            dib += 1
        return False
    def lookup_cache_lines(self, k):
        idx = splitmix64(k, self.seed) & self.mask
        dib = 0
        lines = 0
        last_line = -1
        for _ in range(self.cap):
            cur_line = idx >> 3
            if cur_line != last_line:
                lines += 1
                last_line = cur_line
            if self.keys[idx] == self.EMPTY or self.dibs[idx] < dib:
                return False, lines
            if self.keys[idx] == k:
                return True, lines
            idx = (idx + 1) & self.mask
            dib += 1
        return False, lines

class Cuckoo4WayTable:
    EMPTY = -1
    def __init__(self, cap, seed=0):
        self.bsize = 4
        self.nbuckets = cap // self.bsize
        self.bmask = self.nbuckets - 1
        self.seed = seed
        self.buckets = [[self.EMPTY] * self.bsize for _ in range(self.nbuckets)]
        self.rng = np.random.default_rng(seed + 1337)
        self.size = 0
    def _h12(self, k):
        h1 = splitmix64(k, self.seed) & self.bmask
        h2 = splitmix64(k, self.seed + 0x517CC1B727220A95) & self.bmask
        if h2 == h1:
            h2 = (h1 + 1) & self.bmask
        return h1, h2
    def insert(self, k):
        if k < 0:
            raise ValueError("Keys must be non-negative")
        h1, h2 = self._h12(k)
        for b in (h1, h2):
            if k in self.buckets[b]:
                return True
        for b in (h1, h2):
            for s in range(self.bsize):
                if self.buckets[b][s] == self.EMPTY:
                    self.buckets[b][s] = k
                    self.size += 1
                    return True
        # Transactional rollback log on eviction failure
        moves = []
        cur_b, cur_k = h1, k
        for _ in range(500):
            slot = int(self.rng.integers(0, self.bsize))
            evicted = self.buckets[cur_b][slot]
            moves.append((cur_b, slot, evicted))
            self.buckets[cur_b][slot] = cur_k
            cur_k = evicted
            e1, e2 = self._h12(cur_k)
            cur_b = e2 if cur_b == e1 else e1
            for s in range(self.bsize):
                if self.buckets[cur_b][s] == self.EMPTY:
                    self.buckets[cur_b][s] = cur_k
                    self.size += 1
                    return True
        # Roll back all mutations so no existing key is lost
        for b, s, orig in reversed(moves):
            self.buckets[b][s] = orig
        return False
    def delete(self, k):
        h1, h2 = self._h12(k)
        for b in (h1, h2):
            for s in range(self.bsize):
                if self.buckets[b][s] == k:
                    self.buckets[b][s] = self.EMPTY
                    self.size -= 1
                    return True
        return False
    def lookup_cache_lines(self, k):
        # Each 4-slot bucket (32B) sits in 1 independent random cache line
        h1, h2 = self._h12(k)
        lines = 0
        for b in (h1, h2):
            lines += 1
            if k in self.buckets[b]:
                return True, lines
        return False, lines

class SwissTableSim:
    EMPTY_CTRL = 0x80
    DEL_CTRL = 0xFE
    def __init__(self, cap, seed=0):
        self.gsize = 16
        self.ngroups = cap // self.gsize
        self.gmask = self.ngroups - 1
        self.seed = seed
        self.ctrl = [[self.EMPTY_CTRL] * self.gsize for _ in range(self.ngroups)]
        self.keys = [[-1] * self.gsize for _ in range(self.ngroups)]
        self.size = 0
    def _h1_h2(self, k):
        h = splitmix64(k, self.seed)
        return (h >> 7) & self.gmask, h & 0x7F
    def insert(self, k):
        if k < 0:
            raise ValueError("Keys must be non-negative")
        g, h2 = self._h1_h2(k)
        first_del = None
        for step in range(self.ngroups):
            cg = (g + step) & self.gmask
            c = self.ctrl[cg]
            for i in range(self.gsize):
                if c[i] == h2 and self.keys[cg][i] == k:
                    return True
                if c[i] == self.DEL_CTRL and first_del is None:
                    first_del = (cg, i)
                if c[i] == self.EMPTY_CTRL:
                    tg, ti = first_del if first_del is not None else (cg, i)
                    self.ctrl[tg][ti] = h2
                    self.keys[tg][ti] = k
                    self.size += 1
                    return True
        if first_del is not None:
            tg, ti = first_del
            self.ctrl[tg][ti] = h2
            self.keys[tg][ti] = k
            self.size += 1
            return True
        return False
    def delete(self, k):
        g, h2 = self._h1_h2(k)
        for step in range(self.ngroups):
            cg = (g + step) & self.gmask
            c = self.ctrl[cg]
            for i in range(self.gsize):
                if c[i] == h2 and self.keys[cg][i] == k:
                    c[i] = self.DEL_CTRL
                    self.keys[cg][i] = -1
                    self.size -= 1
                    return True
                if c[i] == self.EMPTY_CTRL:
                    return False
        return False
    def lookup_cache_lines(self, k):
        # 1 cache line per 16B ctrl group + 1 cache line per H2 tag match key fetch
        g, h2 = self._h1_h2(k)
        lines = 0
        for step in range(self.ngroups):
            lines += 1  # ctrl group fetch
            cg = (g + step) & self.gmask
            c = self.ctrl[cg]
            has_empty = False
            for i in range(self.gsize):
                if c[i] == h2:
                    lines += 1  # key array fetch on H2 tag match (hit or false positive)
                    if self.keys[cg][i] == k:
                        return True, lines
                if c[i] == self.EMPTY_CTRL:
                    has_empty = True
            if has_empty:
                return False, lines
        return False, lines

def run_all():
    cap = 4096
    alphas = [0.50, 0.70, 0.80, 0.85, 0.90, 0.94]
    seeds = list(range(1, 11))  # 10 seeds
    cls_map = {
        "Linear-Probing": LinearProbingTable,
        "Robin-Hood": RobinHoodTable,
        "Cuckoo-4Way": Cuckoo4WayTable,
        "SwissTable-Sim": SwissTableSim,
    }
    results = {name: [] for name in cls_map}
    churn_res = {name: {} for name in cls_map}

    for name, cls in cls_map.items():
        for alpha in alphas:
            n_ins = int(cap * alpha)
            hit_means, miss_means, miss_p99s = [], [], []
            for sd in seeds:
                tbl = cls(cap, seed=sd * 97)
                keys = list(range(sd * 100000, sd * 100000 + n_ins))
                if not all(tbl.insert(k) for k in keys):
                    raise RuntimeError(f"{name} failed insert at alpha={alpha}")
                hp = [tbl.lookup_cache_lines(k)[1] for k in keys[::2]]
                mp = [tbl.lookup_cache_lines(k + 5000000)[1] for k in keys[::2]]
                hit_means.append(float(np.mean(hp)))
                miss_means.append(float(np.mean(mp)))
                miss_p99s.append(float(np.percentile(mp, 99)))
            results[name].append({
                "alpha": alpha,
                "hit_lines_mean": float(np.mean(hit_means)),
                "miss_lines_mean": float(np.mean(miss_means)),
                "miss_lines_std": float(np.std(miss_means, ddof=1)),
                "miss_lines_p99": float(np.mean(miss_p99s)),
            })
        c_misses = []
        for sd in seeds:
            tbl = cls(cap, seed=sd * 131)
            base = sd * 1000000
            active = list(range(base, base + 3072))
            for k in active:
                assert tbl.insert(k)
            nxt = base + 3072
            for _ in range(3):
                for k in active[:1024]:
                    assert tbl.delete(k)
                new_keys = list(range(nxt, nxt + 1024))
                nxt += 1024
                for k in new_keys:
                    assert tbl.insert(k)
                active = active[1024:] + new_keys
            mp = [tbl.lookup_cache_lines(base + 9000000 + i)[1] for i in range(1000)]
            c_misses.append(float(np.mean(mp)))
        churn_res[name] = {
            "post_churn_miss_lines_mean": float(np.mean(c_misses)),
            "post_churn_miss_lines_std": float(np.std(c_misses, ddof=1)),
        }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps({"load_sweep": results, "tombstone_churn": churn_res}, indent=2) + "\n")

    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.6), dpi=150)
    colors = {"Linear-Probing": "#dc2626", "Robin-Hood": "#2563eb", "Cuckoo-4Way": "#059669", "SwissTable-Sim": "#7c3aed"}
    markers = {"Linear-Probing": "s", "Robin-Hood": "o", "Cuckoo-4Way": "^", "SwissTable-Sim": "D"}

    ax0 = axes[0]
    for name in cls_map:
        xs = [r["alpha"] for r in results[name]]
        ms = [r["miss_lines_mean"] for r in results[name]]
        ax0.plot(xs, ms, color=colors[name], marker=markers[name], lw=2.0, label=name)
    ax0.set_yscale("log")
    ax0.set_xlabel("Load Factor (alpha)")
    ax0.set_ylabel("Mean 64B Cache-Line Fetches (Log)")
    ax0.set_title("Miss Mean Cache Lines (10 seeds)")
    ax0.grid(True, which="both", alpha=0.25)
    ax0.legend(fontsize=8.5, loc="upper left")

    ax1 = axes[1]
    for name in cls_map:
        xs = [r["alpha"] for r in results[name]]
        p99 = [r["miss_lines_p99"] for r in results[name]]
        ax1.plot(xs, p99, color=colors[name], marker=markers[name], lw=2.0, label=f"{name} (0.94: {p99[-1]:.1f})")
    ax1.set_yscale("log")
    ax1.set_xlabel("Load Factor (alpha)")
    ax1.set_ylabel("p99 64B Cache-Line Fetches (Log)")
    ax1.set_title("Miss p99 Tail Cache Lines")
    ax1.grid(True, which="both", alpha=0.25)
    ax1.legend(fontsize=8, loc="upper left")

    ax2 = axes[2]
    names = list(cls_map.keys())
    vals = [churn_res[n]["post_churn_miss_lines_mean"] for n in names]
    errs = [churn_res[n]["post_churn_miss_lines_std"] for n in names]
    bars = ax2.bar(names, vals, yerr=errs, capsize=4, color=[colors[n] for n in names], alpha=0.88)
    ax2.set_ylabel("Post-Churn Miss Cache Lines (±1 SD)")
    ax2.set_title("Tombstone Churn (alpha=0.75, 3x 33%)")
    ax2.set_ylim(0, max(vals) * 1.25)
    ax2.grid(True, axis="y", alpha=0.25)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width()/2, v + 0.3, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    plt.setp(ax2.get_xticklabels(), rotation=14, fontsize=8.5)

    fig.suptitle("Open-Addressing Hash Tables (Unified 64B Cache-Line Model, M=4096)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "hash_open_addressing_bench.png")
    plt.close(fig)
    print(json.dumps({"alpha_094": {n: results[n][-1] for n in cls_map}, "churn": churn_res}, indent=2))

if __name__ == "__main__":
    run_all()
