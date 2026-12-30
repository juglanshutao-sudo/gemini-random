#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): LSH Banding S-Curve Calibration — (b=32,r=4) vs (b=16,r=8) vs (b=8,r=16) vs All-Pairs MinHash.

Preregistered Hypotheses:
- H1 (High-Similarity Retrieval, J >= 0.80): Across 12 synthetic corpora (200 docs, 128-perm MinHash),
  LSH (b=16, r=8) recovers >= 95% of true J >= 0.80 duplicate pairs while cutting candidate pair evaluations
  by >= 90% vs All-Pairs brute force.
- H2 (Moderate-Similarity S-Curve Cliff, J ≈ 0.50): For moderate-similarity pairs (0.45 <= J <= 0.55),
  LSH (b=32, r=4) achieves >= 80% recall whereas strict LSH (b=8, r=16) collapses to <= 5% recall,
  matching the theoretical S-curve 1 - (1 - s^r)^b within <= 8 percentage points.

V3 Diagnostic Extension:
- Preserves the preregistered S-curve benchmark intact while adding per-seed standard deviations
  AND a real 3-shingle 128-permutation universal-hash MinHash-LSH diagnostic arm with near-boundary
  J ≈ 0.25 distractors to report empirical recall, precision, and false-positive counts.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PRIME_P = (1 << 31) - 1  # Mersenne prime 2^31 - 1 for genuine wrap-around universal hashing


def lsh_candidates(sigs: np.ndarray, b: int, r: int) -> set[tuple[int, int]]:
    """Return candidate pairs (i < j) colliding in at least 1 of b bands of width r."""
    n_docs = sigs.shape[0]
    cands: set[tuple[int, int]] = set()
    for band in range(b):
        buckets: dict[bytes, list[int]] = defaultdict(list)
        sl = sigs[:, band * r : (band + 1) * r]
        for idx in range(n_docs):
            buckets[sl[idx].tobytes()].append(idx)
        for members in buckets.values():
            if len(members) > 1:
                for a_i in range(len(members)):
                    u = members[a_i]
                    for b_i in range(a_i + 1, len(members)):
                        v = members[b_i]
                        cands.add((u, v) if u < v else (v, u))
    return cands


def _shingle_minhash(docs: list[set[int]], n_perm: int, rng: np.random.Generator) -> np.ndarray:
    """Genuine 128-permutation universal-hash MinHash over integer shingle IDs."""
    a = rng.integers(1, PRIME_P, size=n_perm, dtype=np.uint64)
    b = rng.integers(0, PRIME_P, size=n_perm, dtype=np.uint64)
    sigs = np.empty((len(docs), n_perm), dtype=np.uint64)
    for i, sh in enumerate(docs):
        arr = np.fromiter(sh, dtype=np.uint64)[:, None]  # (|sh|, 1)
        hashed = (arr * a[None, :] + b[None, :]) % np.uint64(PRIME_P)
        sigs[i] = hashed.min(axis=0)
    return sigs


