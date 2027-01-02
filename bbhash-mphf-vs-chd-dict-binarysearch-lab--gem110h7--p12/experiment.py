#!/usr/bin/env python3
"""BBHash MPHF vs CHD MPHF vs Sorted Binary Search vs Python Dict (gem110h7--p12)."""
import bisect, hashlib, json, math, os, random, statistics, sys, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d),
                "significant": abs(mean_d) > 1e-18, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "sd_diff": math.sqrt(var_d), "t_stat": t_stat,
            "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def mix64(x, salt):
    z = (x ^ salt) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF

class BBHashMPHF:
    """Limasset et al. (2017) BBHash cascading bit-array MPHF."""
    def __init__(self, keys, gamma=2.0, max_levels=12):
        self.levels = []
        self.ranks = []
        self.fallback = {}
        rem = list(keys)
        rank_offset = 0
        for lvl in range(max_levels):
            if not rem:
                break
            m = max(1, int(math.ceil(len(rem) * gamma)))
            salt = 0x9E3779B97F4A7C15 ^ (lvl * 0x517CC1B727220A95)
            A = bytearray(m)
            C = bytearray(m)
            for k in rem:
                h = mix64(k, salt) % m
                if A[h] == 0 and C[h] == 0:
                    A[h] = 1
                else:
                    A[h] = 0
                    C[h] = 1
            # Build prefix rank array (sampled every 64 bits in real C++, exact prefix here)
            prefix = [0] * (m + 1)
            acc = rank_offset
            for i in range(m):
                prefix[i] = acc
                acc += A[i]
            prefix[m] = acc
            rank_offset = acc
            self.levels.append((m, salt, A))
            self.ranks.append(prefix)
            next_rem = []
            for k in rem:
                h = mix64(k, salt) % m
                if A[h] == 0:
                    next_rem.append(k)
            rem = next_rem
        for idx, k in enumerate(rem):
            self.fallback[k] = rank_offset + idx

    def query(self, k):
        for (m, salt, A), prefix in zip(self.levels, self.ranks):
            h = mix64(k, salt) % m
            if A[h]:
                return prefix[h]
        return self.fallback[k]

    def theoretical_bits(self):
        # 1 bit per slot in bit-array A + ~3% rank metadata overhead + 128 bits per fallback key
        total_bits = sum(m for m, _, _ in self.levels)
        rank_overhead = int(total_bits * 0.03125)  # 1/32 (64-bit rank per 2048 bits)
        fb_bits = len(self.fallback) * 128
        return total_bits + rank_overhead + fb_bits

class CHDMPHF:
    """Belazzougui et al. (2009) Compress, Hash and Displace (CHD) MPHF."""
    def __init__(self, keys, bucket_lambda=4.0):
        n = len(keys)
        self.n = n
        self.r = max(1, int(math.ceil(n / bucket_lambda)))
        buckets = [[] for _ in range(self.r)]
        for k in keys:
            buckets[mix64(k, 0x123456789ABCDEF0) % self.r].append(k)
        order = sorted(range(self.r), key=lambda b: len(buckets[b]), reverse=True)
        occupied = bytearray(n)
        self.disp = [0] * self.r
        for b in order:
            bkeys = buckets[b]
            if not bkeys:
                continue
            d = 0
            while True:
                salt = 0xA0761D6478BD642F ^ (d * 0xE7037ED1A0B428DB)
                slots = []
                ok = True
                seen = set()
                for k in bkeys:
                    s = mix64(k, salt) % n
                    if occupied[s] or s in seen:
                        ok = False
                        break
                    seen.add(s)
                    slots.append(s)
                if ok:
                    self.disp[b] = d
                    for s in slots:
                        occupied[s] = 1
                    break
                d += 1

    def query(self, k):
        b = mix64(k, 0x123456789ABCDEF0) % self.r
        d = self.disp[b]
        salt = 0xA0761D6478BD642F ^ (d * 0xE7037ED1A0B428DB)
        return mix64(k, salt) % self.n

    def theoretical_bits(self):
        # Elias-gamma / Golomb-compressed displacement table estimate: sum(1 + 2*floor(log2(d+1)))
        bits = 0
        for d in self.disp:
            v = d + 1
            bits += 1 + 2 * (v.bit_length() - 1)
        return bits

