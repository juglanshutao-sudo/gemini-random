#!/usr/bin/env python3
"""12-seed reproducible benchmark: EWAH 64-bit Compressed Bitmap vs Roaring vs Pure-RLE vs Raw Bitset."""
from __future__ import annotations
import json, math, os, random, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [7911 + i for i in range(12)]
UNIVERSE = 65536
WORDS = UNIVERSE // 64
T_CRIT = 2.201
VERDICT_EN = {"成立": "Confirmed", "有条件成立": "Conditional", "部分成立": "Partial", "已否证": "Falsified"}

def gen_bitmap_words(kind: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    words = [0] * WORDS
    if kind == "clustered_bursts":
        for _ in range(14):
            start = rng.randrange(0, UNIVERSE - 512)
            length = rng.randint(128, 480)
            for b in range(start, min(UNIVERSE, start + length)):
                words[b >> 6] |= 1 << (b & 63)
    elif kind == "sparse_uniform":
        for b in rng.sample(range(UNIVERSE), 320):
            words[b >> 6] |= 1 << (b & 63)
    elif kind == "dense_random":
        for i in range(WORDS):
            words[i] = rng.getrandbits(64)
    return words

def ewah_encode(words: list[int]) -> list[int]:
    out: list[int] = []
    n = len(words)
    i = 0
    while i < n:
        clean_bit = 0
        run_len = 0
        if words[i] == 0 or words[i] == (1 << 64) - 1:
            clean_bit = 1 if words[i] != 0 else 0
            target = words[i]
            while i < n and words[i] == target and run_len < ((1 << 32) - 1):
                run_len += 1
                i += 1
        lits: list[int] = []
        while i < n and words[i] != 0 and words[i] != (1 << 64) - 1 and len(lits) < ((1 << 31) - 1):
            lits.append(words[i])
            i += 1
        rlw = (clean_bit & 1) | ((run_len & 0xFFFFFFFF) << 1) | ((len(lits) & 0x7FFFFFFF) << 33)
        out.append(rlw)
        out.extend(lits)
    return out

def ewah_decode(enc: list[int]) -> list[int]:
    res: list[int] = []
    i, n = 0, len(enc)
    while i < n:
        rlw = enc[i]; i += 1
        cbit = rlw & 1
        rlen = (rlw >> 1) & 0xFFFFFFFF
        llen = (rlw >> 33) & 0x7FFFFFFF
        fill = (1 << 64) - 1 if cbit else 0
        if rlen:
            res.extend([fill] * rlen)
        if llen:
            res.extend(enc[i : i + llen])
            i += llen
    return res

def ewah_and_popcount(enc_a: list[int], enc_b: list[int]) -> int:
    ia = ib = 0
    na, nb = len(enc_a), len(enc_b)
    def next_seg(enc, idx):
        rlw = enc[idx]
        cbit = rlw & 1
        rlen = (rlw >> 1) & 0xFFFFFFFF
        llen = (rlw >> 33) & 0x7FFFFFFF
        return cbit, rlen, llen, idx + 1
    ca, ra, la, pa = next_seg(enc_a, 0) if na else (0, 0, 0, 0)
    cb, rb, lb, pb = next_seg(enc_b, 0) if nb else (0, 0, 0, 0)
    a_in_run = True; b_in_run = True
    total = 0
    while (ia < na or ra > 0 or la > 0) and (ib < nb or rb > 0 or lb > 0):
        while ra == 0 and la == 0:
            ia = pa
            if ia >= na: break
            ca, ra, la, pa = next_seg(enc_a, ia)
            a_in_run = True
        while rb == 0 and lb == 0:
            ib = pb
            if ib >= nb: break
            cb, rb, lb, pb = next_seg(enc_b, ib)
            b_in_run = True
        if ra == 0 and la == 0: break
        if rb == 0 and lb == 0: break
        if ra == 0: a_in_run = False
        if rb == 0: b_in_run = False
        if a_in_run and b_in_run:
            step = min(ra, rb)
            if ca and cb:
                total += step * 64
            ra -= step; rb -= step
        elif a_in_run and not b_in_run:
            step = min(ra, lb)
            if ca:
                for k in range(step):
                    total += enc_b[pb + k].bit_count()
            ra -= step; pb += step; lb -= step
        elif not a_in_run and b_in_run:
            step = min(la, rb)
            if cb:
                for k in range(step):
                    total += enc_a[pa + k].bit_count()
            rb -= step; pa += step; la -= step
        else:
            step = min(la, lb)
            for k in range(step):
                total += (enc_a[pa + k] & enc_b[pb + k]).bit_count()
            pa += step; pb += step; la -= step; lb -= step
    return total

def roaring_encode(words: list[int]) -> tuple[str, object, int]:
    """Standard single 65,536-bit Roaring container (Array vs Run vs 8192B Bitmap + 4B header)."""
    bits: list[int] = []
    for wi, w in enumerate(words):
        if w:
            base = wi << 6
            tmp = w
            while tmp:
                lsb = tmp & -tmp
                bits.append(base + lsb.bit_length() - 1)
                tmp ^= lsb
    card = len(bits)
    # Run-length container encoding: pairs of (start_u16, len_minus_1_u16)
    runs: list[tuple[int, int]] = []
    if bits:
        s = prev = bits[0]
        for b in bits[1:]:
            if b == prev + 1:
                prev = b
            else:
                runs.append((s, prev - s))
                s = prev = b
        runs.append((s, prev - s))
    array_bytes = 4 + card * 2
    run_bytes = 4 + 2 + len(runs) * 4
    bitmap_bytes = 4 + 8192
    best = min(array_bytes, run_bytes, bitmap_bytes)
    if best == array_bytes:
        return ("array", set(bits), array_bytes)
    elif best == run_bytes:
        return ("run", runs, run_bytes)
    else:
        return ("bitmap", words[:], bitmap_bytes)

def pure_rle_bytes(words: list[int]) -> int:
    runs = 0
    prev_bit = None
    for w in words:
        for b in range(64):
            bit = (w >> b) & 1
            if bit != prev_bit:
                runs += 1
                prev_bit = bit
    return runs * 4

def paired_t(xs: list[float], ys: list[float]) -> tuple[float, float | None, bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var <= 1e-18:
        return m, None, True
    se = math.sqrt(var / len(diffs))
    return m, m / se, False

def main() -> None:
    workloads = ["clustered_bursts", "sparse_uniform", "dense_random"]
    summary = {}
    for wk in workloads:
        ewah_b, roar_b, rle_b, raw_b = [], [], [], []
        ewah_us, raw_us = [], []
        for s in SEEDS:
            wa = gen_bitmap_words(wk, s)
            wb = gen_bitmap_words(wk, s + 1000)
            ea = ewah_encode(wa)
            eb = ewah_encode(wb)
            assert ewah_decode(ea) == wa
            exact_and = sum((x & y).bit_count() for x, y in zip(wa, wb))
            t0 = time.perf_counter()
            got_and = ewah_and_popcount(ea, eb)
            ewah_us.append((time.perf_counter() - t0) * 1e6)
            assert got_and == exact_and
            t0 = time.perf_counter()
            _ = sum((x & y).bit_count() for x, y in zip(wa, wb))
            raw_us.append((time.perf_counter() - t0) * 1e6)

            _, _, rb = roaring_encode(wa)
            ewah_b.append(len(ea) * 8)
            roar_b.append(rb)
            rle_b.append(pure_rle_bytes(wa))
            raw_b.append(WORDS * 8)

        d_raw, t_raw, det_raw = paired_t(ewah_b, raw_b)
        d_roar, t_roar, det_roar = paired_t(ewah_b, roar_b)
        beats_raw = (d_raw < 0) if det_raw else (d_raw < 0 and t_raw is not None and abs(t_raw) > T_CRIT)
        beats_roar = (d_roar < 0) if det_roar else (d_roar < 0 and t_roar is not None and abs(t_roar) > T_CRIT)
        summary[wk] = {
            "ewah_bytes_mean": round(sum(ewah_b)/len(ewah_b), 2),
            "roaring_bytes_mean": round(sum(roar_b)/len(roar_b), 2),
            "pure_rle_bytes_mean": round(sum(rle_b)/len(rle_b), 2),
            "raw_bytes_mean": round(sum(raw_b)/len(raw_b), 2),
            "ewah_and_us_mean": round(sum(ewah_us)/len(ewah_us), 2),
            "raw_and_us_mean": round(sum(raw_us)/len(raw_us), 2),
            "t_ewah_vs_raw_bytes": None if t_raw is None else round(t_raw, 3),
            "t_ewah_vs_roaring_bytes": None if t_roar is None else round(t_roar, 3),
            "deterministic_raw": det_raw,
            "deterministic_roaring": det_roar,
            "ewah_beats_raw_sig": beats_raw,
            "ewah_beats_roaring_sig": beats_roar,
        }

    wins_raw = sum(1 for wk in workloads if summary[wk]["ewah_beats_raw_sig"])
    wins_roar = sum(1 for wk in workloads if summary[wk]["ewah_beats_roaring_sig"])
    if wins_raw == 3 and wins_roar == 3:
        verdict = "成立"
    elif wins_raw >= 2 and wins_roar >= 1:
        verdict = "有条件成立"
    elif wins_raw >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {"seeds": len(SEEDS), "universe_bits": UNIVERSE, "df": 11, "t_crit": T_CRIT, "verdict": verdict, "workloads": summary}
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, ax = plt.subplots(figsize=(8.6, 4.5), dpi=140)
    x = range(len(workloads))
    w = 0.2
    ax.bar([i - 1.5*w for i in x], [summary[k]["ewah_bytes_mean"] for k in workloads], width=w, label="EWAH-64", color="#0284c7")
    ax.bar([i - 0.5*w for i in x], [summary[k]["roaring_bytes_mean"] for k in workloads], width=w, label="Roaring-64K", color="#10b981")
    ax.bar([i + 0.5*w for i in x], [summary[k]["pure_rle_bytes_mean"] for k in workloads], width=w, label="Pure Bit-RLE", color="#f59e0b")
    ax.bar([i + 1.5*w for i in x], [summary[k]["raw_bytes_mean"] for k in workloads], width=w, label="Raw Bitset (8192 B)", color="#64748b")
    ax.set_yscale("log")
    ax.set_xticks(list(x))
    ax.set_xticklabels(["Clustered Bursts", "Sparse Uniform", "Dense Random"])
    ax.set_ylabel("Encoded Size (Bytes, log scale, lower is better)")
    ax.set_title(f"P11: EWAH-64 vs Roaring-64K vs Pure-RLE vs Raw (12 seeds, verdict={VERDICT_EN[verdict]})")
    ax.legend(frameon=False, ncol=2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(os.path.dirname(__file__), "benchmark_plot.png"))
    plt.close(fig)
    print(f"[PASS] P11 EWAH verdict={verdict}: " + ", ".join(f"{k}(EWAH={summary[k]['ewah_bytes_mean']}B vs Roar={summary[k]['roaring_bytes_mean']}B vs Raw={summary[k]['raw_bytes_mean']}B)" for k in workloads))

if __name__ == "__main__":
    main()
