#!/usr/bin/env python3
"""Exploratory R&D (P11 / gem98v4): Myers O(ND) vs Patience vs DP-LCS vs Greedy Window Diff.

Tests falsifiable hypotheses on edit distance (SES), hunk fragmentation (readability),
and runtime across 12 reproducible seeds in two regimes:
  1) low_edit: 5% localized edits on 180-line code-like documents
  2) high_refactor: 20% scattered edits + 3 moved function blocks + repeated boilerplate lines
"""

from __future__ import annotations

import json
import math
import random
import time
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))  # 12 seeds
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}


def paired_t_df11(diffs: list[float]) -> dict[str, float | bool]:
    n = len(diffs)
    assert n == 12
    mean_d = sum(diffs) / n
    var_d = sum((x - mean_d) ** 2 for x in diffs) / (n - 1)
    if var_d <= 1e-18:
        deterministic = abs(mean_d) > 1e-15
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": math.inf if deterministic else 0.0,
            "significant_p05": deterministic,
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def make_code_doc(rng: random.Random, n_blocks: int = 18) -> list[str]:
    lines: list[str] = []
    for b in range(n_blocks):
        lines.append(f"def block_{b}(ctx, state):")
        lines.append("    if not ctx:")
        lines.append("        return None")
        body_len = rng.randint(4, 7)
        for j in range(body_len):
            op = rng.choice(["acc += val", "state.push(x)", "res = compute(a, b)", "log_event(tag)"])
            lines.append(f"    # b{b}_s{j}: {op}")
        lines.append("    return res")
        lines.append("")
    return lines


def mutate_doc(doc: list[str], rng: random.Random, regime: str) -> list[str]:
    out = list(doc)
    if regime == "low_edit":
        n_ops = max(3, int(len(out) * 0.05))
        for k in range(n_ops):
            op = rng.choice(["ins", "del", "mod"])
            idx = rng.randrange(len(out))
            if op == "ins":
                out.insert(idx, f"    # inserted_low_{k}_{rng.randint(10,99)}")
            elif op == "del" and len(out) > 10:
                out.pop(idx)
            else:
                out[idx] = f"    # modified_low_{k}_{rng.randint(10,99)}"
    else:
        # High refactor: move 3 whole function blocks + 25% scattered edits
        # Identify block boundaries by `def block_`
        starts = [i for i, ln in enumerate(out) if ln.startswith("def block_")]
        blocks: list[list[str]] = []
        for idx, st in enumerate(starts):
            en = starts[idx + 1] if idx + 1 < len(starts) else len(out)
            blocks.append(out[st:en])
        if len(blocks) >= 6:
            for _ in range(3):
                i = rng.randrange(len(blocks))
                blk = blocks.pop(i)
                j = rng.randrange(len(blocks) + 1)
                blocks.insert(j, blk)
        out = [ln for blk in blocks for ln in blk]
        n_ops = max(10, int(len(out) * 0.20))
        for k in range(n_ops):
            op = rng.choice(["ins", "del", "mod"])
            idx = rng.randrange(len(out))
            if op == "ins":
                out.insert(idx, f"    # refact_ins_{k}_{rng.randint(10,99)}")
            elif op == "del" and len(out) > 10:
                out.pop(idx)
            else:
                out[idx] = f"    # refact_mod_{k}_{rng.randint(10,99)}"
    return out


def _count_ops_and_hunks(ops: list[tuple[str, str]]) -> tuple[int, int]:
    ses = sum(1 for kind, _ in ops if kind != "=")
    hunks = 0
    in_hunk = False
    for kind, _ in ops:
        if kind != "=":
            if not in_hunk:
                hunks += 1
                in_hunk = True
        else:
            in_hunk = False
    return ses, hunks


