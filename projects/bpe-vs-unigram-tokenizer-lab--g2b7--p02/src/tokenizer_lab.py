#!/usr/bin/env python3
"""
P02: Pure-Python BPE vs Unigram LM (EM + Viterbi) Subword Tokenizer Benchmark
Gemini Random Batch 20261230-g2b7
"""
from __future__ import annotations

import json
import math
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

WS = "\u2581"  # SentencePiece-style visible whitespace marker


def normalize_corpus(text: str) -> str:
    return text.replace(" ", WS)


def denormalize_corpus(text: str) -> str:
    return text.replace(WS, " ")


def pretokenize_words(text: str) -> List[str]:
    """Shared deterministic pre-tokenizer for both BPE and Unigram (eliminates whitespace confounding)."""
    norm = normalize_corpus(text)
    chunks = re.findall(r"\u2581+[^\u2581\n]*|[^\u2581\n]+|\n", norm)
    return chunks


class PureBPE:
    def __init__(self) -> None:
        self.merges: List[Tuple[str, str]] = []
        self.merge_ranks: Dict[Tuple[str, str], int] = {}
        self.vocab: List[str] = []

    def train(self, texts: Sequence[str], target_vocab_size: int = 256) -> float:
        t0 = time.perf_counter()
        word_counts = Counter()
        for t in texts:
            for w in pretokenize_words(t):
                word_counts[tuple(w)] += 1

        base_chars = sorted({ch for w in word_counts for ch in w})
        self.vocab = list(base_chars)
        self.merges = []
        self.merge_ranks = {}

        while len(self.vocab) < target_vocab_size:
            pair_counts: Counter[Tuple[str, str]] = Counter()
            for sym_tuple, freq in word_counts.items():
                if len(sym_tuple) < 2:
                    continue
                for a, b in zip(sym_tuple, sym_tuple[1:]):
                    pair_counts[(a, b)] += freq
            if not pair_counts:
                break
            best_pair, best_freq = pair_counts.most_common(1)[0]
            if best_freq < 2:
                break
            merged = best_pair[0] + best_pair[1]
            self.merge_ranks[best_pair] = len(self.merges)
            self.merges.append(best_pair)
            self.vocab.append(merged)

            new_word_counts: Counter[Tuple[str, ...]] = Counter()
            a, b = best_pair
            for sym_tuple, freq in word_counts.items():
                out: List[str] = []
                i = 0
                L = len(sym_tuple)
                while i < L:
                    if i + 1 < L and sym_tuple[i] == a and sym_tuple[i + 1] == b:
                        out.append(merged)
                        i += 2
                    else:
                        out.append(sym_tuple[i])
                        i += 1
                new_word_counts[tuple(out)] += freq
            word_counts = new_word_counts

        return time.perf_counter() - t0

    def encode_word(self, word: str) -> List[str]:
        syms = list(word)
        while len(syms) >= 2:
            best_idx = -1
            best_rank = 10 ** 9
            for i in range(len(syms) - 1):
                r = self.merge_ranks.get((syms[i], syms[i + 1]))
                if r is not None and r < best_rank:
                    best_rank = r
                    best_idx = i
            if best_idx < 0:
                break
            syms[best_idx:best_idx + 2] = [syms[best_idx] + syms[best_idx + 1]]
        return syms

    def encode(self, text: str) -> List[str]:
        tokens: List[str] = []
        for w in pretokenize_words(text):
            tokens.extend(self.encode_word(w))
        return tokens

    def decode(self, tokens: Sequence[str]) -> str:
        return denormalize_corpus("".join(tokens))


