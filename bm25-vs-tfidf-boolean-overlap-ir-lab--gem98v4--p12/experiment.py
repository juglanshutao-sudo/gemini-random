#!/usr/bin/env python3
"""Exploratory R&D (P12 / gem98v4): Okapi BM25 vs TF-IDF Cosine vs Raw TF vs Boolean Jaccard.

Evaluates 4 lexical IR rankers across 12 seeds in two corpus regimes:
  1) heterogeneous_len: document lengths span 25–420 tokens (long noisy docs + concise relevant docs)
  2) uniform_len: all documents fixed at ~90 tokens
Measures NDCG@10, MAP@10, and MRR@10 on 36 multi-term queries per seed.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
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


def generate_corpus(rng: random.Random, regime: str, n_docs: int = 240, n_topics: int = 12):
    # Vocabulary: 12 topics * 15 topic terms + 80 shared background/boilerplate terms
    topic_vocab = [[f"t{t}_w{w}" for w in range(15)] for t in range(n_topics)]
    bg_vocab = [f"bg_{w}" for w in range(80)]

    docs: list[Counter[str]] = []
    doc_lens: list[int] = []
    doc_topics: list[int] = []
    doc_focus: list[float] = []

    for i in range(n_docs):
        topic = i % n_topics
        if regime == "heterogeneous_len":
            # Half concise high-signal docs, half long verbose/spammy mixed-topic docs
            if rng.random() < 0.45:
                length = rng.randint(25, 65)
                focus = rng.uniform(0.55, 0.80)
            else:
                length = rng.randint(180, 420)
                focus = rng.uniform(0.18, 0.45)
        else:
            length = rng.randint(85, 95)
            focus = rng.uniform(0.35, 0.70)

        tokens: list[str] = []
        t_terms = topic_vocab[topic]
        # Sometimes inject bursty single-term repetition in verbose docs
        burst_term = rng.choice(t_terms) if (regime == "heterogeneous_len" and length > 180 and rng.random() < 0.5) else None
        for _ in range(length):
            r = rng.random()
            if burst_term and r < 0.12:
                tokens.append(burst_term)
            elif r < focus:
                # Zipf-like skew within topic
                idx = min(14, int(rng.expovariate(0.35)))
                tokens.append(t_terms[idx])
            else:
                if rng.random() < 0.75:
                    tokens.append(rng.choice(bg_vocab))
                else:
                    other_t = rng.randrange(n_topics)
                    tokens.append(rng.choice(topic_vocab[other_t]))

        docs.append(Counter(tokens))
        doc_lens.append(length)
        doc_topics.append(topic)
        doc_focus.append(focus)

    # Generate 36 queries (3 per topic) with graded relevance based on topic match + query term coverage + signal density
    queries: list[tuple[list[str], dict[int, int]]] = []
    for t in range(n_topics):
        for _ in range(3):
            q_terms = rng.sample(topic_vocab[t][:10], 4)
            q_set = set(q_terms)
            rels: dict[int, int] = {}
            for d_idx in range(n_docs):
                if doc_topics[d_idx] == t:
                    cov = sum(1 for qt in q_set if docs[d_idx][qt] > 0)
                    if cov >= 3 and doc_focus[d_idx] >= 0.45:
                        rels[d_idx] = 2
                    elif cov >= 2:
                        rels[d_idx] = 1
            queries.append((q_terms, rels))
    return docs, doc_lens, queries


def ndcg_at_k(ranked_ids: list[int], rels: dict[int, int], k: int = 10) -> float:
    dcg = 0.0
    for rank, d_id in enumerate(ranked_ids[:k], start=1):
        rel = rels.get(d_id, 0)
        if rel > 0:
            dcg += (2 ** rel - 1) / math.log2(rank + 1)
    ideal_rels = sorted(rels.values(), reverse=True)[:k]
    idcg = sum((2 ** r - 1) / math.log2(rank + 1) for rank, r in enumerate(ideal_rels, start=1))
    return dcg / idcg if idcg > 0 else 0.0


def mrr_at_k(ranked_ids: list[int], rels: dict[int, int], k: int = 10) -> float:
    for rank, d_id in enumerate(ranked_ids[:k], start=1):
        if rels.get(d_id, 0) > 0:
            return 1.0 / rank
    return 0.0


def map_at_k(ranked_ids: list[int], rels: dict[int, int], k: int = 10) -> float:
    n_rel = sum(1 for v in rels.values() if v > 0)
    if n_rel == 0:
        return 0.0
    hits = 0
    prec_sum = 0.0
    for rank, d_id in enumerate(ranked_ids[:k], start=1):
        if rels.get(d_id, 0) > 0:
            hits += 1
            prec_sum += hits / rank
    return prec_sum / min(n_rel, k)


def evaluate_regime(seed: int, regime: str) -> dict[str, dict[str, float]]:
    rng = random.Random(seed * 31 + (1 if regime == "heterogeneous_len" else 2))
    docs, doc_lens, queries = generate_corpus(rng, regime)
    n_docs = len(docs)
    avgdl = sum(doc_lens) / n_docs

    # Document frequencies
    df: Counter[str] = Counter()
    for d in docs:
        for term in d:
            df[term] += 1

    idf_bm25 = {t: math.log((n_docs - c + 0.5) / (c + 0.5) + 1.0) for t, c in df.items()}
    idf_tfidf = {t: math.log((n_docs + 1.0) / (c + 1.0)) + 1.0 for t, c in df.items()}

    # Precompute L2 norms for TF-IDF Cosine
    doc_norms: list[float] = []
    for d in docs:
        s = 0.0
        for term, cnt in d.items():
            w = (1.0 + math.log(cnt)) * idf_tfidf[term]
            s += w * w
        doc_norms.append(math.sqrt(s) if s > 0 else 1.0)

    k1, b = 1.5, 0.75
    methods = ["Okapi_BM25", "TFIDF_Cosine", "Raw_TF_Sum", "Boolean_Jaccard"]
    ndcgs = {m: [] for m in methods}
    maps = {m: [] for m in methods}
    mrrs = {m: [] for m in methods}

    for q_terms, rels in queries:
        if not rels:
            continue
        q_set = set(q_terms)

        scores_bm25 = []
        scores_tfidf = []
        scores_rawtf = []
        scores_jacc = []

        for idx, d in enumerate(docs):
            dl = doc_lens[idx]
            s_bm = 0.0
            s_tf = 0.0
            s_raw = 0.0
            inter = 0
            for qt in q_terms:
                cnt = d.get(qt, 0)
                if cnt > 0:
                    inter += 1
                    s_raw += cnt
                    s_bm += idf_bm25.get(qt, 0.0) * (cnt * (k1 + 1.0)) / (cnt + k1 * (1.0 - b + b * dl / avgdl))
                    s_tf += ((1.0 + math.log(cnt)) * idf_tfidf.get(qt, 0.0)) * idf_tfidf.get(qt, 0.0)
            scores_bm25.append((s_bm, idx))
            scores_tfidf.append((s_tf / doc_norms[idx], idx))
            scores_rawtf.append((s_raw, idx))
            union = len(q_set) + len(d) - inter
            scores_jacc.append((inter / union if union > 0 else 0.0, idx))

        for m, sc in [
            ("Okapi_BM25", scores_bm25),
            ("TFIDF_Cosine", scores_tfidf),
            ("Raw_TF_Sum", scores_rawtf),
            ("Boolean_Jaccard", scores_jacc),
        ]:
            sc.sort(key=lambda x: (-x[0], x[1]))
            ranked = [idx for _, idx in sc]
            ndcgs[m].append(ndcg_at_k(ranked, rels, 10))
            maps[m].append(map_at_k(ranked, rels, 10))
            mrrs[m].append(mrr_at_k(ranked, rels, 10))

    return {
        m: {
            "ndcg10": float(np.mean(ndcgs[m])),
            "map10": float(np.mean(maps[m])),
            "mrr10": float(np.mean(mrrs[m])),
        }
        for m in methods
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["Okapi_BM25", "TFIDF_Cosine", "Raw_TF_Sum", "Boolean_Jaccard"]
    regimes = ["heterogeneous_len", "uniform_len"]
    raw = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        for r in regimes:
            res = evaluate_regime(seed, r)
            for m in methods:
                raw[r][m].append({"seed": seed, **res[m]})

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            rows = raw[r][m]
            summary[r][m] = {
                "ndcg10_mean": float(np.mean([x["ndcg10"] for x in rows])),
                "ndcg10_sd": float(np.std([x["ndcg10"] for x in rows], ddof=1)),
                "map10_mean": float(np.mean([x["map10"] for x in rows])),
                "map10_sd": float(np.std([x["map10"] for x in rows], ddof=1)),
                "mrr10_mean": float(np.mean([x["mrr10"] for x in rows])),
                "mrr10_sd": float(np.std([x["mrr10"] for x in rows], ddof=1)),
            }

    tests = {
        "H1_bm25_beats_tfidf_hetero_ndcg": paired_t_df11([
            raw["heterogeneous_len"]["Okapi_BM25"][i]["ndcg10"] - raw["heterogeneous_len"]["TFIDF_Cosine"][i]["ndcg10"]
            for i in range(len(SEEDS))
        ]),
        "H2_bm25_beats_rawtf_hetero_ndcg": paired_t_df11([
            raw["heterogeneous_len"]["Okapi_BM25"][i]["ndcg10"] - raw["heterogeneous_len"]["Raw_TF_Sum"][i]["ndcg10"]
            for i in range(len(SEEDS))
        ]),
        "H3_bm25_beats_jaccard_hetero_ndcg": paired_t_df11([
            raw["heterogeneous_len"]["Okapi_BM25"][i]["ndcg10"] - raw["heterogeneous_len"]["Boolean_Jaccard"][i]["ndcg10"]
            for i in range(len(SEEDS))
        ]),
        "H4_bm25_vs_tfidf_uniform_ndcg": paired_t_df11([
            raw["uniform_len"]["Okapi_BM25"][i]["ndcg10"] - raw["uniform_len"]["TFIDF_Cosine"][i]["ndcg10"]
            for i in range(len(SEEDS))
        ]),
    }

    h1 = tests["H1_bm25_beats_tfidf_hetero_ndcg"]["significant_p05"] and tests["H1_bm25_beats_tfidf_hetero_ndcg"]["mean_diff"] > 0
    h2 = tests["H2_bm25_beats_rawtf_hetero_ndcg"]["significant_p05"] and tests["H2_bm25_beats_rawtf_hetero_ndcg"]["mean_diff"] > 0
    h3 = tests["H3_bm25_beats_jaccard_hetero_ndcg"]["significant_p05"] and tests["H3_bm25_beats_jaccard_hetero_ndcg"]["mean_diff"] > 0

    if h1 and h2 and h3:
        verdict = "成立"
    elif h2 and (h1 or h3):
        verdict = "有条件成立"
    elif h1 or h3:
        verdict = "部分成立"
    else:
        # BM25 lost to BOTH normalized baselines (TF-IDF Cosine and Boolean Jaccard) in primary regime
        verdict = "已否证"

    results = {
        "experiment": "P12_bm25_vs_tfidf_rawtf_boolean_ir",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    labels = ["Okapi\nBM25", "TF-IDF\nCosine", "Raw TF\nSum", "Boolean\nJaccard"]
    x = np.arange(len(methods))
    w = 0.36

    for idx, (metric, ylabel, title) in enumerate([
        ("ndcg10", "NDCG@10 (12-seed mean ± SD)", "Ranking Quality: NDCG@10"),
        ("map10", "MAP@10 (12-seed mean ± SD)", "Average Precision Quality: MAP@10"),
    ]):
        v_het = [summary["heterogeneous_len"][m][f"{metric}_mean"] for m in methods]
        e_het = [summary["heterogeneous_len"][m][f"{metric}_sd"] for m in methods]
        v_uni = [summary["uniform_len"][m][f"{metric}_mean"] for m in methods]
        e_uni = [summary["uniform_len"][m][f"{metric}_sd"] for m in methods]
        axes[idx].bar(x - w / 2, v_het, w, yerr=e_het, capsize=3, label="Heterogeneous Lengths (25–420)", color="#2563eb", alpha=0.9)
        axes[idx].bar(x + w / 2, v_uni, w, yerr=e_uni, capsize=3, label="Uniform Lengths (~90)", color="#10b981", alpha=0.9)
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(labels, fontsize=9)
        axes[idx].set_ylim(0, 1.18)
        axes[idx].set_ylabel(ylabel)
        axes[idx].set_title(title)
        axes[idx].legend(loc="upper center", ncol=2, frameon=False, fontsize=8.0)
        axes[idx].grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"P12 Lexical IR Benchmark (12 Seeds, df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P12 DONE: verdict={verdict} | H1_t={tests['H1_bm25_beats_tfidf_hetero_ndcg']['t_stat']:.2f} H2_t={tests['H2_bm25_beats_rawtf_hetero_ndcg']['t_stat']:.2f} H3_t={tests['H3_bm25_beats_jaccard_hetero_ndcg']['t_stat']:.2f}")


if __name__ == "__main__":
    main()
