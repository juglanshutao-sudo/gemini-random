#!/usr/bin/env python3
"""
Exploratory Lab P12 (gem90m5):
StreamVByte vs LEB128 Varint vs Simple-8b vs Fixed32 Integer Compression
across 3 distributions (12 seeds, lossless round-trip verified, paired t-test df=11).
"""
import json
import math
import os
import random
import statistics
import struct
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
N_INTS = 12000


def enc_fixed32(arr):
    return struct.pack(f"<{len(arr)}I", *arr)


def dec_fixed32(buf, n):
    return list(struct.unpack(f"<{n}I", buf))


def enc_leb128(arr):
    out = bytearray()
    for v in arr:
        while v >= 0x80:
            out.append((v & 0x7F) | 0x80)
            v >>= 7
        out.append(v)
    return bytes(out)


def dec_leb128(buf, n):
    out = []
    i = 0
    blen = len(buf)
    while i < blen and len(out) < n:
        val = 0
        shift = 0
        while True:
            b = buf[i]
            i += 1
            val |= (b & 0x7F) << shift
            if b < 0x80:
                break
            shift += 7
        out.append(val)
    return out


def enc_streamvbyte(arr):
    n = len(arr)
    n_ctrl = (n + 3) // 4
    ctrl = bytearray(n_ctrl)
    data = bytearray()
    for i, v in enumerate(arr):
        if v < (1 << 8):
            code = 0
            data.append(v)
        elif v < (1 << 16):
            code = 1
            data.append(v & 0xFF)
            data.append((v >> 8) & 0xFF)
        elif v < (1 << 24):
            code = 2
            data.append(v & 0xFF)
            data.append((v >> 8) & 0xFF)
            data.append((v >> 16) & 0xFF)
        else:
            code = 3
            data.extend(struct.pack("<I", v))
        ctrl[i >> 2] |= code << ((i & 3) << 1)
    return bytes(ctrl) + bytes(data)


def dec_streamvbyte(buf, n):
    n_ctrl = (n + 3) // 4
    ctrl = buf[:n_ctrl]
    pos = n_ctrl
    out = [0] * n
    for idx in range(n):
        code = (ctrl[idx >> 2] >> ((idx & 3) << 1)) & 3
        if code == 0:
            out[idx] = buf[pos]
            pos += 1
        elif code == 1:
            out[idx] = buf[pos] | (buf[pos + 1] << 8)
            pos += 2
        elif code == 2:
            out[idx] = buf[pos] | (buf[pos + 1] << 8) | (buf[pos + 2] << 16)
            pos += 3
        else:
            out[idx] = buf[pos] | (buf[pos + 1] << 8) | (buf[pos + 2] << 16) | (buf[pos + 3] << 24)
            pos += 4
    return out


# Full Anh & Moffat (2010) 16-selector Simple-8b table: (count, bit_width)
# Selectors 0 and 1 encode runs of 240 and 120 zeros (0-bit payload); selectors 2..15 pack 60..1 integers.
S8B_MODES = [
    (240, 0), (120, 0),
    (60, 1), (30, 2), (20, 3), (15, 4), (12, 5), (10, 6), (8, 7),
    (7, 8), (6, 10), (5, 12), (4, 15), (3, 20), (2, 30), (1, 60),
]


def enc_simple8b(arr):
    out = bytearray()
    n = len(arr)
    i = 0
    while i < n:
        if arr[i] < 0 or arr[i] >= (1 << 60):
            raise ValueError(f"Simple-8b requires 0 <= v < 2^60, got {arr[i]}")
        rem = n - i
        packed = False
        for sel, (cnt, bw) in enumerate(S8B_MODES):
            use_cnt = cnt if rem >= cnt else rem
            if bw == 0:
                # Zero-run selectors require exact full run (or final tail of zeros)
                if rem < cnt:
                    continue
                ok = True
                for j in range(cnt):
                    if arr[i + j] != 0:
                        ok = False
                        break
                if ok:
                    out.extend(struct.pack("<Q", sel))
                    i += cnt
                    packed = True
                    break
            else:
                limit = (1 << bw) - 1
                ok = True
                for j in range(use_cnt):
                    v = arr[i + j]
                    if v < 0 or v > limit:
                        ok = False
                        break
                if ok:
                    word = sel
                    shift = 4
                    for j in range(use_cnt):
                        word |= arr[i + j] << shift
                        shift += bw
                    out.extend(struct.pack("<Q", word))
                    i += use_cnt
                    packed = True
                    break
        if not packed:
            raise ValueError(f"Simple-8b failed to pack value at index {i}: {arr[i]}")
    return bytes(out)


