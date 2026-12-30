#!/usr/bin/env python3
"""Exploratory R&D Lab P15 (Batch 28): Rank Aggregation & Social Choice Rules Benchmark (12 Seeds).

Compares 4 social choice / rank aggregation rules on M=6 candidates across 12 seeds (V=61 voters):
  - Plurality (top-1 votes only)
  - Borda Count (linear positional score M-1..0)
  - Copeland (pairwise majority win-loss score)
  - Kemeny-Young (exact maximum-likelihood ranking minimizing total Kendall-tau distance over all 6!=720 permutations)

Regimes:
  - mallows_clean: Noisy Mallows-like ballot profile around ground truth ranking [0, 1, 2, 3, 4, 5].
  - clone_attack: Candidate 0 is true Condorcet winner (exact 34 vs 27 bloc), while losing bloc injects 3 clones of candidate 1
    ranked right below candidate 1 to inflate Borda score (classic Borda clone manipulation).

Preregistered Hypotheses:
  H1 (Mallows Clean): KemenyYoung and Borda achieve Kendall-tau >= 0.80 with ground truth and beat Plurality.
  H2 (Clone Manipulation): Copeland and KemenyYoung recover the true Condorcet winner at a higher rate than Borda.
  H3 (Runtime): KemenyYoung is faster than Borda on M=6 candidates.
"""
import argparse, itertools, json, random, statistics, sys, time
from pathlib import Path

SEEDS = list(range(2801, 2813))
M_CANDS = 6
V_VOTERS = 61


def gen_mallows_profile(seed: int):
    rng = random.Random(seed)
    truth = list(range(M_CANDS))
    ballots = []
    # Mallows-like random utility model (Plackett-Luce / Thurstone Gaussian noise around true scores)
    base_u = [5.0, 4.0, 3.0, 2.0, 1.0, 0.0]
    for _ in range(V_VOTERS):
        noisy = [(base_u[c] + rng.gauss(0.0, 1.35), c) for c in truth]
        noisy.sort(reverse=True)
        ballots.append([c for _, c in noisy])
    return ballots, truth


def gen_clone_attack_profile(seed: int):
    """Exact 34-vs-27 (55.7% vs 44.3%) majority split: 34 voters prefer Condorcet winner 0 first
    (0 > 1 > 2 > 3 > 4 > 5 with minor tail jitter), while 27 voters prefer 1 > 2 > 3 > 4 > 5 > 0.
    Candidate 0 is guaranteed to be the true Condorcet winner in every seed (34 > 27), yet Borda
    systematically hands victory to candidate 1 via clone inflation (score ~271 vs 170)."""
    rng = random.Random(seed)
    ballots = []
    for _ in range(34):
        tail = [1, 2, 3, 4, 5]
        if rng.random() < 0.25:
            i = rng.randint(0, 3)
            tail[i], tail[i + 1] = tail[i + 1], tail[i]
        ballots.append([0] + tail)
    for _ in range(V_VOTERS - 34):
        ballots.append([1, 2, 3, 4, 5, 0])
    rng.shuffle(ballots)
    return ballots, 0  # guaranteed true Condorcet winner is 0


def pairwise_matrix(ballots):
    pw = [[0] * M_CANDS for _ in range(M_CANDS)]
    for b in ballots:
        pos = {c: i for i, c in enumerate(b)}
        for i in range(M_CANDS):
            for j in range(M_CANDS):
                if i != j and pos[i] < pos[j]:
                    pw[i][j] += 1
    return pw


def agg_plurality(ballots):
    cnt = [0] * M_CANDS
    for b in ballots:
        cnt[b[0]] += 1
    return sorted(range(M_CANDS), key=lambda c: (-cnt[c], c))


def agg_borda(ballots):
    sc = [0] * M_CANDS
    for b in ballots:
        for idx, c in enumerate(b):
            sc[c] += (M_CANDS - 1 - idx)
    return sorted(range(M_CANDS), key=lambda c: (-sc[c], c))


def agg_copeland(ballots):
    pw = pairwise_matrix(ballots)
    sc = [0.0] * M_CANDS
    for i in range(M_CANDS):
        for j in range(M_CANDS):
            if i == j:
                continue
            if pw[i][j] > pw[j][i]:
                sc[i] += 1.0
            elif pw[i][j] == pw[j][i]:
                sc[i] += 0.5
    return sorted(range(M_CANDS), key=lambda c: (-sc[c], c))


def agg_kemeny(ballots):
    pw = pairwise_matrix(ballots)
    best_score = -1
    best_perm = list(range(M_CANDS))
    for perm in itertools.permutations(range(M_CANDS)):
        s = 0
        for i in range(M_CANDS):
            pi = perm[i]
            for j in range(i + 1, M_CANDS):
                s += pw[pi][perm[j]]
        if s > best_score:
            best_score = s
            best_perm = list(perm)
    return best_perm