def run():
    N = 4000
    algos = ["bbhash_mphf", "chd_mphf", "sorted_bsearch", "python_dict"]
    raw = {a: {"bpk": [], "build_ms": [], "query_us": []} for a in algos}

    for seed in SEEDS:
        rng = random.Random(seed)
        keys = rng.sample(range(1, 10_000_000), N)
        qkeys = [keys[rng.randrange(N)] for _ in range(2000)]

        # 1. BBHash
        t0 = time.perf_counter()
        bb = BBHashMPHF(keys, gamma=2.0)
        t_build = (time.perf_counter() - t0) * 1000.0
        mapped_bb = [bb.query(k) for k in keys]
        assert len(set(mapped_bb)) == N and min(mapped_bb) == 0 and max(mapped_bb) == N - 1, "BBHash not bijective!"
        t0 = time.perf_counter()
        for k in qkeys:
            bb.query(k)
        t_q = (time.perf_counter() - t0) * 1e6 / len(qkeys)
        raw["bbhash_mphf"]["bpk"].append(bb.theoretical_bits() / N)
        raw["bbhash_mphf"]["build_ms"].append(t_build)
        raw["bbhash_mphf"]["query_us"].append(t_q)

        # 2. CHD
        t0 = time.perf_counter()
        chd = CHDMPHF(keys, bucket_lambda=4.0)
        t_build = (time.perf_counter() - t0) * 1000.0
        mapped_chd = [chd.query(k) for k in keys]
        assert len(set(mapped_chd)) == N and min(mapped_chd) == 0 and max(mapped_chd) == N - 1, "CHD not bijective!"
        t0 = time.perf_counter()
        for k in qkeys:
            chd.query(k)
        t_q = (time.perf_counter() - t0) * 1e6 / len(qkeys)
        raw["chd_mphf"]["bpk"].append(chd.theoretical_bits() / N)
        raw["chd_mphf"]["build_ms"].append(t_build)
        raw["chd_mphf"]["query_us"].append(t_q)

        # 3. Sorted Binary Search (64-bit key array -> 64 bpk)
        t0 = time.perf_counter()
        skeys = sorted(keys)
        t_build = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        for k in qkeys:
            idx = bisect.bisect_left(skeys, k)
            assert skeys[idx] == k
        t_q = (time.perf_counter() - t0) * 1e6 / len(qkeys)
        raw["sorted_bsearch"]["bpk"].append(64.0)
        raw["sorted_bsearch"]["build_ms"].append(t_build)
        raw["sorted_bsearch"]["query_us"].append(t_q)

        # 4. Python Dict
        t0 = time.perf_counter()
        dmap = {k: i for i, k in enumerate(keys)}
        t_build = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        for k in qkeys:
            _ = dmap[k]
        t_q = (time.perf_counter() - t0) * 1e6 / len(qkeys)
        # Actual CPython dict table bytes * 8 / N (excluding key object headers)
        raw["python_dict"]["bpk"].append(sys.getsizeof(dmap) * 8.0 / N)
        raw["python_dict"]["build_ms"].append(t_build)
        raw["python_dict"]["query_us"].append(t_q)

    summary = {
        a: {m: {"mean": statistics.mean(raw[a][m]), "sd": statistics.stdev(raw[a][m])} for m in ("bpk", "build_ms", "query_us")}
        for a in algos
    }
    tests = {
        "bpk_bbhash_vs_sorted": paired_t_df11(raw["bbhash_mphf"]["bpk"], raw["sorted_bsearch"]["bpk"]),
        "bpk_bbhash_vs_chd": paired_t_df11(raw["bbhash_mphf"]["bpk"], raw["chd_mphf"]["bpk"]),
        "build_bbhash_vs_chd": paired_t_df11(raw["bbhash_mphf"]["build_ms"], raw["chd_mphf"]["build_ms"]),
        "query_bbhash_vs_dict": paired_t_df11(raw["bbhash_mphf"]["query_us"], raw["python_dict"]["query_us"]),
    }

    bb_compact = summary["bbhash_mphf"]["bpk"]["mean"] < 5.0 and tests["bpk_bbhash_vs_sorted"]["significant"]
    bb_faster_build_than_chd = tests["build_bbhash_vs_chd"]["significant"] and tests["build_bbhash_vs_chd"]["mean_diff"] < 0
    chd_tighter_than_bb = tests["bpk_bbhash_vs_chd"]["significant"] and tests["bpk_bbhash_vs_chd"]["mean_diff"] > 0

    if bb_compact and bb_faster_build_than_chd and chd_tighter_than_bb:
        verdict = "有条件成立"
    elif bb_compact and bb_faster_build_than_chd and not chd_tighter_than_bb:
        verdict = "成立"
    elif bb_compact:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project_id": "bbhash-mphf-vs-chd-dict-binarysearch-lab--gem110h7--p12",
        "seeds": SEEDS,
        "n_keys": N,
        "hypothesis": "BBHash (gamma=2.0) achieves <5.0 bits/key bijective MPHF storage (far below 64-bit sorted array and dict) and builds significantly faster than CHD (lambda=4.0), at the trade-off of slightly higher bpk than CHD and slower query latency than hash-table dict.",
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests_df11": tests,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["BBHash\n(γ=2.0)", "CHD\n(λ=4.0)", "Sorted\nArray", "Python\nDict"]
    colors = ["#2563eb", "#7c3aed", "#64748b", "#059669"]

    m1 = [summary[a]["bpk"]["mean"] for a in algos]
    s1 = [summary[a]["bpk"]["sd"] for a in algos]
    b1 = axes[0].bar(labels, m1, yerr=s1, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(m + s for m, s in zip(m1, s1)) * 1.28
    axes[0].set_ylim(0, ymax1)
    axes[0].set_ylabel("Bits per Key (lower is better)")
    axes[0].set_title("Static Index Space Footprint (N=4,000, 12 seeds)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b1, m1, s1):
        axes[0].text(b.get_x() + b.get_width()/2, m + s + ymax1*0.025, f"{m:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    m2 = [summary[a]["build_ms"]["mean"] for a in algos]
    s2 = [summary[a]["build_ms"]["sd"] for a in algos]
    b2 = axes[1].bar(labels, m2, yerr=s2, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax2 = max(m + s for m, s in zip(m2, s2)) * 1.28
    axes[1].set_ylim(0, ymax2)
    axes[1].set_ylabel("Build Time (ms, lower is better)")
    axes[1].set_title("Index Construction Time (N=4,000, 12 seeds)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    for b, m, s in zip(b2, m2, s2):
        axes[1].text(b.get_x() + b.get_width()/2, m + s + ymax2*0.025, f"{m:.1f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P12 BBHash MPHF Benchmark (12 seeds, df=11) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P12 DONE: verdict={verdict} | bpk: bb={summary['bbhash_mphf']['bpk']['mean']:.2f}, chd={summary['chd_mphf']['bpk']['mean']:.2f}, sorted=64.0, dict={summary['python_dict']['bpk']['mean']:.1f} | build_ms: bb={summary['bbhash_mphf']['build_ms']['mean']:.1f}, chd={summary['chd_mphf']['build_ms']['mean']:.1f}")

if __name__ == "__main__":
    run()
