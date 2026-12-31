#!/usr/bin/env python3
"""Exploratory R&D (P13): BNDM Bit-Parallel String Search vs BMH, KMP & Naive."""
import json, math, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7341, 7353))  # 12 seeds
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}

TEXT_LEN = 30000
PAT_LEN = 16

def bndm_search(text, pat):
    m = len(pat)
    n = len(text)
    if m == 0 or m > n:
        return [], 0
    B = {}
    for i, ch in enumerate(pat):
        B[ch] = B.get(ch, 0) | (1 << (m - 1 - i))
    full_bit = 1 << (m - 1)
    pos = 0
    matches = []
    probes = 0
    while pos <= n - m:
        j = m
        last = m
        D = (1 << m) - 1
        while D != 0:
            j -= 1
            probes += 1
            D &= B.get(text[pos + j], 0)
            if D & full_bit:
                if j > 0:
                    last = j
                else:
                    matches.append(pos)
            D = (D << 1) & ((1 << m) - 1)
        pos += last
    return matches, probes

def bmh_search(text, pat):
    m = len(pat)
    n = len(text)
    shift = {}
    for i in range(m - 1):
        shift[pat[i]] = m - 1 - i
    pos = 0
    matches = []
    probes = 0
    while pos <= n - m:
        j = m - 1
        while j >= 0:
            probes += 1
            if text[pos + j] == pat[j]:
                j -= 1
            else:
                break
        if j < 0:
            matches.append(pos)
        pos += shift.get(text[pos + m - 1], m)
    return matches, probes

def kmp_search(text, pat):
    m = len(pat)
    n = len(text)
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pat[i] != pat[k]:
            k = lps[k - 1]
        if pat[i] == pat[k]:
            k += 1
            lps[i] = k
    matches = []
    probes = 0
    q = 0
    for i in range(n):
        while q > 0:
            probes += 1
            if text[i] != pat[q]:
                q = lps[q - 1]
            else:
                break
        probes += 1
        if text[i] == pat[q]:
            q += 1
            if q == m:
                matches.append(i - m + 1)
                q = lps[q - 1]
    return matches, probes

def naive_search(text, pat):
    m = len(pat)
    n = len(text)
    matches = []
    probes = 0
    for i in range(n - m + 1):
        ok = True
        for j in range(m):
            probes += 1
            if text[i + j] != pat[j]:
                ok = False
                break
        if ok:
            matches.append(i)
    return matches, probes

def gen_corpus(regime, seed):
    rng = random.Random(seed)
    if regime == "ascii_random":
        alpha = "abcdefghijklmnopqrstuvwxyz0123456789"
        txt = "".join(rng.choice(alpha) for _ in range(TEXT_LEN))
        pat = "".join(rng.choice(alpha) for _ in range(PAT_LEN))
        # plant 5 occurrences
        pos_list = sorted(rng.sample(range(0, TEXT_LEN - PAT_LEN, PAT_LEN * 2), 5))
        tlist = list(txt)
        for p in pos_list:
            tlist[p:p+PAT_LEN] = list(pat)
        return "".join(tlist), pat
    elif regime == "dna_4char":
        alpha = "ACGT"
        txt = "".join(rng.choice(alpha) for _ in range(TEXT_LEN))
        pat = "".join(rng.choice(alpha) for _ in range(PAT_LEN))
        return txt, pat
    elif regime == "periodic_adversarial":
        # Binary text mostly 'a' with rare 'b' and pattern 'b' + 'a'*(m-1)
        tlist = ["a"] * TEXT_LEN
        for _ in range(TEXT_LEN // 200):
            tlist[rng.randrange(TEXT_LEN)] = "b"
        pat = "b" + "a" * (PAT_LEN - 1)
        return "".join(tlist), pat
    raise ValueError(regime)

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return mean_d, t_val, abs(t_val) > T_CRIT

def main():
    algos = [("BNDM", bndm_search), ("BMH", bmh_search), ("KMP", kmp_search), ("Naive", naive_search)]
    regimes = ["ascii_random", "dna_4char", "periodic_adversarial"]
    out = {"seeds": SEEDS, "text_len": TEXT_LEN, "pat_len": PAT_LEN, "t_crit": T_CRIT, "regimes": {}}

    for reg in regimes:
        data = {n: {"probes": [], "ms": []} for n, _ in algos}
        for seed in SEEDS:
            txt, pat = gen_corpus(reg, seed)
            ref_matches = None
            for name, fn in algos:
                t0 = time.perf_counter()
                m, p = fn(txt, pat)
                dt = (time.perf_counter() - t0) * 1000.0
                if ref_matches is None:
                    ref_matches = m
                else:
                    assert m == ref_matches, f"Mismatch {name} on {reg}: {len(m)} vs {len(ref_matches)}"
                data[name]["probes"].append(p)
                data[name]["ms"].append(dt)
        summary = {
            n: {
                "mean_probes": round(float(np.mean(data[n]["probes"])), 1),
                "std_probes": round(float(np.std(data[n]["probes"], ddof=1)), 1),
                "mean_ms": round(float(np.mean(data[n]["ms"])), 3),
            } for n, _ in algos
        }
        md_bmh, t_bmh, sig_bmh = paired_t(data["BNDM"]["probes"], data["BMH"]["probes"])
        md_kmp, t_kmp, sig_kmp = paired_t(data["BNDM"]["probes"], data["KMP"]["probes"])
        out["regimes"][reg] = {
            "summary": summary,
            "bndm_vs_bmh_probes": {"mean_diff": round(md_bmh, 1), "t_stat": round(t_bmh, 3), "significant": sig_bmh},
            "bndm_vs_kmp_probes": {"mean_diff": round(md_kmp, 1), "t_stat": round(t_kmp, 3), "significant": sig_kmp},
            "bndm_beats_all_probes": bool(md_bmh < 0 and sig_bmh and md_kmp < 0 and sig_kmp),
        }

    wins = [r for r in regimes if out["regimes"][r]["bndm_beats_all_probes"]]
    if len(wins) == len(regimes):
        verdict = "成立"
    elif len(wins) >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict
    out["bndm_win_regimes"] = wins

    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=150)
    names = [n for n, _ in algos]
    colors = ["#2563eb", "#f59e0b", "#10b981", "#94a3b8"]
    titles = ["ASCII-36 Random (m=16)", "DNA 4-Char Alphabet (m=16)", "Periodic Adversarial (b+a^15)"]
    for ax, reg, title in zip(axes, regimes, titles):
        means = [out["regimes"][reg]["summary"][n]["mean_probes"] / 1000.0 for n in names]
        stds = [out["regimes"][reg]["summary"][n]["std_probes"] / 1000.0 for n in names]
        bars = ax.bar(range(len(names)), means, yerr=stds, capsize=4, color=colors, alpha=0.88)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(names, fontsize=9.5)
        ax.set_ylabel("Character Probes (x1000)")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.1f}k", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P13 BNDM Bit-Parallel vs BMH/KMP/Naive (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 DONE | verdict={verdict} | wins={wins}")
    for reg in regimes:
        print(" ", reg, out["regimes"][reg]["bndm_vs_bmh_probes"], {k: v["mean_probes"] for k, v in out["regimes"][reg]["summary"].items()})

if __name__ == "__main__":
    main()
