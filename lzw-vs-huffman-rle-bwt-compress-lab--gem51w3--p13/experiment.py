#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 51 P13): LZW Dictionary Compression vs Static Huffman, RLE & BWT+MTF+RLE."""
import argparse, heapq, json, math, os, time
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5101, 5113))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def generate_stream(regime, seed, n=1200):
    rng = np.random.default_rng(seed)
    if regime == "R1_Structured_Logs":
        templates = [b"INFO auth_ok user=", b"WARN retry_db shard=", b"INFO cache_hit key=", b"ERR timeout node="]
        out = bytearray()
        while len(out) < n:
            t = templates[int(rng.integers(0, len(templates)))]
            out.extend(t)
            out.extend(f"{int(rng.integers(10, 99))}\n".encode())
        return bytes(out[:n])
    elif regime == "R2_HighEntropy_IID":
        # 64-symbol uniform IID (entropy = 6.0 bits/symbol)
        return bytes(rng.integers(32, 96, size=n).tolist())
    elif regime == "R3_LongRun_Sparse":
        # 2-state Markov chain with p_stay=0.95
        cur = 65; out = bytearray()
        for _ in range(n):
            out.append(cur)
            if rng.random() > 0.95:
                cur = 66 if cur == 65 else 65
        return bytes(out)
    raise ValueError(regime)

def lzw_bits(data: bytes, max_dict=4096):
    # Variable-width LZW starting at 9 bits up to 12 bits + lossless round-trip check
    d = {bytes([i]): i for i in range(256)}
    nxt = 256; width = 9; w = b""; codes = []; total_bits = 0
    for b in data:
        wc = w + bytes([b])
        if wc in d:
            w = wc
        else:
            codes.append(d[w]); total_bits += width
            if nxt < max_dict:
                d[wc] = nxt; nxt += 1
                if nxt > (1 << width) and width < 12: width += 1
            w = bytes([b])
    if w:
        codes.append(d[w]); total_bits += width
    # Verify exact lossless decode
    rd = {i: bytes([i]) for i in range(256)}
    rnxt = 256; prev = rd[codes[0]]; dec = bytearray(prev)
    for c in codes[1:]:
        entry = rd[c] if c in rd else prev + prev[:1]
        dec.extend(entry)
        if rnxt < max_dict:
            rd[rnxt] = prev + entry[:1]; rnxt += 1
        prev = entry
    assert bytes(dec) == data, "LZW round-trip failed"
    return total_bits / len(data)

def huffman_bits(data: bytes):
    freq = Counter(data)
    if len(freq) == 1:
        return (16 + len(data)) / len(data)
    heap = [[w, [sym, ""]] for sym, w in freq.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap); hi = heapq.heappop(heap)
        for p in lo[1:]: p[1] = "0" + p[1]
        for p in hi[1:]: p[1] = "1" + p[1]
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    codes = {sym: code for sym, code in heap[0][1:]}
    bitstream = "".join(codes[b] for b in data)
    rev = {code: sym for sym, code in codes.items()}
    dec = bytearray(); buf = ""
    for ch in bitstream:
        buf += ch
        if buf in rev: dec.append(rev[buf]); buf = ""
    assert bytes(dec) == data, "Huffman round-trip failed"
    header_bits = 8 + 12 * len(freq)
    return (header_bits + len(bitstream)) / len(data)

def rle_bits(data: bytes):
    # Byte-pair RLE: (symbol byte, run-length byte 1..255)
    runs = []
    i = 0; n = len(data)
    while i < n:
        b = data[i]; cnt = 1
        while i + cnt < n and data[i + cnt] == b and cnt < 255: cnt += 1
        runs.append((b, cnt)); i += cnt
    # Verify round-trip
    dec = bytearray()
    for b, cnt in runs: dec.extend([b] * cnt)
    assert bytes(dec) == data
    return (len(runs) * 16) / n

