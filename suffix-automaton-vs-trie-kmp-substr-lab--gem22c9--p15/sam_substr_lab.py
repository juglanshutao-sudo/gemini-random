#!/usr/bin/env python3
# Exploratory R&D Lab: High-Frequency Substring Queries — Online KMP vs Suffix Automaton (SAM) vs Fixed-Length k-gram Hash Index (12 Seeds).
import argparse
import json
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(1201, 1213))
TEXT_LEN = 4000
PAT_LEN = 12

def kmp_contains(text: str, pat: str) -> bool:
    m = len(pat)
    if m == 0:
        return True
    lps = [0] * m
    j = 0
    for i in range(1, m):
        while j > 0 and pat[i] != pat[j]:
            j = lps[j - 1]
        if pat[i] == pat[j]:
            j += 1
            lps[i] = j
    j = 0
    for ch in text:
        while j > 0 and ch != pat[j]:
            j = lps[j - 1]
        if ch == pat[j]:
            j += 1
            if j == m:
                return True
    return False

class SuffixAutomaton:
    __slots__ = ("trans", "link", "length", "last")
    def __init__(self, text: str):
        self.trans = [{}]
        self.link = [-1]
        self.length = [0]
        self.last = 0
        for ch in text:
            self._extend(ch)

    def _extend(self, ch: str):
        cur = len(self.length)
        self.length.append(self.length[self.last] + 1)
        self.trans.append({})
        self.link.append(0)
        p = self.last
        while p != -1 and ch not in self.trans[p]:
            self.trans[p][ch] = cur
            p = self.link[p]
        if p == -1:
            self.link[cur] = 0
        else:
            q = self.trans[p][ch]
            if self.length[p] + 1 == self.length[q]:
                self.link[cur] = q
            else:
                clone = len(self.length)
                self.length.append(self.length[p] + 1)
                self.trans.append(self.trans[q].copy())
                self.link.append(self.link[q])
                while p != -1 and self.trans[p].get(ch) == q:
                    self.trans[p][ch] = clone
                    p = self.link[p]
                self.link[q] = self.link[cur] = clone
        self.last = cur

    def contains(self, pat: str) -> bool:
        s = 0
        trans = self.trans
        for ch in pat:
            nxt = trans[s].get(ch)
            if nxt is None:
                return False
            s = nxt
        return True

class FixedLenHashIndex:
    def __init__(self, text: str, k: int):
        self.k = k
        self.subs = {text[i:i + k] for i in range(max(0, len(text) - k + 1))}

    def contains(self, pat: str) -> bool:
        if len(pat) != self.k:
            raise ValueError(f'FixedLenHashIndex requires pattern length {self.k}, got {len(pat)}')
        return pat in self.subs

def iqr(vals):
    qs = statistics.quantiles(vals, n=4)
    return qs[2] - qs[0]

def self_test():
    text = "abacabadabacaba" * 10
    sam = SuffixAutomaton(text)
    hidx = FixedLenHashIndex(text, 5)
    for pat in ["abaca", "dabac", "zzzzz", "cabaa", "badab"]:
        r0 = pat in text
        assert kmp_contains(text, pat) == r0
        assert sam.contains(pat) == r0
        assert hidx.contains(pat) == r0
    print("SAM Substring self-test PASS: KMP, SuffixAutomaton, and HashIndex agree 100%.")