class PureUnigramLM:
    def __init__(self, max_piece_len: int = 8) -> None:
        self.max_piece_len = max_piece_len
        self.log_probs: Dict[str, float] = {}
        self.base_chars: set[str] = set()

    def _viterbi(self, word: str, log_probs: Dict[str, float], forbidden: str | None = None) -> Tuple[List[str], float]:
        n = len(word)
        dp = [-1e18] * (n + 1)
        back = [-1] * (n + 1)
        dp[0] = 0.0
        for i in range(n):
            if dp[i] <= -1e17:
                continue
            max_j = min(n, i + self.max_piece_len)
            for j in range(i + 1, max_j + 1):
                piece = word[i:j]
                if forbidden is not None and piece == forbidden:
                    continue
                lp = log_probs.get(piece)
                if lp is not None:
                    score = dp[i] + lp
                    if score > dp[j]:
                        dp[j] = score
                        back[j] = i
        if back[n] == -1:
            return list(word), -10.0 * n
        out: List[str] = []
        cur = n
        while cur > 0:
            prev = back[cur]
            out.append(word[prev:cur])
            cur = prev
        out.reverse()
        return out, dp[n]

    def _em_step(self, word_counts: Counter[str], log_probs: Dict[str, float]) -> Tuple[Dict[str, float], float]:
        expected: Dict[str, float] = defaultdict(float)
        total_ll = 0.0
        for word, freq in word_counts.items():
            n = len(word)
            alpha = [-1e18] * (n + 1)
            alpha[0] = 0.0
            for i in range(n):
                if alpha[i] <= -1e17:
                    continue
                for j in range(i + 1, min(n, i + self.max_piece_len) + 1):
                    lp = log_probs.get(word[i:j])
                    if lp is not None:
                        v = alpha[i] + lp
                        if alpha[j] <= -1e17:
                            alpha[j] = v
                        else:
                            m = max(alpha[j], v)
                            alpha[j] = m + math.log1p(math.exp(-abs(alpha[j] - v)))
            Z = alpha[n]
            if Z <= -1e17:
                continue
            total_ll += freq * Z

            beta = [-1e18] * (n + 1)
            beta[n] = 0.0
            for i in range(n - 1, -1, -1):
                for j in range(i + 1, min(n, i + self.max_piece_len) + 1):
                    lp = log_probs.get(word[i:j])
                    if lp is not None and beta[j] > -1e17:
                        v = lp + beta[j]
                        if beta[i] <= -1e17:
                            beta[i] = v
                        else:
                            m = max(beta[i], v)
                            beta[i] = m + math.log1p(math.exp(-abs(beta[i] - v)))

            for i in range(n):
                if alpha[i] <= -1e17:
                    continue
                for j in range(i + 1, min(n, i + self.max_piece_len) + 1):
                    piece = word[i:j]
                    lp = log_probs.get(piece)
                    if lp is not None and beta[j] > -1e17:
                        post = math.exp(alpha[i] + lp + beta[j] - Z)
                        expected[piece] += freq * post

        total_exp = sum(expected.values()) + 1e-12
        new_lp = {}
        for p in log_probs:
            c = expected.get(p, 0.0)
            new_lp[p] = math.log((c + 1e-4) / (total_exp + 1e-4 * len(log_probs)))
        return new_lp, total_ll

    def train(self, texts: Sequence[str], target_vocab_size: int = 256, seed_multiplier: int = 4) -> float:
        t0 = time.perf_counter()
        word_counts: Counter[str] = Counter()
        for t in texts:
            for w in pretokenize_words(t):
                word_counts[w] += 1

        self.base_chars = {ch for w in word_counts for ch in w}
        sub_counts: Counter[str] = Counter()
        for w, freq in word_counts.items():
            n = len(w)
            for i in range(n):
                for j in range(i + 1, min(n, i + self.max_piece_len) + 1):
                    sub_counts[w[i:j]] += freq

        seed_limit = max(target_vocab_size * seed_multiplier, len(self.base_chars) + 64)
        seed_pieces = set(self.base_chars)
        for p, _ in sub_counts.most_common(seed_limit):
            seed_pieces.add(p)

        total_c = sum(sub_counts[p] for p in seed_pieces) + 1e-9
        log_probs = {p: math.log((sub_counts[p] + 1.0) / (total_c + len(seed_pieces))) for p in seed_pieces}

        # Iterative EM + loss-based pruning (SentencePiece shrinking factor 0.75)
        while len(log_probs) > target_vocab_size:
            for _ in range(2):
                log_probs, _ = self._em_step(word_counts, log_probs)

            # Estimate Viterbi usage & loss of removing each non-char piece
            piece_loss: Dict[str, float] = defaultdict(float)
            for w, freq in word_counts.items():
                toks, _ = self._viterbi(w, log_probs)
                for tok in toks:
                    if tok not in self.base_chars:
                        # True leave-one-out second-best Viterbi alternative segmentation
                        _, alt = self._viterbi(tok, log_probs, forbidden=tok)
                        gain = log_probs[tok] - alt
                        piece_loss[tok] += freq * gain

            removable = [p for p in log_probs if p not in self.base_chars]
            if not removable:
                break
            removable.sort(key=lambda p: (piece_loss.get(p, 0.0), log_probs[p]))
            next_size = max(target_vocab_size, int(len(log_probs) * 0.75))
            n_drop = max(1, len(log_probs) - next_size)
            for p in removable[:n_drop]:
                del log_probs[p]
            max_lp = max(log_probs.values())
            lse = max_lp + math.log(sum(math.exp(v - max_lp) for v in log_probs.values()))
            log_probs = {k: v - lse for k, v in log_probs.items()}

        # Final EM polish
        for _ in range(3):
            log_probs, _ = self._em_step(word_counts, log_probs)
        self.log_probs = log_probs
        return time.perf_counter() - t0

    def encode(self, text: str) -> List[str]:
        tokens: List[str] = []
        for w in pretokenize_words(text):
            toks, _ = self._viterbi(w, self.log_probs)
            tokens.extend(toks)
        return tokens

    def decode(self, tokens: Sequence[str]) -> str:
        return denormalize_corpus("".join(tokens))