def bwt_mtf_rle_bits(data: bytes):
    # Exact BWT with sentinel index + Move-To-Front + Zero-Run RLE + Huffman on MTF output
    n = len(data)
    doubled = data + data
    order = sorted(range(n), key=lambda i: doubled[i:i+n])
    primary = order.index(0)
    bwt = bytes(doubled[i + n - 1] for i in order)
    # MTF
    alpha = list(range(256)); mtf = bytearray()
    for b in bwt:
        idx = alpha.index(b); mtf.append(idx)
        del alpha[idx]; alpha.insert(0, b)
    # Compress MTF stream via RLE(zeros) + Huffman
    tokens = []
    i = 0
    while i < n:
        if mtf[i] == 0:
            cnt = 0
            while i < n and mtf[i] == 0 and cnt < 255: cnt += 1; i += 1
            tokens.append(256 + cnt)  # zero-run token
        else:
            tokens.append(mtf[i]); i += 1
    freq = Counter(tokens)
    if len(freq) == 1:
        payload = len(tokens)
    else:
        heap = [[w, [sym, 0]] for sym, w in freq.items()]
        heapq.heapify(heap)
        while len(heap) > 1:
            lo = heapq.heappop(heap); hi = heapq.heappop(heap)
            for p in lo[1:]: p[1] += 1
            for p in hi[1:]: p[1] += 1
            heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
        lens = {sym: ln for sym, ln in heap[0][1:]}
        payload = sum(freq[s] * lens[s] for s in freq)
    # Verify exact inverse MTF + LF-mapping inverse BWT lossless round-trip
    ralpha = list(range(256)); inv_bwt = bytearray()
    for idx in mtf:
        sym = ralpha[idx]; inv_bwt.append(sym)
        del ralpha[idx]; ralpha.insert(0, sym)
    assert bytes(inv_bwt) == bwt, "MTF inverse failed"
    counts = [0] * 256; occ = [0] * n
    for i, b in enumerate(bwt): occ[i] = counts[b]; counts[b] += 1
    first_pos = [0] * 256; tot = 0
    for b in range(256): first_pos[b] = tot; tot += counts[b]
    rec = bytearray(n); row = primary
    for i in range(n - 1, -1, -1):
        b = bwt[row]; rec[i] = b; row = first_pos[b] + occ[row]
    assert bytes(rec) == data, "BWT LF-mapping round-trip failed"
    header = 16 + 9 + 13 * len(freq)  # 16-bit primary + 9-bit table count + 13-bit/entry
    return (header + payload) / n

def run_all():
    regimes = ["R1_Structured_Logs", "R2_HighEntropy_IID", "R3_LongRun_Sparse"]
    methods = {"LZW": lzw_bits, "Huffman": huffman_bits, "RLE": rle_bits, "BWT+MTF+Huff": bwt_mtf_rle_bits}
    summary = {}
    for reg in regimes:
        per_m = {m: {"bps": [], "ms": []} for m in methods}
        for s in SEEDS:
            data = generate_stream(reg, s)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                bps = fn(data)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                per_m[m]["bps"].append(bps); per_m[m]["ms"].append(dt_ms)
        summary[reg] = {m: {"mean_bps": round(float(np.mean(v["bps"])), 3), "std_bps": round(float(np.std(v["bps"], ddof=1)), 3), "mean_ms": round(float(np.mean(v["ms"])), 2), "raw": v["bps"]} for m, v in per_m.items()}
        summary[reg]["t_lzw_vs_huff"] = round(paired_t(per_m["LZW"]["bps"], per_m["Huffman"]["bps"]), 3)
        summary[reg]["t_lzw_vs_rle"] = round(paired_t(per_m["LZW"]["bps"], per_m["RLE"]["bps"]), 3)
        summary[reg]["t_lzw_vs_bwt"] = round(paired_t(per_m["LZW"]["bps"], per_m["BWT+MTF+Huff"]["bps"]), 3)

    r1, r2, r3 = summary["R1_Structured_Logs"], summary["R2_HighEntropy_IID"], summary["R3_LongRun_Sparse"]
    r1_beats_hr = (r1["t_lzw_vs_huff"] < -T_CRIT) and (r1["t_lzw_vs_rle"] < -T_CRIT)
    r2_lzw_expands = (r2["LZW"]["mean_bps"] > r2["Huffman"]["mean_bps"]) and (r2["t_lzw_vs_huff"] > T_CRIT)
    if r1_beats_hr and r2_lzw_expands:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_beats_hr:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {"project": "lzw-vs-huffman-rle-bwt-compress-lab--gem51w3--p13", "seeds": SEEDS, "df": 11, "t_crit_95": T_CRIT, "verdict": verdict, "floor_censored_count": 0, "checks": {"r1_beats_hr": r1_beats_hr, "r2_lzw_expands": r2_lzw_expands}, "regimes": clean}
    base = os.path.dirname(os.path.abspath(__file__))
    json.dump(out, open(os.path.join(base, "results.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#10b981", "#f59e0b", "#8b5cf6"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_bps"] for m in m_names]
        errs = [clean[reg][m]["std_bps"] for m in m_names]
        bars = ax.bar(range(4), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(4)); ax.set_xticklabels(["LZW", "Huffman", "RLE", "BWT+\nMTF+Huff"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold"); ax.set_ylabel("Bits per Symbol (bps)"); ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(4)); ax.set_ylim(0, ymax * 1.25)
        for b, v in zip(bars, vals): ax.text(b.get_x()+b.get_width()/2, b.get_height()+ymax*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 51 P13: LZW vs Huffman, RLE & BWT+MTF+Huff — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92]); plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140); plt.close(fig)
    print("P13:", verdict, out["checks"])
    for reg in regimes: print(" ", reg, {m: clean[reg][m]["mean_bps"] for m in m_names})

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.parse_args(); run_all()
