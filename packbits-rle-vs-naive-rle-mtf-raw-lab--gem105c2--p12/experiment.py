import json
import math
import os
import random
import statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10501, 10513))
T_CRIT_DF11 = 2.201


def paired_t_test(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    if sd == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    t_stat = mean_d / (sd / math.sqrt(n))
    return {"mean_diff": mean_d, "sd_diff": sd, "t_stat": t_stat, "deterministic": False, "significant": abs(t_stat) > T_CRIT_DF11}


def naive_rle_encode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        val = data[i]
        run = 1
        while i + run < n and data[i + run] == val and run < 255:
            run += 1
        out.append(run)
        out.append(val)
        i += run
    return bytes(out)


def naive_rle_decode(enc: bytes) -> bytes:
    if len(enc) % 2 != 0:
        raise ValueError("Truncated Naive RLE stream")
    out = bytearray()
    for i in range(0, len(enc), 2):
        out.extend([enc[i + 1]] * enc[i])
    return bytes(out)


def packbits_encode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        run = 1
        while i + run < n and data[i + run] == data[i] and run < 128:
            run += 1
        if run >= 3:
            out.append((257 - run) & 0xFF)
            out.append(data[i])
            i += run
        else:
            lit_start = i
            lit_len = 0
            while i < n and lit_len < 128:
                if i + 2 < n and data[i] == data[i + 1] == data[i + 2]:
                    break
                i += 1
                lit_len += 1
            out.append(lit_len - 1)
            out.extend(data[lit_start:lit_start + lit_len])
    return bytes(out)


def packbits_decode(enc: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(enc)
    while i < n:
        hdr = enc[i]
        i += 1
        if hdr <= 127:
            cnt = hdr + 1
            if i + cnt > n:
                raise ValueError("Truncated PackBits literal packet")
            out.extend(enc[i:i + cnt])
            i += cnt
        elif hdr == 128:
            pass  # Per Apple PackBits spec, 0x80 (-128) is a no-op
        else:
            cnt = 257 - hdr
            if i >= n:
                raise ValueError("Truncated PackBits run packet")
            out.extend([enc[i]] * cnt)
            i += 1
    return bytes(out)


def mtf_encode(data: bytes) -> bytes:
    table = list(range(256))
    out = bytearray(len(data))
    for idx, b in enumerate(data):
        pos = table.index(b)
        out[idx] = pos
        if pos:
            table.pop(pos)
            table.insert(0, b)
    return bytes(out)


def mtf_decode(data: bytes) -> bytes:
    table = list(range(256))
    out = bytearray(len(data))
    for idx, pos in enumerate(data):
        b = table[pos]
        out[idx] = b
        if pos:
            table.pop(pos)
            table.insert(0, b)
    return bytes(out)


def gen_payloads(seed, size=4096):
    rng = random.Random(seed)
    sparse = bytearray()
    while len(sparse) < size:
        if rng.random() < 0.72:
            sparse.extend([rng.choice([0, 255])] * rng.randint(8, 64))
        else:
            sparse.extend(rng.randint(1, 254) for _ in range(rng.randint(2, 6)))
    words = [b"INFO ", b"WARN ", b"user=admin ", b"status=200 ", b"aaaa ", b"bbbb ", b"0000 "]
    text = bytearray()
    while len(text) < size:
        w = rng.choice(words)
        text.extend(w * rng.randint(1, 4))
    rand_bin = bytes(rng.getrandbits(8) for _ in range(size))
    return {"sparse_bitmap": bytes(sparse[:size]), "structured_log": bytes(text[:size]), "high_entropy": rand_bin}


def run():
    regimes = ["sparse_bitmap", "structured_log", "high_entropy"]
    records = {reg: {m: [] for m in ["packbits", "naive_rle", "mtf_packbits", "raw"]} for reg in regimes}

    # Verify NOP 0x80 handling
    assert packbits_decode(b"\x80\x01AB") == b"AB"

    for seed in SEEDS:
        payloads = gen_payloads(seed)
        for reg, data in payloads.items():
            pb = packbits_encode(data)
            assert packbits_decode(pb) == data, "PackBits lossless check failed"
            nr = naive_rle_encode(data)
            assert naive_rle_decode(nr) == data, "Naive RLE lossless check failed"
            mp = packbits_encode(mtf_encode(data))
            assert mtf_decode(packbits_decode(mp)) == data, "MTF+PackBits lossless check failed"
            records[reg]["packbits"].append(round(len(pb) / len(data), 6))
            records[reg]["naive_rle"].append(round(len(nr) / len(data), 6))
            records[reg]["mtf_packbits"].append(round(len(mp) / len(data), 6))
            records[reg]["raw"].append(1.0)

    means = {reg: {m: round(statistics.mean(records[reg][m]), 4) for m in records[reg]} for reg in regimes}
    sds = {reg: {m: round(statistics.stdev(records[reg][m]), 4) for m in records[reg]} for reg in regimes}
    t_rand = paired_t_test(records["high_entropy"]["naive_rle"], records["high_entropy"]["packbits"])
    t_sparse = paired_t_test(records["sparse_bitmap"]["naive_rle"], records["sparse_bitmap"]["packbits"])
    t_log_mtf = paired_t_test(records["structured_log"]["packbits"], records["structured_log"]["mtf_packbits"])

    pb_overhead_ok = means["high_entropy"]["packbits"] <= 1.015 and means["high_entropy"]["naive_rle"] > 1.90
    mtf_wins_log = means["structured_log"]["mtf_packbits"] < means["structured_log"]["packbits"] and t_log_mtf["significant"]
    verdict = "成立" if (pb_overhead_ok and mtf_wins_log) else "有条件成立"

    summary = {
        "seeds": len(SEEDS),
        "verdict": verdict,
        "corpus_note": "structured_log contains repeated token bursts (including 4-char runs) modeling repetitive log fields; high_entropy is uniform random bytes.",
        "mean_compression_ratio": means,
        "sd_compression_ratio": sds,
        "paired_t_high_entropy_naive_minus_packbits": t_rand,
        "paired_t_sparse_naive_minus_packbits": t_sparse,
        "paired_t_log_packbits_minus_mtf_packbits": t_log_mtf,
        "per_seed": {reg: records[reg] for reg in regimes},
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    fig, ax = plt.subplots(figsize=(10.2, 4.6), dpi=140)
    x = list(range(len(regimes)))
    w = 0.2
    methods = [("packbits", "PackBits RLE", "#2563eb"), ("naive_rle", "Naive RLE", "#ef4444"),
               ("mtf_packbits", "MTF + PackBits", "#10b981"), ("raw", "Raw (1.0x)", "#64748b")]
    for idx, (key, label, col) in enumerate(methods):
        vals = [means[reg][key] for reg in regimes]
        errs = [sds[reg][key] for reg in regimes]
        pos = [xi + (idx - 1.5) * w for xi in x]
        bars = ax.bar(pos, vals, width=w, yerr=errs, capsize=3, label=label, color=col, edgecolor="#1e293b")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.035, f"{v:.3f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.axhline(1.0, color="#94a3b8", linestyle="--", linewidth=1)
    ax.set_ylim(0, 2.25)
    ax.set_xticks(x)
    ax.set_xticklabels(["Sparse Bitmap", "Structured Log", "High-Entropy Binary"])
    ax.set_ylabel("Encoded Size / Raw Size (lower is better)")
    ax.set_title("Lossless Compression Ratio Across 3 Payload Regimes (12 Seeds, Mean ± SD)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close()
    print(f"P12 PackBits Lab DONE | verdict={verdict} | ratios={means}")


if __name__ == "__main__":
    run()
