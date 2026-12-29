#!/usr/bin/env python3
"""ClaimTracer (P10): Local verifiable RAG & claim-level citation audit workbench."""
import argparse
import collections
import html
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "is", "are", "was", "were",
    "be", "been", "by", "at", "from", "as", "that", "this", "it", "its", "their", "they", "we", "our"
}
TOKEN_RE = re.compile(r"[a-z0-9_.-]+")
NUM_RE = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:,\d{3})*(?:\.\d+)?%?")
NEG_WORDS = {"not", "never", "no", "neither", "cannot", "cant", "fails", "without"}


def tokenize(text: str) -> List[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


def split_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?。！？])\s+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) >= 12]


class HybridCorpusIndex:
    """Hybrid BM25 + sublinear TF-IDF cosine sentence-level evidence index."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.passages: List[Dict[str, Any]] = []
        self.df: Dict[str, int] = collections.Counter()
        self.avg_len = 1.0

    def ingest_directory(self, corpus_dir: str) -> int:
        for root, _, files in os.walk(corpus_dir):
            for fn in sorted(files):
                if not fn.lower().endswith((".md", ".txt")):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, corpus_dir)
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
                for idx, sent in enumerate(split_sentences(text), start=1):
                    toks = tokenize(sent)
                    if not toks:
                        continue
                    tf = collections.Counter(toks)
                    self.passages.append({
                        "doc": rel, "sent_id": idx, "text": sent,
                        "tokens": toks, "tf": tf, "len": len(toks),
                        "nums": set(NUM_RE.findall(sent)),
                    })
                    for term in tf:
                        self.df[term] += 1
        if self.passages:
            self.avg_len = sum(p["len"] for p in self.passages) / len(self.passages)
        return len(self.passages)

    def _idf(self, term: str) -> float:
        N = max(1, len(self.passages))
        df = self.df.get(term, 0)
        return math.log(1.0 + (N - df + 0.5) / (df + 0.5))

    def search(self, claim: str, top_k: int = 3) -> List[Dict[str, Any]]:
        q_toks = tokenize(claim)
        if not q_toks or not self.passages:
            return []
        q_tf = collections.Counter(q_toks)
        q_vec = {t: (1.0 + math.log(c)) * self._idf(t) for t, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored = []
        for p in self.passages:
            bm25 = 0.0
            dot = 0.0
            p_norm_sq = 0.0
            for t, c in p["tf"].items():
                w = (1.0 + math.log(c)) * self._idf(t)
                p_norm_sq += w * w
                if t in q_vec:
                    dot += q_vec[t] * w
            for t in q_tf:
                c = p["tf"].get(t, 0)
                if c:
                    idf = self._idf(t)
                    bm25 += idf * (c * (self.k1 + 1)) / (c + self.k1 * (1 - self.b + self.b * p["len"] / self.avg_len))
            cos = dot / (q_norm * (math.sqrt(p_norm_sq) or 1.0))
            hybrid = 0.55 * cos + 0.45 * (1.0 - math.exp(-bm25 / 6.0))
            if hybrid > 0.05:
                scored.append((hybrid, cos, bm25, p))
        scored.sort(key=lambda x: -x[0])
        return [
            {"doc": p["doc"], "sent_id": p["sent_id"], "text": p["text"], "score": round(h, 4), "cosine": round(c, 4), "nums": sorted(p["nums"])}
            for h, c, _, p in scored[:top_k]
        ]


def audit_claim(claim: str, index: HybridCorpusIndex) -> Dict[str, Any]:
    hits = index.search(claim, top_k=3)
    if not hits:
        return {"claim": claim, "verdict": "UNSUPPORTED", "confidence": 0.0, "reason": "No relevant source passage found", "evidence": []}

    def _pnums(txt: str):
        vals = set()
        for m in NUM_RE.findall(txt):
            try:
                vals.add(round(float(m.replace(",", "").rstrip("%")), 6))
            except ValueError:
                pass
        return vals

    top = hits[0]
    c_toks = set(tokenize(claim))
    ev_toks = set(tokenize(top["text"]))
    overlap = len(c_toks & ev_toks) / max(1, len(c_toks))
    c_nums = _pnums(claim)
    ev_nums = _pnums(top["text"])
    all_ev_nums = set().union(*(_pnums(h["text"]) for h in hits))
    c_neg = bool(set(tokenize(claim)) & NEG_WORDS)
    ev_neg = bool(set(tokenize(top["text"])) & NEG_WORDS)

    if c_nums and ev_nums and not (c_nums <= all_ev_nums) and overlap >= 0.35:
        return {
            "claim": claim, "verdict": "CONTRADICTED", "confidence": round(top["score"], 3),
            "reason": f"Numeric mismatch: claim has {sorted(c_nums)} vs source {sorted(ev_nums)}",
            "evidence": hits,
        }
    if c_neg != ev_neg and overlap >= 0.45:
        return {
            "claim": claim, "verdict": "CONTRADICTED", "confidence": round(top["score"], 3),
            "reason": "Negation polarity mismatch between claim and top evidence",
            "evidence": hits,
        }
    if top["score"] >= 0.42 and overlap >= 0.45 and (not c_nums or c_nums <= all_ev_nums):
        return {
            "claim": claim, "verdict": "SUPPORTED", "confidence": round(top["score"], 3),
            "reason": f"Matched in {top['doc']}#S{top['sent_id']} (overlap={overlap:.2f})",
            "evidence": hits,
        }
    if top["score"] >= 0.25 and overlap >= 0.25:
        return {
            "claim": claim, "verdict": "PARTIAL", "confidence": round(top["score"], 3),
            "reason": f"Partial lexical/semantic support in {top['doc']}#S{top['sent_id']} (overlap={overlap:.2f})",
            "evidence": hits,
        }
    return {
        "claim": claim, "verdict": "UNSUPPORTED", "confidence": round(top["score"], 3),
        "reason": "Insufficient grounding in retrieved passages",
        "evidence": hits,
    }


def audit_draft(corpus_dir: str, draft_text: str) -> Dict[str, Any]:
    idx = HybridCorpusIndex()
    n_passages = idx.ingest_directory(corpus_dir)
    claims = split_sentences(draft_text)
    results = [audit_claim(c, idx) for c in claims]
    counts = dict(collections.Counter(r["verdict"] for r in results))
    return {"corpus_passages": n_passages, "claim_count": len(results), "verdict_counts": counts, "claims": results}


def render_audit_html(rep: Dict[str, Any]) -> str:
    rows = []
    for r in rep["claims"]:
        ev = r["evidence"][0]["text"] if r["evidence"] else "—"
        src = f"{r['evidence'][0]['doc']}#S{r['evidence'][0]['sent_id']}" if r["evidence"] else "—"
        v = html.escape(str(r["verdict"]), quote=True)
        rows.append(
            f"<tr><td><span class='v {v}'>{v}</span></td><td>{html.escape(r['claim'])}</td>"
            f"<td><code>{html.escape(src)}</code></td><td>{html.escape(ev)}</td><td>{html.escape(r['reason'])}</td></tr>"
        )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>ClaimTracer Audit</title>
<style>body{{background:#0b1120;color:#e2e8f0;font-family:system-ui,sans-serif;padding:24px;}}
table{{width:100%;border-collapse:collapse;font-size:0.86rem;}} th,td{{border:1px solid #24324a;padding:9px;text-align:left;vertical-align:top;}}
.v{{padding:2px 8px;border-radius:999px;font-weight:700;font-size:0.74rem;}}
.SUPPORTED{{background:#14532d;color:#bbf7d0;}} .PARTIAL{{background:#78350f;color:#fde68a;}}
.CONTRADICTED{{background:#7f1d1d;color:#fecaca;}} .UNSUPPORTED{{background:#334155;color:#cbd5e1;}}</style>
</head><body><h1>ClaimTracer Citation Audit</h1>
<p>Passages indexed: {rep['corpus_passages']} · Claims audited: {rep['claim_count']} · Summary: {html.escape(json.dumps(rep['verdict_counts']))}</p>
<table><thead><tr><th>Verdict</th><th>Claim</th><th>Top Source</th><th>Evidence Passage</th><th>Reason</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></body></html>"""


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ClaimTracer verifiable RAG & citation audit workbench")
    ap.add_argument("corpus_dir")
    ap.add_argument("draft_file")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--html-out", default=None)
    args = ap.parse_args(argv)
    with open(args.draft_file, "r", encoding="utf-8") as f:
        rep = audit_draft(args.corpus_dir, f.read())
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2)
    if args.html_out:
        with open(args.html_out, "w", encoding="utf-8") as f:
            f.write(render_audit_html(rep))
    print(f"[ClaimTracer] claims={rep['claim_count']} verdicts={rep['verdict_counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