def dec_simple8b(buf, n):
    out = []
    pos = 0
    blen = len(buf)
    while pos < blen and len(out) < n:
        (word,) = struct.unpack_from("<Q", buf, pos)
        pos += 8
        sel = word & 0xF
        cnt, bw = S8B_MODES[sel]
        take = min(cnt, n - len(out))
        if bw == 0:
            out.extend([0] * take)
        else:
            mask = (1 << bw) - 1
            word >>= 4
            for _ in range(take):
                out.append(word & mask)
                word >>= bw
    return out


def gen_workloads(seed):
    rng = random.Random(seed)
    # 1. Small geometric gaps (p=0.15 -> mean ~6)
    small = [int(math.floor(math.log(1.0 - rng.random()) / math.log(0.85))) for _ in range(N_INTS)]
    # 2. Mixed bimodal (75% < 200, 20% < 60000, 5% < 2^26)
    mixed = []
    for _ in range(N_INTS):
        u = rng.random()
        if u < 0.75:
            mixed.append(rng.randint(0, 199))
        elif u < 0.95:
            mixed.append(rng.randint(200, 60000))
        else:
            mixed.append(rng.randint(60001, (1 << 26) - 1))
    # 3. Large uniform 28-bit
    large = [rng.randint(1 << 20, (1 << 28) - 1) for _ in range(N_INTS)]
    return {"SmallGeom": small, "MixedBimodal": mixed, "Large28bit": large}


def paired_t_df11(xs, ys):
    ds = [x - y for x, y in zip(xs, ys)]
    mean_d = statistics.mean(ds)
    var_d = statistics.variance(ds)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_stat = mean_d / math.sqrt(var_d / len(ds))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "note": "paired_t"}