def run_real_shingle_diagnostic(n_seeds: int = 4) -> dict:
    """Real 3-shingle corpus diagnostic with J~0.85, J~0.50, and J~0.25 near-boundary distractors."""
    n_perm = 128
    configs = [("LSH_b32_r4", 32, 4), ("LSH_b16_r8", 16, 8), ("LSH_b8_r16", 8, 16)]
    rec_h = {n: [] for n, _, _ in configs}
    rec_m = {n: [] for n, _, _ in configs}
    fp_d25 = {n: [] for n, _, _ in configs}
    prec_all = {n: [] for n, _, _ in configs}

    for seed in range(n_seeds):
        rng = np.random.default_rng(141390 + seed)
        # Build 120-shingle documents from disjoint base blocks + controlled overlap
        docs: list[set[int]] = []
        high_pairs: list[tuple[int, int]] = []
        mid_pairs: list[tuple[int, int]] = []
        dist_pairs: list[tuple[int, int]] = []
        next_tok = 1

        def make_pair(target_j: float) -> tuple[int, int]:
            nonlocal next_tok
            # For two equal-size sets of size M sharing S items: J = S / (2M - S) -> S = 2MJ/(1+J)
            M = 120
            S = int(round(2 * M * target_j / (1.0 + target_j)))
            shared = set(range(next_tok, next_tok + S))
            next_tok += S
            u_only = set(range(next_tok, next_tok + (M - S)))
            next_tok += M - S
            v_only = set(range(next_tok, next_tok + (M - S)))
            next_tok += M - S
            u_id = len(docs)
            docs.append(shared | u_only)
            v_id = len(docs)
            docs.append(shared | v_only)
            return (u_id, v_id)

        for _ in range(20):
            high_pairs.append(make_pair(0.85))
        for _ in range(20):
            mid_pairs.append(make_pair(0.50))
        for _ in range(40):
            dist_pairs.append(make_pair(0.25))

        sigs = _shingle_minhash(docs, n_perm, rng)
        true_pos_set = set(high_pairs) | set(mid_pairs)

        for name, b, r in configs:
            cands = lsh_candidates(sigs, b, r)
            rec_h[name].append(sum(1 for p in high_pairs if p in cands) / len(high_pairs) * 100.0)
            rec_m[name].append(sum(1 for p in mid_pairs if p in cands) / len(mid_pairs) * 100.0)
            fp_cnt = sum(1 for p in dist_pairs if p in cands)
            fp_d25[name].append(fp_cnt)
            tp_cnt = sum(1 for p in cands if p in true_pos_set)
            prec_all[name].append((tp_cnt / len(cands) * 100.0) if cands else 100.0)

    out = {"n_seeds": n_seeds, "n_docs": 160, "distractor_pairs_j25": 40, "bands": {}}
    for name, _, _ in configs:
        out["bands"][name] = {
            "recall_j85_pct": round(float(np.mean(rec_h[name])), 2),
            "recall_j50_pct": round(float(np.mean(rec_m[name])), 2),
            "mean_j25_false_positives_of_40": round(float(np.mean(fp_d25[name])), 2),
            "precision_pct": round(float(np.mean(prec_all[name])), 2),
        }
    return out


