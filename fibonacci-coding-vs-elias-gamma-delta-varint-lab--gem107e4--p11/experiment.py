#!/usr/bin/env python3
"""P11: Zeckendorf Fibonacci Coding vs Elias Gamma, Elias Delta & LEB128 Varint."""
import json, math, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [101 + i * 37 for i in range(12)]
T_CRIT = 2.201  # df=11, two-sided alpha=0.05

# Precompute Fibonacci numbers F_2=1, F_3=2, F_4=3, ...
FIBS = [1, 2]
while FIBS[-1] < 10**9:
    FIBS.append(FIBS[-1] + FIBS[-2])

def fib_encode_int(n: int) -> str:
    assert n >= 1
    while FIBS[-1] <= n:
        FIBS.append(FIBS[-1] + FIBS[-2])
    # Find largest fib <= n
    idx = 0
    while idx + 1 < len(FIBS) and FIBS[idx + 1] <= n:
        idx += 1
    rem = n
    out = ["0"] * (idx + 1)
    for k in range(idx, -1, -1):
        if FIBS[k] <= rem:
            out[k] = "1"
            rem -= FIBS[k]
    out.append("1")  # terminating '11'
    return "".join(out)

def fib_decode_stream(bits: str):
    res = []
    i, L = 0, len(bits)
    while i < L:
        val = 0
        k = 0
        prev1 = False
        done = False
        while i < L:
            b = bits[i]
            i += 1
            if b == "1":
                if prev1:
                    done = True
                    break
                while k >= len(FIBS):
                    FIBS.append(FIBS[-1] + FIBS[-2])
                val += FIBS[k]
                prev1 = True
            else:
                prev1 = False
            k += 1
        if done:
            res.append(val)
    return res