def kendall_tau(r1, r2) -> float:
    p1 = {c: i for i, c in enumerate(r1)}
    p2 = {c: i for i, c in enumerate(r2)}
    conc, disc = 0, 0
    for i in range(M_CANDS):
        for j in range(i + 1, M_CANDS):
            s1 = p1[i] < p1[j]
            s2 = p2[i] < p2[j]
            if s1 == s2:
                conc += 1
            else:
                disc += 1
    total = M_CANDS * (M_CANDS - 1) / 2.0
    return (conc - disc) / total


def run_self_test() -> int:
    # Unanimous ballots must be recovered identically by all 4 rules
    ballots = [[2, 0, 4, 1, 5, 3]] * 11
    for fn in (agg_borda, agg_copeland, agg_kemeny):
        assert fn(ballots) == [2, 0, 4, 1, 5, 3]
    assert agg_plurality(ballots)[0] == 2
    print("[PASS] P15 rank aggregation self-test passed (unanimous recovery verified).")
    return 0


def run_benchmark():
    algos = [
        ("Plurality", agg_plurality),
        ("Borda", agg_borda),
        ("Copeland", agg_copeland),
        ("KemenyYoung", agg_kemeny),
    ]
    summary = {"mallows_clean": {}, "clone_attack": {}}

    for name, fn in algos:
        taus, ms_m = [], []
        for sd in SEEDS:
            ballots, truth = gen_mallows_profile(sd)
            t0 = time.perf_counter()
            pred = fn(ballots)
            ms_m.append((time.perf_counter() - t0) * 1000.0)
            taus.append(kendall_tau(truth, pred))
        summary["mallows_clean"][name] = {
            "tau_mean": round(statistics.mean(taus), 4),
            "tau_std": round(statistics.stdev(taus), 4),
            "time_ms_mean": round(statistics.mean(ms_m), 3),
        }

        hits = []
        for sd in SEEDS:
            ballots, cw = gen_clone_attack_profile(sd)
            pred = fn(ballots)
            hits.append(1.0 if pred[0] == cw else 0.0)
        summary["clone_attack"][name] = {
            "condorcet_hit_rate": round(statistics.mean(hits), 4),
        }

    k_tau = summary["mallows_clean"]["KemenyYoung"]["tau_mean"]
    b_tau = summary["mallows_clean"]["Borda"]["tau_mean"]
    p_tau = summary["mallows_clean"]["Plurality"]["tau_mean"]

    h1 = (k_tau >= 0.80) and (b_tau >= 0.80) and (k_tau > p_tau) and (b_tau > p_tau)
    h2 = (
        summary["clone_attack"]["Copeland"]["condorcet_hit_rate"] > summary["clone_attack"]["Borda"]["condorcet_hit_rate"]
        and summary["clone_attack"]["KemenyYoung"]["condorcet_hit_rate"] > summary["clone_attack"]["Borda"]["condorcet_hit_rate"]
    )
    h3 = summary["mallows_clean"]["KemenyYoung"]["time_ms_mean"] < summary["mallows_clean"]["Borda"]["time_ms_mean"]

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-28c5",
        "project_id": "rank-agg-plurality-borda-copeland-kemeny-lab--gem28c5--p15",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_kemeny_borda_plurality_tau": [k_tau, b_tau, p_tau],
            "H1_pass": h1,
            "H2_clone_hit_copeland_kemeny_borda": [
                summary["clone_attack"]["Copeland"]["condorcet_hit_rate"],
                summary["clone_attack"]["KemenyYoung"]["condorcet_hit_rate"],
                summary["clone_attack"]["Borda"]["condorcet_hit_rate"],
            ],
            "H2_pass": h2,
            "H3_kemeny_vs_borda_ms": [
                summary["mallows_clean"]["KemenyYoung"]["time_ms_mean"],
                summary["mallows_clean"]["Borda"]["time_ms_mean"],
            ],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [a[0] for a in algos]
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)

    vals1 = [summary["mallows_clean"][n]["tau_mean"] for n in names]
    stds1 = [summary["mallows_clean"][n]["tau_std"] for n in names]
    bars1 = axes[0].bar(names, vals1, yerr=stds1, capsize=4, color=colors, edgecolor="#0f172a")
    axes[0].set_title("Noisy Mallows Profile (Kendall-tau)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Kendall-tau Correlation")
    axes[0].set_ylim(0, 1.15)
    axes[0].grid(axis="y", alpha=0.3)
    for b, v in zip(bars1, vals1):
        axes[0].text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)

    vals2 = [summary["clone_attack"][n]["condorcet_hit_rate"] * 100.0 for n in names]
    bars2 = axes[1].bar(names, vals2, color=colors, edgecolor="#0f172a")
    axes[1].set_title("Clone Manipulation Attack (Condorcet Hit %)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("True Condorcet Winner Hit Rate (%)")
    axes[1].set_ylim(0, 115)
    axes[1].grid(axis="y", alpha=0.3)
    for b, v in zip(bars2, vals2):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 2.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=9)

    fig.suptitle("Rank Aggregation & Social Choice Benchmark (12 Seeds, M=6, V=61)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P15] Verdict={verdict} | H1={h1} (K={k_tau:.3f}, B={b_tau:.3f}, P={p_tau:.3f}) H2={h2} H3={h3}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
