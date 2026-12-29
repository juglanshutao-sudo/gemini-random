"""LLM Decoding Strategies Simulator (V2): EOS-aware Beam Search, full-prefix Contrastive Search, guards."""
from __future__ import annotations

import json
import os
import numpy as np

EOS_TOKEN = 1


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    if temperature <= 0:
        raise ValueError("temperature must be > 0")
    scaled = (logits - np.max(logits)) / temperature
    ex = np.exp(scaled)
    return ex / np.sum(ex)


def filter_top_k(probs: np.ndarray, k: int) -> np.ndarray:
    if k < 1:
        raise ValueError("k must be >= 1")
    k = min(k, len(probs))
    idx = np.argpartition(probs, -k)[-k:]
    out = np.zeros_like(probs)
    out[idx] = probs[idx]
    return out / np.sum(out)


def filter_top_p(probs: np.ndarray, p: float) -> np.ndarray:
    if not (0.0 < p <= 1.0):
        raise ValueError("p must be in (0, 1]")
    order = np.argsort(probs)[::-1]
    csum = np.cumsum(probs[order])
    cutoff = int(np.searchsorted(csum, p)) + 1
    keep = order[: min(cutoff, len(probs))]
    out = np.zeros_like(probs)
    out[keep] = probs[keep]
    return out / np.sum(out)


def filter_min_p(probs: np.ndarray, min_p: float) -> np.ndarray:
    if not (0.0 < min_p <= 1.0):
        raise ValueError("min_p must be in (0, 1]")
    thresh = min_p * float(np.max(probs))
    mask = probs >= thresh
    if not np.any(mask):
        mask[int(np.argmax(probs))] = True
    out = np.where(mask, probs, 0.0)
    return out / np.sum(out)


class SyntheticLanguageModel:
    def __init__(self, vocab_size: int = 64, emb_dim: int = 16, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.vocab_size = vocab_size
        E = rng.standard_normal((vocab_size, emb_dim))
        self.embeddings = E / np.linalg.norm(E, axis=1, keepdims=True)
        self.trans = rng.standard_normal((vocab_size, vocab_size)) * 1.4
        # 4-token repetition cycles + moderate EOS probability
        for base in range(2, 14, 4):
            for i in range(4):
                self.trans[base + i, base + ((i + 1) % 4)] += 2.6
        self.trans[:, EOS_TOKEN] -= 0.8

    def next_logits(self, prefix: list[int]) -> np.ndarray:
        logits = self.trans[prefix[-1]].copy()
        if len(prefix) >= 2:
            logits += 0.25 * self.trans[prefix[-2]]
        return logits


def decode_sequence(
    lm: SyntheticLanguageModel,
    strategy: str,
    max_len: int = 40,
    seed: int = 0,
    beam_width: int = 4,
    length_penalty: float = 0.7,
    top_k: int = 8,
    top_p: float = 0.85,
    min_p: float = 0.1,
    alpha: float = 0.6,
    allow_eos: bool = False,
) -> tuple[list[int], float]:
    if top_k < 1:
        raise ValueError("top_k must be >= 1")
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha must be in [0, 1]")
    rng = np.random.default_rng(seed)
    start = [2]

    if strategy == "beam":
        active: list[tuple[list[int], float]] = [(start, 0.0)]
        finished: list[tuple[list[int], float]] = []
        for _ in range(max_len):
            cand = []
            for seq, score in active:
                probs = softmax(lm.next_logits(seq))
                top_idx = np.argsort(probs)[::-1][:beam_width]
                for tok in top_idx:
                    tok_i = int(tok)
                    nseq = seq + [tok_i]
                    nscore = score + float(np.log(max(probs[tok_i], 1e-12)))
                    if allow_eos and tok_i == EOS_TOKEN:
                        finished.append((nseq, nscore))
                    else:
                        cand.append((nseq, nscore))
            cand.sort(key=lambda x: x[1] / (len(x[0]) ** length_penalty), reverse=True)
            active = cand[:beam_width]
            if not active:
                break
        pool = finished + active
        pool.sort(key=lambda x: x[1] / (len(x[0]) ** length_penalty), reverse=True)
        return pool[0]

    seq = list(start)
    log_prob = 0.0
    for _ in range(max_len):
        probs = softmax(lm.next_logits(seq))
        if strategy == "greedy":
            tok = int(np.argmax(probs))
        elif strategy == "top_k":
            tok = int(rng.choice(lm.vocab_size, p=filter_top_k(probs, top_k)))
        elif strategy == "top_p":
            tok = int(rng.choice(lm.vocab_size, p=filter_top_p(probs, top_p)))
        elif strategy == "min_p":
            tok = int(rng.choice(lm.vocab_size, p=filter_min_p(probs, min_p)))
        elif strategy == "contrastive":
            cand_idx = np.argsort(probs)[::-1][:top_k]
            ctx_embs = lm.embeddings[seq]  # Full prefix context (fixes 12-token cycle escape)
            best_tok, best_val = int(cand_idx[0]), -1e9
            for tok_c in cand_idx:
                sim = float(np.max(ctx_embs @ lm.embeddings[tok_c]))
                val = (1.0 - alpha) * float(probs[tok_c]) - alpha * sim
                if val > best_val:
                    best_val = val
                    best_tok = int(tok_c)
            tok = best_tok
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
        log_prob += float(np.log(max(probs[tok], 1e-12)))
        seq.append(tok)
        if allow_eos and tok == EOS_TOKEN:
            break
    return seq, log_prob


def sequence_metrics(seq: list[int]) -> dict[str, float]:
    bigrams = list(zip(seq, seq[1:]))
    trigrams = list(zip(seq, seq[1:], seq[2:]))
    return {
        "distinct_2": float(len(set(bigrams)) / max(len(bigrams), 1)),
        "rep_3": float(1.0 - (len(set(trigrams)) / max(len(trigrams), 1))),
    }


def run_benchmark() -> dict:
    lm = SyntheticLanguageModel(vocab_size=64, seed=42)
    out = {}
    for st in ["greedy", "beam", "top_k", "top_p", "min_p", "contrastive"]:
        d2s, r3s, lps = [], [], []
        for s in range(10):
            seq, lp = decode_sequence(lm, st, max_len=48, seed=s)
            m = sequence_metrics(seq)
            d2s.append(m["distinct_2"]); r3s.append(m["rep_3"]); lps.append(lp)
        out[st] = {"distinct_2_mean": float(np.mean(d2s)), "rep_3_mean": float(np.mean(r3s)), "log_prob_mean": float(np.mean(lps))}
    res_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
    os.makedirs(res_dir, exist_ok=True)
    with open(os.path.join(res_dir, "decoding_metrics.json"), "w") as f:
        json.dump(out, f, indent=2)
    return out


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