def gamma_encode_int(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b

def gamma_decode_stream(bits: str):
    res = []
    i, L = 0, len(bits)
    while i < L:
        z = 0
        while i < L and bits[i] == "0":
            z += 1
            i += 1
        if i + z + 1 > L:
            break
        val = int(bits[i:i + z + 1], 2)
        i += z + 1
        res.append(val)
    return res

def delta_encode_int(n: int) -> str:
    assert n >= 1
    b = bin(n)[2:]
    return gamma_encode_int(len(b)) + b[1:]

def delta_decode_stream(bits: str):
    res = []
    i, L = 0, len(bits)
    while i < L:
        z = 0
        while i < L and bits[i] == "0":
            z += 1
            i += 1
        if i + z + 1 > L:
            break
        blen = int(bits[i:i + z + 1], 2)
        i += z + 1
        rem = blen - 1
        if i + rem > L:
            break
        val = (1 << rem) + (int(bits[i:i + rem], 2) if rem > 0 else 0)
        i += rem
        res.append(val)
    return res

def varint_encode_int(n: int) -> str:
    assert n >= 1
    out = []
    x = n
    while True:
        byte = x & 0x7F
        x >>= 7
        if x:
            byte |= 0x80
        out.append(f"{byte:08b}")
        if not x:
            break
    return "".join(out)

def varint_decode_stream(bits: str):
    res = []
    i, L = 0, len(bits)
    while i + 8 <= L:
        val, shift = 0, 0
        done = False
        while i + 8 <= L:
            byte = int(bits[i:i + 8], 2)
            i += 8
            val |= (byte & 0x7F) << shift
            shift += 7
            if not (byte & 0x80):
                done = True
                break
        if done:
            res.append(val)
    return res

CODECS = {
    "Fibonacci": (fib_encode_int, fib_decode_stream),
    "Elias-Gamma": (gamma_encode_int, gamma_decode_stream),
    "Elias-Delta": (delta_encode_int, delta_decode_stream),
    "LEB128": (varint_encode_int, varint_decode_stream),
}

def gen_geometric(rng, n=1500, p=0.35):
    return [max(1, int(math.ceil(math.log(1.0 - rng.random()) / math.log(1.0 - p)))) for _ in range(n)]

def gen_heavy_tail(rng, n=1500, alpha=1.25):
    return [max(1, min(100000, int((1.0 - rng.random()) ** (-1.0 / alpha)))) for _ in range(n)]

def paired_ttest(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT, "deterministic": False}

def flip_blast_radius(codec_name, data, rng, trials=12):
    enc, dec = CODECS[codec_name]
    bitstream = "".join(enc(x) for x in data)
    # Verify exact lossless roundtrip first
    assert dec(bitstream) == data, f"{codec_name} lossless roundtrip failed!"
    blen = len(bitstream)
    corrupted_counts = []
    for _ in range(trials):
        pos = rng.randint(blen // 6, blen // 2)
        flipped = bitstream[:pos] + ("0" if bitstream[pos] == "1" else "1") + bitstream[pos + 1:]
        out = dec(flipped)
        # Count mismatched positions from the end (resync check) + prefix mismatch
        # Align tail to measure how many symbols are lost/corrupted before resynchronization
        prefix = 0
        while prefix < min(len(data), len(out)) and data[prefix] == out[prefix]:
            prefix += 1
        suffix = 0
        while suffix < min(len(data) - prefix, len(out) - prefix) and data[-1 - suffix] == out[-1 - suffix]:
            suffix += 1
        corrupted = max(len(data), len(out)) - prefix - suffix
        corrupted_counts.append(corrupted)
    return sum(corrupted_counts) / len(corrupted_counts)

def main():
    # Large-integer roundtrip verification (beyond 10^9)
    assert fib_decode_stream(fib_encode_int(2_500_000_000)) == [2_500_000_000]
    geom_bpi = {k: [] for k in CODECS}
    heavy_bpi = {k: [] for k in CODECS}
    blast = {k: [] for k in CODECS}

    for seed in SEEDS:
        rng = random.Random(seed)
        g_data = gen_geometric(rng, 1200, 0.35)
        h_data = gen_heavy_tail(rng, 1200, 1.25)
        for name, (enc, dec) in CODECS.items():
            gb = "".join(enc(x) for x in g_data)
            assert dec(gb) == g_data
            geom_bpi[name].append(len(gb) / len(g_data))

            hb = "".join(enc(x) for x in h_data)
            assert dec(hb) == h_data
            heavy_bpi[name].append(len(hb) / len(h_data))

            blast[name].append(flip_blast_radius(name, g_data[:400], random.Random(seed + 999), trials=32))

    summary = {}
    for name in CODECS:
        summary[name] = {
            "geom_bpi_mean": sum(geom_bpi[name]) / len(SEEDS),
            "heavy_bpi_mean": sum(heavy_bpi[name]) / len(SEEDS),
            "blast_symbols_mean": sum(blast[name]) / len(SEEDS),
            "blast_symbols_std": math.sqrt(sum((x - sum(blast[name])/len(SEEDS))**2 for x in blast[name]) / (len(SEEDS) - 1)),
        }

    tests = {
        "fib_vs_leb128_geom_bpi": paired_ttest(geom_bpi["Fibonacci"], geom_bpi["LEB128"]),
        "fib_vs_delta_heavy_bpi": paired_ttest(heavy_bpi["Fibonacci"], heavy_bpi["Elias-Delta"]),
        "fib_vs_gamma_blast": paired_ttest(blast["Fibonacci"], blast["Elias-Gamma"]),
        "fib_vs_delta_blast": paired_ttest(blast["Fibonacci"], blast["Elias-Delta"]),
        "fib_vs_gamma_geom_bpi": paired_ttest(geom_bpi["Fibonacci"], geom_bpi["Elias-Gamma"]),
        "fib_vs_gamma_heavy_bpi": paired_ttest(heavy_bpi["Fibonacci"], heavy_bpi["Elias-Gamma"]),
        "fib_vs_leb128_blast": paired_ttest(blast["Fibonacci"], blast["LEB128"]),
    }

    blast_reduction_vs_delta = 1.0 - (summary["Fibonacci"]["blast_symbols_mean"] / max(1e-9, summary["Elias-Delta"]["blast_symbols_mean"]))
    heavy_penalty_vs_delta = (summary["Fibonacci"]["heavy_bpi_mean"] / summary["Elias-Delta"]["heavy_bpi_mean"]) - 1.0
    verdict = "成立" if (
        blast_reduction_vs_delta >= 0.80 and
        tests["fib_vs_delta_blast"]["significant"] and
        summary["Fibonacci"]["geom_bpi_mean"] < summary["LEB128"]["geom_bpi_mean"] and
        tests["fib_vs_leb128_geom_bpi"]["significant"]
    ) else "有条件成立"

    out = {
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "summary": summary, "paired_ttests": tests,
        "blast_reduction_vs_delta": blast_reduction_vs_delta,
        "heavy_penalty_vs_delta": heavy_penalty_vs_delta,
        "verdict": verdict,
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    # 3-panel plot
    names = list(CODECS.keys())
    colors = ["#0284c7", "#64748b", "#16a34a", "#f59e0b"]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    fig.suptitle("Zeckendorf Fibonacci Coding vs Elias Gamma, Elias Delta & LEB128 (12 Seeds)", fontsize=12, fontweight="bold")

    vals1 = [summary[k]["geom_bpi_mean"] for k in names]
    axes[0].bar(names, vals1, color=colors, width=0.58)
    axes[0].set_title("Geometric (p=0.35): Bits / Int")
    axes[0].set_ylabel("Bits per integer")
    axes[0].set_ylim(0, max(vals1) * 1.22)
    for i, v in enumerate(vals1):
        axes[0].text(i, v + max(vals1)*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    axes[0].tick_params(axis="x", rotation=18)

    vals2 = [summary[k]["heavy_bpi_mean"] for k in names]
    axes[1].bar(names, vals2, color=colors, width=0.58)
    axes[1].set_title("Heavy-Tail Zipf: Bits / Int")
    axes[1].set_ylabel("Bits per integer")
    axes[1].set_ylim(0, max(vals2) * 1.22)
    for i, v in enumerate(vals2):
        axes[1].text(i, v + max(vals2)*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    axes[1].tick_params(axis="x", rotation=18)

    vals3 = [summary[k]["blast_symbols_mean"] for k in names]
    errs3 = [summary[k]["blast_symbols_std"] for k in names]
    axes[2].bar(names, vals3, yerr=errs3, capsize=4, color=colors, width=0.58)
    axes[2].set_title("1-Bit Flip Blast Radius (Symbols Lost)")
    axes[2].set_ylabel("Corrupted symbols (400-int stream)")
    ymax3 = max(v + e for v, e in zip(vals3, errs3))
    axes[2].set_ylim(0, ymax3 * 1.22)
    for i, (v, e) in enumerate(zip(vals3, errs3)):
        axes[2].text(i, v + e + ymax3*0.03, f"{v:.1f}", ha="center", va="bottom", fontsize=9)
    axes[2].tick_params(axis="x", rotation=18)

    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(os.path.join(here, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print("P11 PASS:", verdict, f"blast_red={blast_reduction_vs_delta:.3f}", f"heavy_pen={heavy_penalty_vs_delta:+.3f}")

if __name__ == "__main__":
    main()