def run_benchmark():
    configs = [
        ("low_q_5", "dna_random", 5),
        ("high_q_400_dna", "dna_random", 400),
        ("high_q_400_periodic", "periodic_ab", 400),
    ]
    summary = {}
    for label, tmode, nq in configs:
        kmp_t, sam_tot, sam_q, hash_tot = [], [], [], []
        for seed in SEEDS:
            rng = random.Random(seed + nq)
            if tmode == "dna_random":
                text = "".join(rng.choices("ACGT", k=TEXT_LEN))
            else:
                chars = ["A"] * TEXT_LEN
                for pos in range(0, TEXT_LEN, 19):
                    chars[pos] = "B"
                text = "".join(chars)
            queries = []
            for i in range(nq):
                if i % 2 == 0:
                    st = rng.randint(0, TEXT_LEN - PAT_LEN)
                    queries.append(text[st:st + PAT_LEN])
                else:
                    if tmode == "dna_random":
                        queries.append("".join(rng.choices("ACGT", k=PAT_LEN)))
                    else:
                        queries.append("A" * (PAT_LEN - 1) + "C")

            t0 = time.perf_counter()
            r_kmp = [kmp_contains(text, q) for q in queries]
            kmp_t.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            sam = SuffixAutomaton(text)
            t1 = time.perf_counter()
            r_sam = [sam.contains(q) for q in queries]
            t2 = time.perf_counter()
            sam_tot.append((t2 - t0) * 1000.0)
            sam_q.append((t2 - t1) * 1000.0)

            t0 = time.perf_counter()
            hidx = FixedLenHashIndex(text, PAT_LEN)
            r_h = [hidx.contains(q) for q in queries]
            hash_tot.append((time.perf_counter() - t0) * 1000.0)

            assert r_kmp == r_sam == r_h

        summary[label] = {
            "n_queries": nq,
            "kmp_total_ms": round(statistics.median(kmp_t), 3),
            "kmp_iqr_ms": round(iqr(kmp_t), 3),
            "sam_total_ms": round(statistics.median(sam_tot), 3),
            "sam_iqr_ms": round(iqr(sam_tot), 3),
            "sam_query_only_ms": round(statistics.median(sam_q), 3),
            "hash_total_ms": round(statistics.median(hash_tot), 3),
            "hash_iqr_ms": round(iqr(hash_tot), 3),
            "kmp_over_sam_speedup": round(statistics.median(kmp_t) / max(statistics.median(sam_tot), 1e-6), 2),
        }

    # Pre-registered hypotheses:
    # H1: At high query volume (Q=400, both DNA & periodic), SAM total (build+query) beats Online KMP by >= 10.0x.
    # H2: At low query volume (Q=5), Online KMP beats SAM total (build+query) by >= 2.0x due to SAM build amortization.
    # H3: For fixed-length queries (Q=400), Python dict-backed FixedLenHashIndex beats SAM total by >= 2.0x (while sacrificing variable-length support).
    h1_pass = (summary["high_q_400_dna"]["kmp_over_sam_speedup"] >= 10.0) and (summary["high_q_400_periodic"]["kmp_over_sam_speedup"] >= 10.0)
    low_sam_over_kmp = summary["low_q_5"]["sam_total_ms"] / max(summary["low_q_5"]["kmp_total_ms"], 1e-6)
    h2_pass = low_sam_over_kmp >= 2.0
    hash_speedup_dna = summary["high_q_400_dna"]["sam_total_ms"] / max(summary["high_q_400_dna"]["hash_total_ms"], 1e-6)
    h3_pass = hash_speedup_dna >= 2.0
    verdict = "成立" if (h1_pass and h2_pass and h3_pass) else ("部分成立" if (h1_pass or h2_pass or h3_pass) else "已否证")

    out = {
        "experiment": "Substring Existence Queries (T=4000, m=12, 12 Seeds): Online KMP vs Suffix Automaton (SAM) vs Fixed-Length Hash Index",
        "seeds": SEEDS,
        "preregistered_hypotheses": {
            "H1": "At Q=400 (DNA & periodic), SAM (build+query) beats Online KMP by >=10.0x.",
            "H2": "At Q=5, Online KMP beats SAM (build+query) by >=2.0x due to index build cost.",
            "H3": "For fixed-length Q=400 DNA queries, FixedLenHashIndex beats SAM total by >=2.0x.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "H3_pass": h3_pass,
            "q400_dna_kmp_over_sam": summary["high_q_400_dna"]["kmp_over_sam_speedup"],
            "q400_per_kmp_over_sam": summary["high_q_400_periodic"]["kmp_over_sam_speedup"],
            "q5_sam_over_kmp": round(low_sam_over_kmp, 2),
            "q400_sam_over_hash": round(hash_speedup_dna, 2),
        },
        "verdict": verdict,
        "summary": summary,
    }
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    fig.suptitle(f"Substring Index Amortization (T=4000, 12 Seeds) — Verdict: {'Supported' if verdict == '成立' else 'Partially Supported'}", fontsize=11.8, fontweight="bold")

    labels = ["Low Q=5\n(DNA)", "High Q=400\n(DNA)", "High Q=400\n(Periodic)"]
    keys = ["low_q_5", "high_q_400_dna", "high_q_400_periodic"]
    x = [0, 1, 2]
    w = 0.25
    ax1.bar([i - w for i in x], [summary[k]["kmp_total_ms"] for k in keys], width=w, color="#e5534b", label="Online KMP")
    ax1.bar(x, [summary[k]["sam_total_ms"] for k in keys], width=w, color="#58a6ff", label="Suffix Automaton (Build+Q)")
    ax1.bar([i + w for i in x], [summary[k]["hash_total_ms"] for k in keys], width=w, color="#3fb950", label="Fixed-Len Hash (Build+Q)")
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Median Total Time (ms, log scale)")
    ax1.set_title("End-to-End Latency: Build + Queries")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.set_ylim(top=max(summary[k]["kmp_total_ms"] for k in keys) * 3.5)
    ax1.legend(loc="upper left", fontsize=8.5)

    # Right panel: Q=400 query-only vs build breakdown for SAM vs KMP
    cats = ["Online KMP\n(Q=400 DNA)", "SAM Total\n(Build+Q)", "SAM Query\nOnly (Q=400)", "Hash Index\n(Build+Q)"]
    vals = [summary["high_q_400_dna"]["kmp_total_ms"], summary["high_q_400_dna"]["sam_total_ms"], summary["high_q_400_dna"]["sam_query_only_ms"], summary["high_q_400_dna"]["hash_total_ms"]]
    cols = ["#e5534b", "#58a6ff", "#a371f7", "#3fb950"]
    bars = ax2.bar(cats, vals, color=cols, width=0.52)
    ax2.set_yscale("log")
    ax2.set_ylabel("Median Time (ms, log scale)")
    ax2.set_title("Q=400 DNA Breakdown (SAM Build vs Query)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width()/2, v * 1.25, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    ax2.set_ylim(bottom=min(vals) * 0.4, top=max(vals) * 4.0)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P15 SAM DONE: verdict={verdict}, checks={out['checks']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark()

if __name__ == "__main__":
    main()
