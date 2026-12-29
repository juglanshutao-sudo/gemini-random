"""V2 Lossless Compression Benchmark: exact 3,200 B corpora, RLE0 BWT, stored-block fallback, 3-repeat median throughput."""
from __future__ import annotations
import csv
import json
import pathlib
import random
import statistics
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from compress_codecs import (
    shannon_entropy_bpb,
    compress_lz77_huff, decompress_lz77_huff,
    compress_bwt_mtf_huff, decompress_bwt_mtf_huff,
    compress_adaptive_arith, decompress_adaptive_arith,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
TARGET_BYTES = 3200


def build_corpora() -> dict[str, bytes]:
    rng = random.Random(7)
    prose = (
        b"Hamiltonian Monte Carlo exploits gradient information to explore high-dimensional "
        b"target distributions without random-walk diffusive behavior. Block-sorting compression "
        b"groups similar contexts together so move-to-front transforms produce runs of small indices. "
    ) * 20
    json_log = b"\n".join(
        f'{{"ts":"2026-12-30T04:{i%60:02d}:00Z","svc":"api-gw","status":{200 if i%9 else 503},"ms":{12 + (i*7)%45}}}'.encode()
        for i in range(60)
    )
    dna = b"".join(rng.choices([b"A", b"C", b"G", b"T", b"ACGTACGT"], weights=[2, 2, 2, 2, 3], k=1500))
    noise = bytes(rng.getrandbits(8) for _ in range(TARGET_BYTES))
    corpora = {
        "prose": prose[:TARGET_BYTES],
        "json_logs": json_log[:TARGET_BYTES],
        "dna_motif": dna[:TARGET_BYTES],
        "random_noise": noise[:TARGET_BYTES],
    }
    assert all(len(v) == TARGET_BYTES for v in corpora.values())
    return corpora


def run_all():
    corpora = build_corpora()
    pipelines = [
        ("LZ77+Huff", compress_lz77_huff, decompress_lz77_huff),
        ("BWT+MTF+RLE0+Huff", compress_bwt_mtf_huff, decompress_bwt_mtf_huff),
        ("AdaptiveArith", compress_adaptive_arith, decompress_adaptive_arith),
    ]
    rows = []
    for cname, data in corpora.items():
        h0 = shannon_entropy_bpb(data)
        for pname, enc, dec in pipelines:
            enc_times, dec_times = [], []
            comp = b""
            for _ in range(3):
                t0 = time.perf_counter()
                comp = enc(data)
                enc_times.append((time.perf_counter() - t0) * 1000.0)
                t0 = time.perf_counter()
                rec = dec(comp)
                dec_times.append((time.perf_counter() - t0) * 1000.0)
                assert rec == data
            enc_med = statistics.median(enc_times)
            dec_med = statistics.median(dec_times)
            bpb = 8.0 * len(comp) / len(data)
            rows.append({
                "corpus": cname,
                "pipeline": pname,
                "orig_bytes": len(data),
                "comp_bytes": len(comp),
                "ratio": round(len(data) / len(comp), 3),
                "bits_per_byte": round(bpb, 3),
                "h0_entropy_bpb": round(h0, 3),
                "enc_ms_median": round(enc_med, 2),
                "dec_ms_median": round(dec_med, 2),
                "enc_kib_per_s": round((len(data) / 1024.0) / (enc_med / 1000.0), 1),
            })

    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.7), dpi=140)
    cnames = list(corpora.keys())
    pnames = [p[0] for p in pipelines]
    colors = ["#2563eb", "#7c3aed", "#059669"]
    x = np.arange(len(cnames))
    w = 0.25

    for i, pname in enumerate(pnames):
        vals = [next(r["bits_per_byte"] for r in rows if r["corpus"] == cn and r["pipeline"] == pname) for cn in cnames]
        axes[0].bar(x + (i - 1) * w, vals, width=w, label=pname, color=colors[i])
    h0s = [shannon_entropy_bpb(corpora[cn]) for cn in cnames]
    axes[0].plot(x, h0s, "ko--", lw=1.2, label="Order-0 Entropy H0")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["English\nProse", "JSON\nLogs", "DNA\nMotifs", "Random\nNoise"], fontsize=9)
    axes[0].set_ylabel("Bits per Byte (Lower Better)")
    axes[0].set_title("Compression Rate (Stored-Block Fallback Caps Noise <=8.01)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    for i, pname in enumerate(pnames):
        vals = [next(r["enc_kib_per_s"] for r in rows if r["corpus"] == cn and r["pipeline"] == pname) for cn in cnames]
        axes[1].bar(x + (i - 1) * w, vals, width=w, label=pname, color=colors[i])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["English\nProse", "JSON\nLogs", "DNA\nMotifs", "Random\nNoise"], fontsize=9)
    axes[1].set_ylabel("Encode Throughput (KiB/s, Higher Better)")
    axes[1].set_title("Matched 3,200 B Throughput (3-Repeat Median)")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle("Lossless Compression V2 Benchmark (Exact 3,200 B Corpora + RLE0)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "compression_bench.png")
    plt.close(fig)
    print("P03 V2 complete:", len(rows), "rows")


if __name__ == "__main__":
    run_all()