def myers_diff(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    n, m = len(a), len(b)
    max_d = n + m
    v: dict[int, int] = {1: 0}
    trace: list[dict[int, int]] = []
    for d in range(max_d + 1):
        trace.append(dict(v))
        for k in range(-d, d + 1, 2):
            if k == -d or (k != d and v.get(k - 1, -1) < v.get(k + 1, -1)):
                x = v.get(k + 1, 0)
            else:
                x = v.get(k - 1, 0) + 1
            y = x - k
            while x < n and y < m and a[x] == b[y]:
                x += 1
                y += 1
            v[k] = x
            if x >= n and y >= m:
                # Backtrack
                ops: list[tuple[str, str]] = []
                cx, cy = n, m
                for step in range(d, 0, -1):
                    prev_v = trace[step]
                    ck = cx - cy
                    if ck == -step or (ck != step and prev_v.get(ck - 1, -1) < prev_v.get(ck + 1, -1)):
                        prev_k = ck + 1
                    else:
                        prev_k = ck - 1
                    prev_x = prev_v.get(prev_k, 0)
                    prev_y = prev_x - prev_k
                    while cx > prev_x and cy > prev_y:
                        ops.append(("=", a[cx - 1]))
                        cx -= 1
                        cy -= 1
                    if cx == prev_x:
                        ops.append(("+", b[cy - 1]))
                        cy -= 1
                    else:
                        ops.append(("-", a[cx - 1]))
                        cx -= 1
                while cx > 0 and cy > 0:
                    ops.append(("=", a[cx - 1]))
                    cx -= 1
                    cy -= 1
                ops.reverse()
                return ops
    return []


def dp_lcs_diff(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row = dp[i]
        nxt = dp[i + 1]
        ai = a[i]
        for j in range(m - 1, -1, -1):
            if ai == b[j]:
                row[j] = nxt[j + 1] + 1
            else:
                v1 = nxt[j]
                v2 = row[j + 1]
                row[j] = v1 if v1 >= v2 else v2
    ops: list[tuple[str, str]] = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            ops.append(("=", a[i]))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            ops.append(("-", a[i]))
            i += 1
        else:
            ops.append(("+", b[j]))
            j += 1
    while i < n:
        ops.append(("-", a[i]))
        i += 1
    while j < m:
        ops.append(("+", b[j]))
        j += 1
    return ops


def _patience_anchors(a: list[str], b: list[str]) -> list[tuple[int, int]]:
    ca = Counter(a)
    cb = Counter(b)
    b_pos = {ln: idx for idx, ln in enumerate(b) if cb[ln] == 1}
    pairs: list[tuple[int, int]] = []
    for i, ln in enumerate(a):
        if ca[ln] == 1 and ln in b_pos:
            pairs.append((i, b_pos[ln]))
    if not pairs:
        return []
    # Patience sorting LIS on second element
    tails: list[int] = []
    tail_idx: list[int] = []
    prev = [-1] * len(pairs)
    import bisect
    for idx, (_, j) in enumerate(pairs):
        pos = bisect.bisect_left(tails, j)
        if pos == len(tails):
            tails.append(j)
            tail_idx.append(idx)
        else:
            tails[pos] = j
            tail_idx[pos] = idx
        if pos > 0:
            prev[idx] = tail_idx[pos - 1]
    lis: list[tuple[int, int]] = []
    cur = tail_idx[-1]
    while cur != -1:
        lis.append(pairs[cur])
        cur = prev[cur]
    lis.reverse()
    return lis


def patience_diff(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    if not a:
        return [("+", x) for x in b]
    if not b:
        return [("-", x) for x in a]
    # Strip common prefix/suffix
    lo = 0
    while lo < len(a) and lo < len(b) and a[lo] == b[lo]:
        lo += 1
    hi_a, hi_b = len(a), len(b)
    while hi_a > lo and hi_b > lo and a[hi_a - 1] == b[hi_b - 1]:
        hi_a -= 1
        hi_b -= 1
    prefix = [("=", a[i]) for i in range(lo)]
    suffix = [("=", a[i]) for i in range(hi_a, len(a))]
    sub_a, sub_b = a[lo:hi_a], b[lo:hi_b]
    if not sub_a or not sub_b:
        mid = [("-", x) for x in sub_a] + [("+", x) for x in sub_b]
        return prefix + mid + suffix
    anchors = _patience_anchors(sub_a, sub_b)
    if not anchors:
        return prefix + myers_diff(sub_a, sub_b) + suffix
    mid_ops: list[tuple[str, str]] = []
    pa = pb = 0
    for ai, bi in anchors:
        mid_ops.extend(patience_diff(sub_a[pa:ai], sub_b[pb:bi]))
        mid_ops.append(("=", sub_a[ai]))
        pa, pb = ai + 1, bi + 1
    mid_ops.extend(patience_diff(sub_a[pa:], sub_b[pb:]))
    return prefix + mid_ops + suffix


def greedy_window_diff(a: list[str], b: list[str], window: int = 8) -> list[tuple[str, str]]:
    ops: list[tuple[str, str]] = []
    i = j = 0
    n, m = len(a), len(b)
    while i < n and j < m:
        if a[i] == b[j]:
            ops.append(("=", a[i]))
            i += 1
            j += 1
            continue
        best = None
        for d in range(1, window + 1):
            if j + d < m and a[i] == b[j + d]:
                best = ("ins", d)
                break
            if i + d < n and a[i + d] == b[j]:
                best = ("del", d)
                break
        if best is None:
            ops.append(("-", a[i]))
            ops.append(("+", b[j]))
            i += 1
            j += 1
        elif best[0] == "ins":
            for _ in range(best[1]):
                ops.append(("+", b[j]))
                j += 1
        else:
            for _ in range(best[1]):
                ops.append(("-", a[i]))
                i += 1
    while i < n:
        ops.append(("-", a[i]))
        i += 1
    while j < m:
        ops.append(("+", b[j]))
        j += 1
    return ops


def verify_patch(a: list[str], b: list[str], ops: list[tuple[str, str]]) -> None:
    rec_a = [ln for k, ln in ops if k in ("=", "-")]
    rec_b = [ln for k, ln in ops if k in ("=", "+")]
    assert rec_a == a and rec_b == b, "Diff reconstruction failed!"


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    algos = {
        "Myers_O_ND": myers_diff,
        "Patience_Diff": patience_diff,
        "DP_LCS_Standard": dp_lcs_diff,
        "Greedy_Window8": greedy_window_diff,
    }
    regimes = ["low_edit", "high_refactor"]
    raw: dict[str, dict[str, list[dict[str, float]]]] = {
        r: {name: [] for name in algos} for r in regimes
    }

    # Warmup pass to avoid cold-start timing jitter on first seed
    _warm_doc = make_code_doc(random.Random(999), n_blocks=18)
    _warm_mut = mutate_doc(_warm_doc, random.Random(9991), "low_edit")
    for _fn in algos.values():
        _fn(_warm_doc, _warm_mut)

    for seed in SEEDS:
        rng = random.Random(seed)
        base_doc = make_code_doc(rng, n_blocks=18)
        for regime in regimes:
            mut_doc = mutate_doc(base_doc, random.Random(seed * 10 + (1 if regime == "low_edit" else 2)), regime)
            for name, fn in algos.items():
                reps = []
                ops = []
                for _ in range(3):
                    t0 = time.perf_counter()
                    ops = fn(base_doc, mut_doc)
                    reps.append((time.perf_counter() - t0) * 1000.0)
                elapsed_ms = float(np.median(reps))
                verify_patch(base_doc, mut_doc, ops)
                ses, hunks = _count_ops_and_hunks(ops)
                raw[regime][name].append({"seed": seed, "ses": ses, "hunks": hunks, "runtime_ms": elapsed_ms})

    summary: dict[str, dict[str, dict[str, float]]] = {}
    for regime in regimes:
        summary[regime] = {}
        for name in algos:
            rows = raw[regime][name]
            summary[regime][name] = {
                "ses_mean": float(np.mean([x["ses"] for x in rows])),
                "ses_sd": float(np.std([x["ses"] for x in rows], ddof=1)),
                "hunks_mean": float(np.mean([x["hunks"] for x in rows])),
                "hunks_sd": float(np.std([x["hunks"] for x in rows], ddof=1)),
                "runtime_ms_mean": float(np.mean([x["runtime_ms"] for x in rows])),
                "runtime_ms_sd": float(np.std([x["runtime_ms"] for x in rows], ddof=1)),
            }

    # Paired t-tests (df=11)
    tests = {
        "H1_myers_faster_than_dp_low_edit": paired_t_df11([
            raw["low_edit"]["DP_LCS_Standard"][i]["runtime_ms"] - raw["low_edit"]["Myers_O_ND"][i]["runtime_ms"]
            for i in range(len(SEEDS))
        ]),
        "H2_myers_equals_dp_ses_low_edit": paired_t_df11([
            raw["low_edit"]["Myers_O_ND"][i]["ses"] - raw["low_edit"]["DP_LCS_Standard"][i]["ses"]
            for i in range(len(SEEDS))
        ]),
        "H3_patience_fewer_hunks_than_myers_high_refactor": paired_t_df11([
            raw["high_refactor"]["Myers_O_ND"][i]["hunks"] - raw["high_refactor"]["Patience_Diff"][i]["hunks"]
            for i in range(len(SEEDS))
        ]),
        "H4_myers_lower_ses_than_greedy_high_refactor": paired_t_df11([
            raw["high_refactor"]["Greedy_Window8"][i]["ses"] - raw["high_refactor"]["Myers_O_ND"][i]["ses"]
            for i in range(len(SEEDS))
        ]),
    }

    h1_pass = tests["H1_myers_faster_than_dp_low_edit"]["significant_p05"] and tests["H1_myers_faster_than_dp_low_edit"]["mean_diff"] > 0
    h2_exact = abs(tests["H2_myers_equals_dp_ses_low_edit"]["mean_diff"]) < 1e-12
    h3_pass = tests["H3_patience_fewer_hunks_than_myers_high_refactor"]["significant_p05"] and tests["H3_patience_fewer_hunks_than_myers_high_refactor"]["mean_diff"] > 0
    h4_pass = tests["H4_myers_lower_ses_than_greedy_high_refactor"]["significant_p05"] and tests["H4_myers_lower_ses_than_greedy_high_refactor"]["mean_diff"] > 0

    if h1_pass and h2_exact and h3_pass and h4_pass:
        verdict = "成立"
    elif h1_pass and h2_exact and h4_pass:
        verdict = "有条件成立"
    elif h1_pass or h4_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "P11_myers_vs_patience_dp_lcs_greedy_diff",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
        "hypothesis_flags": {
            "h1_myers_faster_low_edit": bool(h1_pass),
            "h2_myers_exact_ses": bool(h2_exact),
            "h3_patience_fewer_hunks_refactor": bool(h3_pass),
            "h4_myers_beats_greedy_ses": bool(h4_pass),
        },
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Plot 2-panel comparison
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    names = list(algos.keys())
    labels = ["Myers\nO(ND)", "Patience\nDiff", "DP-LCS\nO(NM)", "Greedy\nWin-8"]
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    x = np.arange(len(names))
    w = 0.36

    # Panel 1: Runtime (ms) in low_edit vs high_refactor
    rt_low = [summary["low_edit"][n]["runtime_ms_mean"] for n in names]
    rt_low_sd = [summary["low_edit"][n]["runtime_ms_sd"] for n in names]
    rt_hi = [summary["high_refactor"][n]["runtime_ms_mean"] for n in names]
    rt_hi_sd = [summary["high_refactor"][n]["runtime_ms_sd"] for n in names]

    rt_low_err = [[min(m, s) for m, s in zip(rt_low, rt_low_sd)], rt_low_sd]
    rt_hi_err = [[min(m, s) for m, s in zip(rt_hi, rt_hi_sd)], rt_hi_sd]
    axes[0].bar(x - w / 2, rt_low, w, yerr=rt_low_err, capsize=3, label="Low Edit (5%)", color="#3b82f6", alpha=0.9)
    axes[0].bar(x + w / 2, rt_hi, w, yerr=rt_hi_err, capsize=3, label="High Refactor (Moved Blocks)", color="#f97316", alpha=0.9)
    axes[0].set_ylim(bottom=0)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=9)
    axes[0].set_ylabel("Runtime (ms, 12-seed mean ± SD)")
    axes[0].set_title("Diff Execution Runtime by Edit Regime")
    axes[0].legend(frameon=False, fontsize=8.5)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)

    # Panel 2: High Refactor SES & Hunks
    ses_hi = [summary["high_refactor"][n]["ses_mean"] for n in names]
    ses_hi_sd = [summary["high_refactor"][n]["ses_sd"] for n in names]
    hunk_hi = [summary["high_refactor"][n]["hunks_mean"] for n in names]
    hunk_hi_sd = [summary["high_refactor"][n]["hunks_sd"] for n in names]

    axes[1].bar(x - w / 2, ses_hi, w, yerr=ses_hi_sd, capsize=3, label="Edit Distance (SES)", color="#0ea5e9", alpha=0.9)
    axes[1].bar(x + w / 2, hunk_hi, w, yerr=hunk_hi_sd, capsize=3, label="Diff Hunk Count", color="#8b5cf6", alpha=0.9)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, fontsize=9)
    axes[1].set_ylabel("Count (12-seed mean ± SD)")
    axes[1].set_title("High-Refactor Quality: Edit Distance vs Hunks")
    axes[1].legend(frameon=False, fontsize=8.5)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"P11 Diff Benchmark (12 Seeds, df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P11 DONE: verdict={verdict} | H1_t={tests['H1_myers_faster_than_dp_low_edit']['t_stat']:.2f} H3_t={tests['H3_patience_fewer_hunks_than_myers_high_refactor']['t_stat']:.2f} H4_t={tests['H4_myers_lower_ses_than_greedy_high_refactor']['t_stat']:.2f}")


if __name__ == "__main__":
    main()
