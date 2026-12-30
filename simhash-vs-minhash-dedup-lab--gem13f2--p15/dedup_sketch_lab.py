#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): Near-Duplicate Document Detection — MinHash (128-perm) vs SimHash (64-bit) vs Exact Jaccard.

Preregistered Hypotheses:
- H1 (Token-Mutation Near-Duplicates): Across 12 synthetic corpora (120 doc pairs/seed, 20% token replacement
  on positives, independent draws on negatives), 128-perm MinHash achieves F1 >= 0.90 at similarity threshold
  0.40 and outperforms 64-bit SimHash (at Hamming similarity >= 0.72) by >= +0.10 F1.
- H2 (Shared Boilerplate Injection Stress): When a 35% shared legal header/footer boilerplate is prepended to
  unrelated document pairs, 128-perm MinHash retains ROC-AUC >= 0.85 and outperforms 64-bit SimHash by >= +0.08 AUC.

V3 Upgrades:
- Fixes CRITICAL uint64 overflow in minhash_sig using Mersenne prime P = 2^31 - 1 (2147483647) with
  uniform A in [1, P-1], B in [0, P-1], and x = h % P so A*x + B < P^2 + P < 2^62 < 2^64 (exact 2-universal
  hashing with zero uint64 wraparound).
- Preserves preregistered fixed thresholds (0.40 / 0.72) for H1 evaluation while adding diagnostic
  mean_best_f1_oracle_thr and mean_pos_jaccard / mean_neg_jaccard to explain why 20% token mutation on
  3-shingles drops true Jaccard below 0.40 (~0.34).
- Moves left-panel plot legend to upper left so it never overlaps bars.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MERSENNE_P = np.uint64((1 << 31) - 1)  # 2,147,483,647


def shingles(tokens: list[str], k: int = 3) -> set[int]:
    out: set[int] = set()
    for i in range(max(1, len(tokens) - k + 1)):
        gram = " ".join(tokens[i : i + k]).encode("utf-8")
        h = int.from_bytes(hashlib.blake2b(gram, digest_size=8).digest(), "little")
        out.add(h)
    return out


def exact_jaccard(a: set[int], b: set[int]) -> float:
    return len(a & b) / max(1, len(a | b))