def build_corpora() -> Tuple[Dict[str, List[str]], List[Tuple[str, List[str]]]]:
    """Deterministic multi-domain corpora + gold morphological segmentations."""
    morph_pairs = [
        ("unhappiness", ["un", "happi", "ness"]),
        ("rebuilding", ["re", "build", "ing"]),
        ("disagreement", ["dis", "agree", "ment"]),
        ("international", ["inter", "nation", "al"]),
        ("preprocessing", ["pre", "process", "ing"]),
        ("misunderstanding", ["mis", "understand", "ing"]),
        ("overconfidence", ["over", "confid", "ence"]),
        ("unpredictable", ["un", "predict", "able"]),
        ("reproducibility", ["re", "produc", "ibil", "ity"]),
        ("decentralization", ["de", "central", "iz", "ation"]),
        ("microarchitecture", ["micro", "architect", "ure"]),
        ("hyperparameter", ["hyper", "parameter"]),
        ("suboptimal", ["sub", "optim", "al"]),
        ("multilingual", ["multi", "lingu", "al"]),
        ("unbelievable", ["un", "believ", "able"]),
        ("transformers", ["trans", "form", "er", "s"]),
        ("tokenization", ["token", "iz", "ation"]),
        ("computational", ["comput", "ation", "al"]),
        ("generalization", ["general", "iz", "ation"]),
        ("regularization", ["regular", "iz", "ation"]),
    ]
    en_morph = [
        "unhappiness and disagreement often arise from misunderstanding and overconfidence in preprocessing pipelines",
        "rebuilding international multilingual transformers requires reproducible tokenization and computational generalization",
        "unpredictable hyperparameter regularization causes suboptimal microarchitecture decentralization and unbelievable latency",
        "preprocessing tokenization generalization regularization reproducibility computational multilingual international transformers",
        "rebuilding unpredictable suboptimal misunderstanding disagreement unhappiness overconfidence microarchitecture decentralization",
        "the researchers carefully analyzed morphological segmentation across unseen inflectional and derivational word forms",
        "subword algorithms balance compression efficiency with linguistic boundary preservation under strict vocabulary budgets",
    ] * 12

    code_py = [
        "def compute_gradients(weights, inputs, learning_rate=0.01):",
        "    predictions = [sum(w * x for w, x in zip(weights, row)) for row in inputs]",
        "    return [p - learning_rate * 0.5 for p in predictions]",
        "class SubwordTokenizerBenchmark(object):",
        "    def __init__(self, vocab_size=512, max_length=128):",
        "        self.vocab_size = vocab_size",
        "        self.max_length = max_length",
        "for epoch in range(100): loss = evaluate_validation_metrics(model, dataset)",
    ] * 14

    cjk_mixed = [
        "自然语言处理中的子词分词算法包括字节对编码BPE与一元语言模型Unigram",
        "在多语言语料和代码混合场景下词表大小直接影响压缩率与形态学边界对齐",
        "实验表明前处理切分方式的一致性是公平对比分词器性能的关键前提",
        "通过维特比解码与期望最大化迭代可以找到对数似然最优的子词切分路径",
    ] * 14

    return {"english_morph": en_morph, "python_code": code_py, "cjk_mixed": cjk_mixed}, morph_pairs