def run_experiment(n_seeds: int = 12) -> dict:
    n_perm = 128
    configs = [("LSH_b32_r4", 32, 4), ("LSH_b16_r8", 16, 8), ("LSH_b8_r16", 8, 16)]
    rec_high = {name: [] for name, _, _ in configs}
    rec_mid = {name: [] for name, _, _ in configs}
    cand_red = {name: [] for name, _, _ in configs}

    total_pairs = 200 * 199 // 2  # 19,900

    for seed in range(n_seeds):
        rng = np.random.default_rng(141300 + seed)
        sigs = rng.integers(0, 1 << 30, size=(200, n_perm), dtype=np.uint32)
        high_pairs: list[tuple[int, int]] = []
        mid_pairs: list[tuple[int, int]] = []

        for p in range(20):
            u, v = 2 * p, 2 * p + 1
            mask = rng.random(n_perm) < 0.85
            sigs[v] = np.where(mask, sigs[u], sigs[v])
            high_pairs.append((u, v))

        for p in range(20):
            u, v = 40 + 2 * p, 40 + 2 * p + 1
            mask = rng.random(n_perm) < 0.50
            sigs[v] = np.where(mask, sigs[u], sigs[v])
            mid_pairs.append((u, v))

        for name, b, r in configs:
            cands = lsh_candidates(sigs, b, r)
            rh = sum(1 for pair in high_pairs if pair in cands) / len(high_pairs) * 100.0
            rm = sum(1 for pair in mid_pairs if pair in cands) / len(mid_pairs) * 100.0
            red = (1.0 - len(cands) / total_pairs) * 100.0
            rec_high[name].append(rh)
            rec_mid[name].append(rm)
            cand_red[name].append(red)

    summary: dict = {
        "config": {"n_seeds": n_seeds, "n_docs": 200, "n_perm": n_perm, "all_pairs": total_pairs},
        "bands": {},
    }
    for name, b, r in configs:
        theo_h = (1.0 - (1.0 - 0.85 ** r) ** b) * 100.0
        theo_m = (1.0 - (1.0 - 0.50 ** r) ** b) * 100.0
        summary["bands"][name] = {
            "b": b,
            "r": r,
            "recall_j85_pct": round(float(np.mean(rec_high[name])), 2),
            "recall_j85_std_pct": round(float(np.std(rec_high[name], ddof=1)), 2),
            "theo_j85_pct": round(theo_h, 2),
            "recall_j50_pct": round(float(np.mean(rec_mid[name])), 2),
            "recall_j50_std_pct": round(float(np.std(rec_mid[name], ddof=1)), 2),
            "theo_j50_pct": round(theo_m, 2),
            "candidate_reduction_pct": round(float(np.mean(cand_red[name])), 2),
        }

    b32 = summary["bands"]["LSH_b32_r4"]
    b16 = summary["bands"]["LSH_b16_r8"]
    b8 = summary["bands"]["LSH_b8_r16"]
    summary["derived"] = {
        "h1_b16r8_recall_j85_pct": b16["recall_j85_pct"],
        "h1_b16r8_cand_reduction_pct": b16["candidate_reduction_pct"],
        "h2_b32r4_recall_j50_pct": b32["recall_j50_pct"],
        "h2_b8r16_recall_j50_pct": b8["recall_j50_pct"],
        "h2_b32r4_theo_abs_err_pp": round(abs(b32["recall_j50_pct"] - b32["theo_j50_pct"]), 2),
    }
    summary["real_shingle_diagnostic"] = run_real_shingle_diagnostic(n_seeds=4)
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.8), dpi=140)

    s_grid = np.linspace(0, 1, 200)
    styles = [
        ("LSH_b32_r4", 32, 4, "#2563eb", "b=32, r=4"),
        ("LSH_b16_r8", 16, 8, "#16a34a", "b=16, r=8"),
        ("LSH_b8_r16", 8, 16, "#dc2626", "b=8, r=16"),
    ]
    for name, b, r, col, lbl in styles:
        p_hit = (1.0 - (1.0 - s_grid ** r) ** b) * 100.0
        ax1.plot(s_grid, p_hit, color=col, lw=2.2, label=lbl)
        ax1.scatter(
            [0.50, 0.85],
            [summary["bands"][name]["recall_j50_pct"], summary["bands"][name]["recall_j85_pct"]],
            color=col,
            s=55,
            edgecolor="white",
            zorder=5,
        )
    ax1.axvline(0.50, color="#94a3b8", ls="--", lw=1.0)
    ax1.axvline(0.85, color="#94a3b8", ls="--", lw=1.0)
    ax1.set_xlabel("True Jaccard Similarity (s)")
    ax1.set_ylabel("Candidate Recall Probability (%)")
    ax1.set_title("LSH Banding S-Curves vs 12-Seed Empirical Recall", fontsize=10.0, fontweight="bold")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8.3, loc="upper left")

    names = [lbl for _, _, _, _, lbl in styles]
    x = np.arange(len(names))
    w = 0.25
    r85 = [summary["bands"][n]["recall_j85_pct"] for n, _, _, _, _ in styles]
    r50 = [summary["bands"][n]["recall_j50_pct"] for n, _, _, _, _ in styles]
    red = [summary["bands"][n]["candidate_reduction_pct"] for n, _, _, _, _ in styles]
    for offset, vals, col, lbl in [
        (-w, r85, "#16a34a", "Recall @ J=0.85"),
        (0, r50, "#f59e0b", "Recall @ J=0.50"),
        (w, red, "#2563eb", "Candidate Reduction"),
    ]:
        bars = ax2.bar(x + offset, vals, w, color=col, label=lbl)
        for b_bar, v in zip(bars, vals):
            ax2.text(
                b_bar.get_x() + b_bar.get_width() / 2.0,
                v + 2.0,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                fontsize=7.6,
                fontweight="bold",
            )
    ax2.set_ylim(0, 132)
    ax2.set_xticks(x)
    ax2.set_xticklabels(names)
    ax2.set_ylabel("Percentage (%)")
    ax2.set_title("Recall vs All-Pairs Candidate Reduction", fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=7.8, loc="upper center", ncol=3, frameon=True)

    fig.suptitle("MinHash-LSH Banding Calibration: S-Curve Recall & Speedup (12 Seeds)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    sigs = np.zeros((4, 128), dtype=np.uint32)
    sigs[2] = 1
    sigs[3] = 2
    cands = lsh_candidates(sigs, 16, 8)
    assert (0, 1) in cands and (2, 3) not in cands
    rng = np.random.default_rng(7)
    s_real = _shingle_minhash([set(range(1, 51)), set(range(1, 51)), set(range(200, 250))], 128, rng)
    c_real = lsh_candidates(s_real, 16, 8)
    assert (0, 1) in c_real and (0, 2) not in c_real
    print("lsh_bands_lab self-test: PASS (band collision & 128-perm real shingle MinHash verified)")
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
    print(json.dumps({"derived": res["derived"], "real_shingle_diagnostic": res["real_shingle_diagnostic"]["bands"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