def minhash_sig(sh: set[int], A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Overflow-safe 2-universal MinHash mod P = 2^31 - 1 (A*x + B < 2^62 < 2^64)."""
    if not sh:
        return np.zeros(len(A), dtype=np.uint64)
    p_int = int(MERSENNE_P)
    arr = np.fromiter((h % p_int for h in sh), dtype=np.uint64)
    vals = (A[:, None] * arr[None, :] + B[:, None]) % MERSENNE_P
    return vals.min(axis=1)


def minhash_sim(s1: np.ndarray, s2: np.ndarray) -> float:
    return float(np.mean(s1 == s2))


def simhash_64(sh: set[int]) -> int:
    v = [0] * 64
    for h in sh:
        for bit in range(64):
            if (h >> bit) & 1:
                v[bit] += 1
            else:
                v[bit] -= 1
    fp = 0
    for bit in range(64):
        if v[bit] > 0:
            fp |= (1 << bit)
    return fp


def simhash_sim(f1: int, f2: int) -> float:
    ham = (f1 ^ f2).bit_count()
    return 1.0 - ham / 64.0


def roc_auc(labels: list[int], scores: list[float]) -> float:
    pos = [s for y, s in zip(labels, scores) if y == 1]
    neg = [s for y, s in zip(labels, scores) if y == 0]
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / max(1, len(pos) * len(neg))


def f1_at(labels: list[int], scores: list[float], thresh: float) -> float:
    tp = fp = fn = 0
    for y, s in zip(labels, scores):
        pred = 1 if s >= thresh else 0
        if pred == 1 and y == 1:
            tp += 1
        elif pred == 1 and y == 0:
            fp += 1
        elif pred == 0 and y == 1:
            fn += 1
    denom = 2 * tp + fp + fn
    return (2.0 * tp / denom) if denom else 0.0


def best_f1_oracle(labels: list[int], scores: list[float]) -> float:
    best = 0.0
    for thr in sorted(set(scores)):
        val = f1_at(labels, scores, thr)
        if val > best:
            best = val
    return best


def run_experiment(n_seeds: int = 12) -> dict:
    vocab = [f"w{i}" for i in range(600)]
    doc_len = 80
    n_pairs = 120  # 60 pos, 60 neg per seed
    n_perm = 128

    rng_h = np.random.default_rng(131599)
    A = rng_h.integers(1, int(MERSENNE_P), size=n_perm, dtype=np.uint64)
    B = rng_h.integers(0, int(MERSENNE_P), size=n_perm, dtype=np.uint64)

    regimes = ["token_mutation", "boilerplate_stress"]
    methods = ["Exact_Jaccard", "MinHash_128", "SimHash_64"]
    raw_f1 = {r: {m: [] for m in methods} for r in regimes}
    raw_best_f1 = {r: {m: [] for m in methods} for r in regimes}
    raw_auc = {r: {m: [] for m in methods} for r in regimes}
    pos_jacc = {r: [] for r in regimes}
    neg_jacc = {r: [] for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(131500 + seed)
        boilerplate = [f"legal_hdr_{i}" for i in range(28)]  # 35% of 80-token doc

        for reg in regimes:
            labels: list[int] = []
            sc = {m: [] for m in methods}
            for i in range(n_pairs):
                is_pos = i < (n_pairs // 2)
                d1 = list(rng.choice(vocab, size=doc_len))
                if is_pos:
                    d2 = d1.copy()
                    mut_idx = rng.choice(doc_len, size=int(doc_len * 0.20), replace=False)
                    for idx in mut_idx:
                        d2[int(idx)] = str(rng.choice(vocab))
                else:
                    d2 = list(rng.choice(vocab, size=doc_len))
                if reg == "boilerplate_stress":
                    d1 = boilerplate + d1
                    d2 = boilerplate + d2
                sh1, sh2 = shingles(d1), shingles(d2)
                ej = exact_jaccard(sh1, sh2)
                labels.append(1 if is_pos else 0)
                if is_pos:
                    pos_jacc[reg].append(ej)
                else:
                    neg_jacc[reg].append(ej)
                sc["Exact_Jaccard"].append(ej)
                sc["MinHash_128"].append(minhash_sim(minhash_sig(sh1, A, B), minhash_sig(sh2, A, B)))
                sc["SimHash_64"].append(simhash_sim(simhash_64(sh1), simhash_64(sh2)))

            for m, thr in [("Exact_Jaccard", 0.40), ("MinHash_128", 0.40), ("SimHash_64", 0.72)]:
                raw_f1[reg][m].append(f1_at(labels, sc[m], thr))
                raw_best_f1[reg][m].append(best_f1_oracle(labels, sc[m]))
                raw_auc[reg][m].append(roc_auc(labels, sc[m]))

    summary: dict = {"config": {"n_seeds": n_seeds, "pairs_per_seed": n_pairs, "n_perm": n_perm}, "regimes": {}}
    for reg in regimes:
        summary["regimes"][reg] = {
            m: {
                "mean_f1": round(float(np.mean(raw_f1[reg][m])), 4),
                "std_f1": round(float(np.std(raw_f1[reg][m], ddof=1)), 4),
                "mean_best_f1_oracle_thr": round(float(np.mean(raw_best_f1[reg][m])), 4),
                "mean_auc": round(float(np.mean(raw_auc[reg][m])), 4),
            }
            for m in methods
        }
        summary["regimes"][reg]["diagnostics"] = {
            "mean_pos_jaccard": round(float(np.mean(pos_jacc[reg])), 4),
            "mean_neg_jaccard": round(float(np.mean(neg_jacc[reg])), 4),
        }

    mh_f1 = summary["regimes"]["token_mutation"]["MinHash_128"]["mean_f1"]
    sh_f1 = summary["regimes"]["token_mutation"]["SimHash_64"]["mean_f1"]
    mh_auc = summary["regimes"]["boilerplate_stress"]["MinHash_128"]["mean_auc"]
    sh_auc = summary["regimes"]["boilerplate_stress"]["SimHash_64"]["mean_auc"]

    summary["derived"] = {
        "h1_minhash_f1_mutation": mh_f1,
        "h1_minhash_minus_simhash_f1": round(mh_f1 - sh_f1, 4),
        "h2_minhash_auc_boilerplate": mh_auc,
        "h2_minhash_minus_simhash_auc_boilerplate": round(mh_auc - sh_auc, 4),
        "diag_mutation_mean_pos_jaccard": summary["regimes"]["token_mutation"]["diagnostics"]["mean_pos_jaccard"],
        "diag_mutation_minhash_oracle_f1": summary["regimes"]["token_mutation"]["MinHash_128"]["mean_best_f1_oracle_thr"],
        "diag_mutation_simhash_oracle_f1": summary["regimes"]["token_mutation"]["SimHash_64"]["mean_best_f1_oracle_thr"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    regimes = ["token_mutation", "boilerplate_stress"]
    r_lbl = ["20% Token Mutation\n(Clean Pairs)", "35% Shared Boilerplate\n(Injection Stress)"]
    methods = [("Exact_Jaccard", "#16a34a", "Exact Jaccard"), ("MinHash_128", "#2563eb", "MinHash (128-perm)"), ("SimHash_64", "#dc2626", "SimHash (64-bit)")]
    x = np.arange(len(regimes))
    w = 0.25
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.8), dpi=140)
    for idx, (m, col, lbl) in enumerate(methods):
        f1s = [summary["regimes"][r][m]["mean_f1"] for r in regimes]
        aucs = [summary["regimes"][r][m]["mean_auc"] for r in regimes]
        b1 = ax1.bar(x + (idx - 1) * w, f1s, w, color=col, label=lbl)
        for b, v in zip(b1, f1s):
            ax1.text(b.get_x() + b.get_width() / 2.0, v + 0.02, f"{v:.3f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
        b2 = ax2.bar(x + (idx - 1) * w, aucs, w, color=col, label=lbl)
        for b, v in zip(b2, aucs):
            ax2.text(b.get_x() + b.get_width() / 2.0, v + 0.02, f"{v:.3f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")

    ax1.set_ylim(0, 1.25)
    ax1.set_xticks(x)
    ax1.set_xticklabels(r_lbl)
    ax1.set_ylabel("F1 Score (Preregistered Fixed Threshold)")
    ax1.set_title("Near-Duplicate F1 (Thresholded: 0.40 / 0.72)", fontsize=10.0, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8.2, loc="upper left")

    ax2.set_ylim(0, 1.22)
    ax2.set_xticks(x)
    ax2.set_xticklabels(r_lbl)
    ax2.set_ylabel("ROC-AUC (Threshold-Free)")
    ax2.set_title("Ranking Separation (ROC-AUC)", fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8.2, loc="lower left")

    fig.suptitle("Near-Duplicate Detection: Exact Jaccard vs MinHash (128) vs SimHash (64-bit) (12 Seeds, V3)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    s1 = shingles([f"t{i}" for i in range(40)])
    s2 = shingles([f"t{i}" for i in range(36)] + ["x1", "x2", "x3", "x4"])
    rng_h = np.random.default_rng(131599)
    A = rng_h.integers(1, int(MERSENNE_P), size=128, dtype=np.uint64)
    B = rng_h.integers(0, int(MERSENNE_P), size=128, dtype=np.uint64)
    ej = exact_jaccard(s1, s2)
    mh = minhash_sim(minhash_sig(s1, A, B), minhash_sig(s2, A, B))
    sh = simhash_sim(simhash_64(s1), simhash_64(s2))
    assert ej > 0.70 and sh > 0.65 and abs(mh - ej) < 0.10, f"Unbiasedness check failed: ej={ej}, mh={mh}"
    print(f"dedup_sketch_lab self-test: PASS (exact_jaccard={ej:.3f}, minhash={mh:.3f}, simhash={sh:.3f})")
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
