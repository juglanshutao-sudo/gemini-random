#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Lossless Entropy Coding Redundancy —
Static Huffman vs Streaming rANS (Asymmetric Numeral Systems) vs Shannon Entropy Bound vs Fixed-Width.

Preregistered Hypotheses:
- H1 (Heavily Skewed 4-Symbol Stream, p=[0.85, 0.10, 0.04, 0.01], N=20,000, 12 seeds):
  Streaming 12-bit quantized rANS achieves <= 0.03 bits/symbol redundancy above empirical Shannon
  entropy H, cutting total compressed size by >= 20% vs Static Huffman (which hits the >= 1.0 bit/sym
  prefix-code floor).
- H2 (16-Symbol Zipfian Text-Like Stream, N=20,000, 12 seeds): Both Static Huffman and rANS stay
  within <= 0.08 bits/symbol of Shannon entropy H, with rANS cutting Huffman's redundancy gap by >= 60%.
"""
from __future__ import annotations

import argparse
import heapq
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def empirical_entropy(counts: np.ndarray) -> float:
    tot = float(np.sum(counts))
    p = counts[counts > 0] / tot
    return float(-np.sum(p * np.log2(p)))


def huffman_code_lengths(counts: np.ndarray) -> dict[int, int]:
    heap: list[tuple[int, int, object]] = []
    uid = 0
    for sym, c in enumerate(counts.tolist()):
        if c > 0:
            heapq.heappush(heap, (int(c), uid, sym))
            uid += 1
    if len(heap) == 1:
        return {int(heap[0][2]): 1}
    while len(heap) > 1:
        c1, _, n1 = heapq.heappop(heap)
        c2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (c1 + c2, uid, (n1, n2)))
        uid += 1
    lengths: dict[int, int] = {}

    def walk(node: object, depth: int) -> None:
        if isinstance(node, int):
            lengths[node] = depth
        else:
            walk(node[0], depth + 1)
            walk(node[1], depth + 1)

    walk(heap[0][2], 0)
    return lengths


def quantize_rans_freqs(counts: np.ndarray, M_bits: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """Quantize symbol frequencies to sum exactly to M = 1 << M_bits (every nonzero sym >= 1)."""
    M = 1 << M_bits
    tot = float(np.sum(counts))
    freqs = np.zeros(len(counts), dtype=np.int64)
    active = np.where(counts > 0)[0]
    raw = counts[active] / tot * M
    q = np.maximum(1, np.floor(raw).astype(np.int64))
    diff = M - int(np.sum(q))
    if diff > 0:
        order = np.argsort(-(raw - np.floor(raw)))
        for idx in order[:diff]:
            q[idx] += 1
    elif diff < 0:
        order = np.argsort(raw - np.floor(raw))
        rem = -diff
        for idx in order:
            if rem == 0:
                break
            if q[idx] > 1:
                take = min(rem, int(q[idx]) - 1)
                q[idx] -= take
                rem -= take
    freqs[active] = q
    cum = np.zeros(len(counts), dtype=np.int64)
    running = 0
    for i in range(len(counts)):
        cum[i] = running
        running += int(freqs[i])
    assert running == M
    return freqs, cum


def rans_encode_decode_bits(seq: np.ndarray, freqs: np.ndarray, cum: np.ndarray, M_bits: int = 12) -> tuple[int, bool]:
    """Genuine streaming byte-renormalized rANS encoder + full round-trip decoder verification."""
    M = 1 << M_bits
    L = 1 << 23  # lower renormalization bound
    x = L
    out_bytes: list[int] = []
    f_list = freqs.tolist()
    c_list = cum.tolist()
    for sym in reversed(seq.tolist()):
        fs = f_list[sym]
        cs = c_list[sym]
        x_max = ((L >> M_bits) << 8) * fs
        while x >= x_max:
            out_bytes.append(x & 0xFF)
            x >>= 8
        x = ((x // fs) << M_bits) + (x % fs) + cs

    # Total compressed payload bits: emitted bytes + 4-byte final state x
    total_bits = len(out_bytes) * 8 + 32

    sym_table = np.empty(M, dtype=np.int64)
    for s, (fs, cs) in enumerate(zip(f_list, c_list)):
        if fs > 0:
            sym_table[cs : cs + fs] = s
    sym_tbl_list = sym_table.tolist()

    dec = []
    mask = M - 1
    dx = x
    stream_copy = list(out_bytes)
    for _ in range(len(seq)):
        slot = dx & mask
        s = sym_tbl_list[slot]
        dec.append(s)
        dx = f_list[s] * (dx >> M_bits) + slot - c_list[s]
        while dx < L and stream_copy:
            dx = (dx << 8) | stream_copy.pop()

    roundtrip_ok = (dx == L) and (len(stream_copy) == 0) and (dec == seq.tolist())
    return total_bits, roundtrip_ok


def run_experiment(n_seeds: int = 12) -> dict:
    N = 20000
    zipf16 = np.array([1.0 / ((i + 1) ** 1.1) for i in range(16)], dtype=np.float64)
    zipf16 /= zipf16.sum()
    regimes = [
        ("skewed_4sym", np.array([0.85, 0.10, 0.04, 0.01]), 2.0),
        ("zipf_16sym", zipf16, 4.0),
    ]
    summary: dict = {
        "config": {
            "n_seeds": n_seeds,
            "N": N,
            "rans_M_bits": 12,
            "header_note": "Payload bps excludes static model headers; header_est_bps reports K*4/N (canonical Huffman) and K*12/N (12-bit rANS frequency table).",
        },
        "regimes": {},
    }

    for rname, probs, fixed_bps in regimes:
        K = len(probs)
        ent_list, huf_list, rans_list = [], [], []
        all_ok = True
        for seed in range(n_seeds):
            rng = np.random.default_rng(151300 + seed)
            seq = rng.choice(K, size=N, p=probs)
            counts = np.bincount(seq, minlength=K)
            H = empirical_entropy(counts)
            hlens = huffman_code_lengths(counts)
            huf_bits = sum(int(counts[s]) * hlens[s] for s in hlens)
            freqs, cum = quantize_rans_freqs(counts, M_bits=12)
            rans_bits, ok = rans_encode_decode_bits(seq, freqs, cum, M_bits=12)
            all_ok = all_ok and ok
            ent_list.append(H)
            huf_list.append(huf_bits / N)
            rans_list.append(rans_bits / N)

        m_H = float(np.mean(ent_list))
        m_huf = float(np.mean(huf_list))
        m_rans = float(np.mean(rans_list))
        huf_hdr_bps = (K * 4.0) / N
        rans_hdr_bps = (K * 12.0) / N
        summary["regimes"][rname] = {
            "shannon_H_bps": round(m_H, 4),
            "huffman_bps": round(m_huf, 4),
            "huffman_std_bps": round(float(np.std(huf_list, ddof=1)), 4),
            "rans_bps": round(m_rans, 4),
            "rans_std_bps": round(float(np.std(rans_list, ddof=1)), 4),
            "fixed_width_bps": fixed_bps,
            "huffman_redundancy_bps": round(m_huf - m_H, 4),
            "rans_redundancy_bps": round(m_rans - m_H, 4),
            "huffman_header_est_bps": round(huf_hdr_bps, 4),
            "rans_header_est_bps": round(rans_hdr_bps, 4),
            "rans_lossless_roundtrip_all_seeds": all_ok,
        }

    r1 = summary["regimes"]["skewed_4sym"]
    r2 = summary["regimes"]["zipf_16sym"]
    summary["derived"] = {
        "h1_skewed_rans_redundancy_bps": r1["rans_redundancy_bps"],
        "h1_skewed_rans_size_cut_vs_huffman_pct": round((1.0 - r1["rans_bps"] / r1["huffman_bps"]) * 100.0, 2),
        "h2_zipf16_huffman_redundancy_bps": r2["huffman_redundancy_bps"],
        "h2_zipf16_rans_redundancy_bps": r2["rans_redundancy_bps"],
        "h2_zipf16_rans_gap_cut_vs_huffman_pct": round((1.0 - r2["rans_redundancy_bps"] / max(1e-9, r2["huffman_redundancy_bps"])) * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    regimes = ["skewed_4sym", "zipf_16sym"]
    r_lbls = ["Skewed 4-Sym\n(p0 = 0.85)", "Zipf 16-Sym\n(Text-Like)"]
    x = np.arange(len(regimes))
    w = 0.22
    series = [
        ("shannon_H_bps", "#0f172a", "Shannon H (Bound)"),
        ("rans_bps", "#16a34a", "Streaming rANS (12b)"),
        ("huffman_bps", "#2563eb", "Static Huffman"),
        ("fixed_width_bps", "#94a3b8", "Fixed-Width"),
    ]
    max_y1 = 0.0
    for idx, (k, col, lbl) in enumerate(series):
        ys = [summary["regimes"][r][k] for r in regimes]
        max_y1 = max(max_y1, max(ys))
        bars = ax1.bar(x + (idx - 1.5) * w, ys, w, color=col, label=lbl)
        for b, y in zip(bars, ys):
            ax1.text(b.get_x() + b.get_width() / 2, y + 0.07, f"{y:.2f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_ylim(0, max_y1 * 1.24)
    ax1.set_xticks(x)
    ax1.set_xticklabels(r_lbls)
    ax1.set_ylabel("Bits per Symbol")
    ax1.set_title("Compressed Rate vs Shannon Entropy Bound", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=7.8, loc="upper left")

    w2 = 0.30
    r_huf = [summary["regimes"][r]["huffman_redundancy_bps"] for r in regimes]
    r_ans = [summary["regimes"][r]["rans_redundancy_bps"] for r in regimes]
    b_h = ax2.bar(x - w2 / 2, r_huf, w2, color="#2563eb", label="Static Huffman Redundancy")
    b_a = ax2.bar(x + w2 / 2, r_ans, w2, color="#16a34a", label="Streaming rANS Redundancy")
    mx2 = max(max(r_huf), max(r_ans))
    for bars, vals in [(b_h, r_huf), (b_a, r_ans)]:
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + mx2 * 0.03, f"{v:.4f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax2.set_ylim(0, mx2 * 1.26)
    ax2.set_xticks(x)
    ax2.set_xticklabels(r_lbls)
    ax2.set_ylabel("Redundancy Above H (bits/symbol)")
    ax2.set_title("Coding Overhead Above Shannon Entropy", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8.0, loc="upper right")

    fig.suptitle("Entropy Coding Benchmark: Static Huffman vs Streaming rANS (12 Seeds, Lossless Verified)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(15)
    seq = rng.choice(4, size=1000, p=[0.85, 0.10, 0.04, 0.01])
    counts = np.bincount(seq, minlength=4)
    freqs, cum = quantize_rans_freqs(counts, 12)
    bits, ok = rans_encode_decode_bits(seq, freqs, cum, 12)
    assert ok, "rANS lossless roundtrip failed!"
    assert bits / len(seq) < 0.85, f"rANS rate too high: {bits / len(seq)}"
    print(f"entropy_coding_lab self-test: PASS (rANS lossless roundtrip=True, rate={bits/len(seq):.4f} bps)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