def boundary_f1(pred_tokens: List[str], gold_morphemes: List[str]) -> float:
    def boundaries(parts: List[str]) -> set[int]:
        pos = 0
        b = set()
        for p in parts[:-1]:
            pos += len(p)
            b.add(pos)
        return b

    clean_pred = [t.lstrip(WS) for t in pred_tokens if t.lstrip(WS)]
    pb = boundaries(clean_pred)
    gb = boundaries(gold_morphemes)
    if not pb and not gb:
        return 1.0
    if not pb or not gb:
        return 0.0
    inter = len(pb & gb)
    prec = inter / len(pb)
    rec = inter / len(gb)
    return 0.0 if (prec + rec) == 0 else 2 * prec * rec / (prec + rec)


def run_benchmark() -> Dict:
    corpora, morph_pairs = build_corpora()
    vocab_sizes = [128, 256, 384]
    results = {"vocab_sizes": vocab_sizes, "domains": {}}

    for domain, lines in corpora.items():
        results["domains"][domain] = {}
        split_idx = max(1, int(len(lines) * 0.75))
        train_lines, test_lines = lines[:split_idx], lines[split_idx:]
        joined = "\n".join(test_lines)
        total_bytes = len(joined.encode("utf-8"))
        total_words = max(1, len(joined.split()))
        for v in vocab_sizes:
            bpe = PureBPE()
            bpe_train_s = bpe.train(train_lines, target_vocab_size=v)
            t0 = time.perf_counter()
            bpe_toks = bpe.encode(joined)
            bpe_enc_ms = (time.perf_counter() - t0) * 1000.0
            assert bpe.decode(bpe_toks) == joined, "BPE roundtrip failed"

            uni = PureUnigramLM(max_piece_len=8)
            uni_train_s = uni.train(train_lines, target_vocab_size=v)
            t0 = time.perf_counter()
            uni_toks = uni.encode(joined)
            uni_enc_ms = (time.perf_counter() - t0) * 1000.0
            assert uni.decode(uni_toks) == joined, "Unigram roundtrip failed"

            bpe_single_char = sum(1 for t in bpe_toks if len(t.lstrip(WS)) <= 1) / max(1, len(bpe_toks))
            uni_single_char = sum(1 for t in uni_toks if len(t.lstrip(WS)) <= 1) / max(1, len(uni_toks))

            entry = {
                "bpe": {
                    "vocab_actual": len(bpe.vocab),
                    "bytes_per_token": round(total_bytes / max(1, len(bpe_toks)), 4),
                    "tokens_per_word": round(len(bpe_toks) / total_words, 4),
                    "single_char_rate": round(bpe_single_char, 4),
                    "train_ms": round(bpe_train_s * 1000.0, 2),
                    "encode_ms": round(bpe_enc_ms, 2),
                },
                "unigram": {
                    "vocab_actual": len(uni.log_probs),
                    "bytes_per_token": round(total_bytes / max(1, len(uni_toks)), 4),
                    "tokens_per_word": round(len(uni_toks) / total_words, 4),
                    "single_char_rate": round(uni_single_char, 4),
                    "train_ms": round(uni_train_s * 1000.0, 2),
                    "encode_ms": round(uni_enc_ms, 2),
                },
            }
            if domain == "english_morph":
                bpe_f1 = float(np.mean([boundary_f1(bpe.encode(w), g) for w, g in morph_pairs]))
                uni_f1 = float(np.mean([boundary_f1(uni.encode(w), g) for w, g in morph_pairs]))
                entry["bpe"]["morph_boundary_f1"] = round(bpe_f1, 4)
                entry["unigram"]["morph_boundary_f1"] = round(uni_f1, 4)
            results["domains"][domain][str(v)] = entry

    return results