def run_experiment():
    codecs = {
        "StreamVByte": (enc_streamvbyte, dec_streamvbyte),
        "LEB128": (enc_leb128, dec_leb128),
        "Simple-8b": (enc_simple8b, dec_simple8b),
        "Fixed32": (enc_fixed32, dec_fixed32),
    }
    w_names = ["SmallGeom", "MixedBimodal", "Large28bit"]
    bpi = {w: {c: [] for c in codecs} for w in w_names}
    dec_ms = {w: {c: [] for c in codecs} for w in w_names}

    for seed in SEEDS:
        wls = gen_workloads(seed)
        for w, arr in wls.items():
            for cname, (efn, dfn) in codecs.items():
                enc = efn(arr)
                dec = dfn(enc, len(arr))  # warmup + correctness check
                assert dec == arr, f"Lossless check failed for {cname} on {w}"
                ts = []
                for _ in range(3):
                    t0 = time.perf_counter()
                    dfn(enc, len(arr))
                    ts.append((time.perf_counter() - t0) * 1e3)
                bpi[w][cname].append(len(enc) * 8.0 / len(arr))
                dec_ms[w][cname].append(statistics.median(ts))

    summary = {
        w: {
            c: {
                "bpi_mean": statistics.mean(bpi[w][c]),
                "bpi_sd": statistics.stdev(bpi[w][c]),
                "dec_ms_mean": statistics.mean(dec_ms[w][c]),
                "dec_ms_sd": statistics.stdev(dec_ms[w][c]),
            }
            for c in codecs
        }
        for w in w_names
    }
    tests = {
        "small_bpi_s8b_vs_svb": paired_t_df11(bpi["SmallGeom"]["Simple-8b"], bpi["SmallGeom"]["StreamVByte"]),
        "mixed_bpi_svb_vs_leb": paired_t_df11(bpi["MixedBimodal"]["StreamVByte"], bpi["MixedBimodal"]["LEB128"]),
        "mixed_dec_svb_vs_leb": paired_t_df11(dec_ms["MixedBimodal"]["StreamVByte"], dec_ms["MixedBimodal"]["LEB128"]),
        "large_bpi_svb_vs_fixed32": paired_t_df11(bpi["Large28bit"]["StreamVByte"], bpi["Large28bit"]["Fixed32"]),
    }

    svb_beats_fixed_small = summary["SmallGeom"]["StreamVByte"]["bpi_mean"] < summary["SmallGeom"]["Fixed32"]["bpi_mean"] * 0.4
    s8b_best_small = summary["SmallGeom"]["Simple-8b"]["bpi_mean"] < summary["SmallGeom"]["StreamVByte"]["bpi_mean"]
    svb_faster_dec_mixed = tests["mixed_dec_svb_vs_leb"]["significant"] and tests["mixed_dec_svb_vs_leb"]["mean_diff"] < 0
    svb_loses_large_fixed = summary["Large28bit"]["StreamVByte"]["bpi_mean"] > summary["Large28bit"]["Fixed32"]["bpi_mean"]

    if svb_beats_fixed_small and s8b_best_small and svb_faster_dec_mixed and svb_loses_large_fixed:
        verdict = "有条件成立"
    elif svb_beats_fixed_small and s8b_best_small:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P12_StreamVByte_vs_Integer_Codecs",
        "seeds": SEEDS,
        "n_ints": N_INTS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    c_list = list(codecs.keys())
    colors = ["#2563eb", "#0891b2", "#16a34a", "#64748b"]
    x = range(len(w_names))
    w_bar = 0.19

    for idx, c in enumerate(c_list):
        vals = [summary[w][c]["bpi_mean"] for w in w_names]
        axes[0].bar([xi + (idx - 1.5) * w_bar for xi in x], vals, width=w_bar, label=c, color=colors[idx])
    axes[0].set_xticks(list(x))
    axes[0].set_xticklabels(w_names, fontsize=8.5)
    axes[0].set_ylabel("Bits / Integer (lower better)")
    axes[0].set_title("Compression Ratio Across Regimes")
    axes[0].legend(fontsize=7.5)
    axes[0].grid(axis="y", alpha=0.3)

    for idx, c in enumerate(c_list):
        vals = [summary[w][c]["dec_ms_mean"] for w in w_names]
        axes[1].bar([xi + (idx - 1.5) * w_bar for xi in x], vals, width=w_bar, label=c, color=colors[idx])
    axes[1].set_xticks(list(x))
    axes[1].set_xticklabels(w_names, fontsize=8.5)
    axes[1].set_ylabel("Decode Time (ms / 12k ints)")
    axes[1].set_title("Pure-Python Decode Latency")
    axes[1].grid(axis="y", alpha=0.3)

    # Panel 3: Tradeoff scatter on MixedBimodal
    for idx, c in enumerate(c_list):
        bx = summary["MixedBimodal"][c]["bpi_mean"]
        dy = summary["MixedBimodal"][c]["dec_ms_mean"]
        axes[2].scatter([bx], [dy], s=90, color=colors[idx], label=c, zorder=3)
        axes[2].annotate(c, (bx, dy), textcoords="offset points", xytext=(6, 4), fontsize=8)
    axes[2].set_xlabel("Bits / Integer (MixedBimodal)")
    axes[2].set_ylabel("Decode Time (ms)")
    axes[2].set_title("Space-Speed Pareto (MixedBimodal)")
    axes[2].grid(alpha=0.3)

    fig.suptitle(f"P12: StreamVByte vs LEB128 / Simple-8b / Fixed32 (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P12 DONE | Verdict={verdict}")
    for w in w_names:
        print(f"  [{w}] " + " | ".join(f"{c}:{summary[w][c]['bpi_mean']:.2f}b/{summary[w][c]['dec_ms_mean']:.2f}ms" for c in c_list))


if __name__ == "__main__":
    run_experiment()