def plot_results(results: Dict, out_png: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.6), dpi=160)
    vs = results["vocab_sizes"]
    x = np.arange(len(vs))

    # Panel 1: Bytes per token (compression) across domains at V=256
    ax = axes[0]
    domains = list(results["domains"].keys())
    dx = np.arange(len(domains))
    bpe_bpt = [results["domains"][d]["256"]["bpe"]["bytes_per_token"] for d in domains]
    uni_bpt = [results["domains"][d]["256"]["unigram"]["bytes_per_token"] for d in domains]
    ax.bar(dx - 0.18, bpe_bpt, width=0.34, color="#264653", label="BPE")
    ax.bar(dx + 0.18, uni_bpt, width=0.34, color="#2a9d8f", label="Unigram LM")
    ax.set_xticks(dx)
    ax.set_xticklabels(["English Morph", "Python Code", "CJK Mixed"])
    ax.set_ylabel("Bytes / Token (higher = tighter)")
    ax.set_title("A. Compression Efficiency (V=256)")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)

    # Panel 2: Morphological boundary F1 vs Vocab Size
    ax = axes[1]
    bpe_f1 = [results["domains"]["english_morph"][str(v)]["bpe"]["morph_boundary_f1"] for v in vs]
    uni_f1 = [results["domains"]["english_morph"][str(v)]["unigram"]["morph_boundary_f1"] for v in vs]
    ax.plot(vs, bpe_f1, "o-", color="#e76f51", lw=2.2, label="BPE")
    ax.plot(vs, uni_f1, "s-", color="#2a9d8f", lw=2.2, label="Unigram LM (EM+Viterbi)")
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Target Vocabulary Size V")
    ax.set_ylabel("Morpheme Boundary F1")
    ax.set_title("B. Morphological Alignment (English)")
    ax.legend(fontsize=8.5)
    ax.grid(alpha=0.25)

    # Panel 3: Training time (ms) vs Vocab Size
    ax = axes[2]
    bpe_ms = [results["domains"]["english_morph"][str(v)]["bpe"]["train_ms"] for v in vs]
    uni_ms = [results["domains"]["english_morph"][str(v)]["unigram"]["train_ms"] for v in vs]
    ax.bar(x - 0.18, bpe_ms, width=0.34, color="#264653", label="BPE Train (ms)")
    ax.bar(x + 0.18, uni_ms, width=0.34, color="#e9c46a", label="Unigram EM Train (ms)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"V={v}" for v in vs])
    ax.set_ylabel("Training Time (ms)")
    ax.set_title("C. Training Cost (EM vs Greedy Merge)")
    ax.legend(fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    res = run_benchmark()
    ev = root / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_results(res, ev / "p02_tokenizer_benchmark.png")
    print(json.dumps(res["domains"]["english_morph"], indent=2))


if __name__ == "__main__":
    main()
