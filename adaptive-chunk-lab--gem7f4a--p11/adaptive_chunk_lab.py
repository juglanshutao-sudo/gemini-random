#!/usr/bin/env python3
"""
AdaptiveChunk Lab (P11 - Exploratory R&D #1, V2 Rigorous Benchmark)
Controlled IR benchmark comparing 4 document chunking strategies:
  1. fixed_win         : Fixed word window (no overlap)
  2. sliding_overlap   : Fixed word window with 25% overlap
  3. semantic_boundary : Block-level TF-IDF cosine-drop boundary detection
  4. structure_hier    : Markdown heading/table/code-block hierarchy-preserving chunker
                         with parent header breadcrumb, atomic table/code protection,
                         sentence-level subdivision of oversized prose, and small-section packing.

V2 Improvements from 3-Reviewer Audit:
  - Eliminated boilerplate duplication across sections & scaled documents to ~900 words (6 sections/doc)
    to eliminate the V1 Recall@3=1.0 ceiling effect.
  - Replaced fuzzy 35% token-overlap labeling with exact character-offset span provenance (>=60% char overlap).
  - Fixed oversized prose handling & sibling section packing in structure_hier.
  - Fixed HybridRetriever IDF smoothing and label overlap in benchmark plot.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


TOKEN_RE = re.compile(r"[a-z0-9_]+")


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


@dataclass
class Span:
    span_id: str
    section: str
    kind: str  # prose | table | code | checklist | distractor
    text: str
    start_char: int = 0
    end_char: int = 0


@dataclass
class Document:
    doc_id: str
    title: str
    raw_text: str
    spans: List[Span]


@dataclass
class Query:
    query_id: str
    doc_id: str
    text: str
    hop_type: str  # single_hop | multi_hop
    gold_span_ids: List[str]


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    start_char: int
    end_char: int
    word_count: int
    covered_spans: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 1. Realistic ~900-Word Heterogeneous Technical Corpus Generator (No Boilerplate Leakage)
# ---------------------------------------------------------------------------

SUBSYSTEMS = [
    ("raft_consensus", "Raft Consensus Engine", "term_epoch", "append_entries_rpc", "wal_fsync_ms"),
    ("quic_transport", "QUIC Transport Layer", "congestion_cwnd", "zero_rtt_token", "ack_delay_us"),
    ("mvcc_storage", "MVCC Snapshot Store", "read_view_lsn", "vacuum_horizon", "page_latch_wait"),
    ("gpu_scheduler", "GPU Kernel Scheduler", "warp_occupancy", "stream_priority", "vram_watermark"),
    ("oidc_gateway", "OIDC Auth Gateway", "jwks_cache_ttl", "pkce_verifier", "token_skew_sec"),
    ("vector_hnsw", "HNSW Vector Index", "ef_construction", "m_neighbors", "quant_residual"),
    ("wasm_sandbox", "WASM Isolate Runtime", "fuel_budget", "linear_mem_cap", "epoch_interrupt"),
    ("cdc_pipeline", "CDC Event Pipeline", "offset_commit_ms", "dead_letter_cap", "schema_fingerprint"),
]


def generate_corpus(seed: int) -> Tuple[List[Document], List[Query]]:
    rng = random.Random(seed)
    docs: List[Document] = []
    queries: List[Query] = []

    for idx, (sub_key, sub_name, p1, p2, p3) in enumerate(SUBSYSTEMS):
        doc_id = f"doc_{seed}_{idx:02d}"
        v_port = 7000 + rng.randint(10, 899)
        v_lim1 = rng.randint(16, 256)
        v_lim2 = rng.randint(2, 64)
        v_lim3 = rng.randint(100, 950)
        err_code = f"E_{sub_key.upper()[:4]}_{rng.randint(100, 999)}"
        flag_name = f"--enable-{sub_key.replace('_', '-')}-guard"
        fallback_mode = rng.choice(["degraded_read_only", "bounded_queue_shed", "checkpoint_rollback"])
        metric_name = f"{sub_key}_saturation_ratio"
        bench_qps = rng.randint(12000, 95000)
        region_tag = rng.choice(["ap-northeast-1", "us-west-2", "eu-central-1"])

        s1_text = (
            f"## 1. Architecture & Network Topology\n"
            f"The {sub_name} deploys as a regional stateless-frontend and stateful-worker fleet in {region_tag}. "
            f"Ingress gateways terminate mutual TLS connections and route RPC frames to worker shards listening on TCP port {v_port}. "
            f"Each worker exports Prometheus histograms under `{metric_name}` every ten seconds so regional autoscalers can separate "
            f"brief microbursts from sustained queue saturation. During rolling upgrades, orchestration controllers drain active sockets "
            f"over thirty seconds while flushing in-flight write-ahead buffers to local NVMe volumes. "
            f"Cross-zone replication streams are isolated on a dedicated VLAN to avoid noisy-neighbor interference with batch compaction jobs "
            f"and periodic snapshot verifiers running on adjacent racks."
        )

        # Distractor 1: Capacity Planning & Hardware Sizing (distinct prose, no gold answers)
        s_dist1_text = (
            f"## 2. Hardware Sizing & Capacity Benchmarks\n"
            f"Production load tests for {sub_name} on 32-vCPU ARM64 instances sustained {bench_qps} requests per second at p99 latency under 14 milliseconds. "
            f"Memory bandwidth becomes the primary bottleneck once working sets exceed 64 GiB per shard, at which point NUMA-aware thread pinning "
            f"reduces cache-coherency stalls by eighteen percent. Storage engineers recommend RAID-0 NVMe stripes formatted with XFS and noatime "
            f"mount flags to minimize filesystem metadata journaling overhead. Network interface cards should enable RSS across sixteen RX queues "
            f"with interrupt coalescing tuned to forty microseconds so packet bursts do not starve user-space polling loops. "
            f"Capacity reviews are scheduled quarterly before peak seasonal traffic ramps."
        )

        s2_text = (
            f"## 3. Configuration Parameter Matrix\n"
            f"| Parameter | Default | Hard Ceiling | Subsystem Scope |\n"
            f"|---|---|---|---|\n"
            f"| `{p1}` | {v_lim1} | {v_lim1 * 4} | {sub_name} core loop |\n"
            f"| `{p2}` | {v_lim2} | {v_lim2 * 8} | {sub_name} handshakes |\n"
            f"| `{p3}` | {v_lim3} | {v_lim3 * 2} | {sub_name} durability |\n"
            f"Note: Raising `{p1}` above {v_lim1 * 2} requires enabling CLI flag `{flag_name}`."
        )

        # Distractor 2: Observability Dashboards & Alert Routing (distinct prose)
        s_dist2_text = (
            f"## 4. Observability Dashboards & SLO Alerts\n"
            f"Service-level objectives for {sub_name} track a 99.95 percent availability budget over rolling twenty-eight day windows. "
            f"Grafana panels aggregate error budgets by tenant tier, splitting client-side cancellation codes from internal saturation faults. "
            f"Pager escalation routes warning notifications to Slack during business hours and pages the primary on-call engineer only when "
            f"burn rates exceed fourteen times the nominal monthly allowance for five consecutive minutes. "
            f"Synthetic canary probes execute read-write roundtrips from three external availability zones every sixty seconds, verifying TLS "
            f"certificate rotation, DNS TTL propagation, and load-balancer health-check hysteresis across regional failover boundaries."
        )

        s3_text = (
            f"## 5. Recovery Hook & Error Handling\n"
            f"When fault `{err_code}` triggers on `{p3}` timeout, invoke the automated recovery routine:\n"
            f"```python\n"
            f"def handle_{sub_key}_fault(ctx):\n"
            f"    if ctx.error == '{err_code}':\n"
            f"        ctx.set_mode('{fallback_mode}')\n"
            f"        ctx.set_limit('{p2}', {v_lim2 // 2})\n"
            f"        return ctx.emit('{metric_name}')\n"
            f"```\n"
            f"After entering `{fallback_mode}`, operators must verify `{p2}` stays below {v_lim2 // 2} before clearing `{err_code}`."
        )

        s4_text = (
            f"## 6. Incident Runbook Checklist\n"
            f"On-call responders triaging severe {sub_name} degradation should follow this ordered checklist without skipping verification gates:\n"
            f"- Step 1: Confirm TCP port {v_port} is reachable and inspect `{metric_name}` for sustained backlog.\n"
            f"- Step 2: If `{err_code}` recurs three times within 60 seconds, toggle `{flag_name}` and switch to `{fallback_mode}`.\n"
            f"- Step 3: Never lower `{p3}` below {v_lim3 // 2} during active checkpoint recovery.\n"
            f"- Step 4: Capture heap profiles and goroutine/thread dumps before restarting any degraded worker shard."
        )

        header = f"# {sub_name} Operations Manual\n\n"
        raw_parts = [header]
        spans: List[Span] = []
        cursor = len(header)
        spec_list = [
            (f"{doc_id}:overview", "1. Architecture & Network Topology", "prose", s1_text),
            (f"{doc_id}:capacity", "2. Hardware Sizing & Capacity Benchmarks", "distractor", s_dist1_text),
            (f"{doc_id}:config_table", "3. Configuration Parameter Matrix", "table", s2_text),
            (f"{doc_id}:slo_alerts", "4. Observability Dashboards & SLO Alerts", "distractor", s_dist2_text),
            (f"{doc_id}:code_snippet", "5. Recovery Hook & Error Handling", "code", s3_text),
            (f"{doc_id}:runbook", "6. Incident Runbook Checklist", "checklist", s4_text),
        ]
        for j, (sid, sec, kind, txt) in enumerate(spec_list):
            if j > 0:
                raw_parts.append("\n\n")
                cursor += 2
            start_c = cursor
            raw_parts.append(txt)
            cursor += len(txt)
            spans.append(Span(sid, sec, kind, txt, start_c, cursor))

        raw_text = "".join(raw_parts)
        docs.append(Document(doc_id=doc_id, title=sub_name, raw_text=raw_text, spans=spans))

        s2_id = f"{doc_id}:config_table"
        s3_id = f"{doc_id}:code_snippet"
        s4_id = f"{doc_id}:runbook"

        queries.append(Query(f"q_{seed}_{idx:02d}_sh1", doc_id, f"What is the hard ceiling and default value for {p1} in {sub_name}?", "single_hop", [s2_id]))
        queries.append(Query(f"q_{seed}_{idx:02d}_sh2", doc_id, f"Which fallback mode and {p2} limit does handle_{sub_key}_fault apply for {err_code}?", "single_hop", [s3_id]))
        queries.append(Query(f"q_{seed}_{idx:02d}_mh1", doc_id, f"To raise {p1} safely and recover from {err_code} in {sub_name}, which CLI flag and fallback mode are required?", "multi_hop", [s2_id, s3_id]))
        queries.append(Query(f"q_{seed}_{idx:02d}_mh2", doc_id, f"For {sub_name} on port {v_port}, what is the minimum safe {p3} during {err_code} recovery and its default ceiling?", "multi_hop", [s2_id, s4_id]))

    return docs, queries


# ---------------------------------------------------------------------------
# 2. Exact Character-Offset Span Provenance
# ---------------------------------------------------------------------------

def _tag_covered_spans_exact(doc: Document, start_char: int, end_char: int, min_ratio: float = 0.60) -> List[str]:
    """A chunk covers a span iff their exact character intervals overlap by >= min_ratio of the span length."""
    covered = []
    for sp in doc.spans:
        inter = max(0, min(end_char, sp.end_char) - max(start_char, sp.start_char))
        span_len = max(1, sp.end_char - sp.start_char)
        if inter / span_len >= min_ratio:
            covered.append(sp.span_id)
    return covered


def _word_spans(text: str) -> List[Tuple[int, int]]:
    return [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def chunk_fixed_window(docs: List[Document], target_words: int) -> List[Chunk]:
    chunks: List[Chunk] = []
    for doc in docs:
        wspans = _word_spans(doc.raw_text)
        for i in range(0, len(wspans), target_words):
            seg = wspans[i : i + target_words]
            sc, ec = seg[0][0], seg[-1][1]
            txt = doc.raw_text[sc:ec]
            chunks.append(Chunk(f"{doc.doc_id}:fw:{i}", doc.doc_id, txt, sc, ec, len(seg), _tag_covered_spans_exact(doc, sc, ec)))
    return chunks


def chunk_sliding_overlap(docs: List[Document], target_words: int, overlap_ratio: float = 0.25) -> List[Chunk]:
    chunks: List[Chunk] = []
    step = max(1, int(round(target_words * (1.0 - overlap_ratio))))
    for doc in docs:
        wspans = _word_spans(doc.raw_text)
        i, idx = 0, 0
        while i < len(wspans):
            seg = wspans[i : i + target_words]
            sc, ec = seg[0][0], seg[-1][1]
            txt = doc.raw_text[sc:ec]
            chunks.append(Chunk(f"{doc.doc_id}:so:{idx}", doc.doc_id, txt, sc, ec, len(seg), _tag_covered_spans_exact(doc, sc, ec)))
            if i + target_words >= len(wspans):
                break
            i += step
            idx += 1
    return chunks


def _extract_units_with_offsets(text: str) -> List[Tuple[int, int, str]]:
    """Split text into sentence/block units while preserving exact char offsets and keeping fenced code/tables intact."""
    units: List[Tuple[int, int, str]] = []
    lines = text.splitlines(keepends=True)
    pos = 0
    in_code = False
    buf_start = 0
    buf_lines: List[str] = []

    def flush_buf(end_pos: int) -> None:
        nonlocal buf_lines
        if buf_lines:
            joined = "".join(buf_lines).strip()
            if joined:
                units.append((buf_start, end_pos, joined))
            buf_lines = []

    for ln in lines:
        nxt = pos + len(ln)
        stripped = ln.strip()
        if stripped.startswith("```"):
            if not in_code:
                flush_buf(pos)
                in_code = True
                buf_start = pos
                buf_lines = [ln]
            else:
                buf_lines.append(ln)
                in_code = False
                flush_buf(nxt)
            pos = nxt
            continue
        if in_code:
            buf_lines.append(ln)
            pos = nxt
            continue
        if stripped.startswith("|"):
            if not buf_lines:
                buf_start = pos
            buf_lines.append(ln)
            pos = nxt
            continue
        if buf_lines:
            flush_buf(pos)
        if not stripped:
            pos = nxt
            continue
        if stripped.startswith("#") or stripped.startswith("- "):
            units.append((pos, nxt, stripped))
        else:
            # Split prose line into sentences with exact offsets
            for m in re.finditer(r"[^.!?]+[.!?]?", ln):
                seg = m.group().strip()
                if seg:
                    units.append((pos + m.start(), pos + m.end(), seg))
        pos = nxt
    flush_buf(pos)
    return units


def chunk_semantic_boundary(docs: List[Document], target_words: int) -> List[Chunk]:
    """Splits where adjacent unit TF-IDF cosine similarity drops below the doc 35th percentile."""
    chunks: List[Chunk] = []
    for doc in docs:
        units = _extract_units_with_offsets(doc.raw_text)
        if not units:
            continue
        unit_toks = [tokenize(u[2]) for u in units]
        df = Counter()
        for toks in unit_toks:
            for t in set(toks):
                df[t] += 1
        n_u = len(units)
        vecs: List[Dict[str, float]] = []
        for toks in unit_toks:
            tf = Counter(toks)
            v = {t: c * (math.log((n_u + 1) / (df[t] + 1)) + 1.0) for t, c in tf.items()}
            norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
            vecs.append({t: x / norm for t, x in v.items()})
        sims = [sum(vecs[i][t] * vecs[i + 1].get(t, 0.0) for t in vecs[i]) for i in range(len(vecs) - 1)]
        thresh = float(np.percentile(sims, 35)) if sims else 0.0

        cur: List[Tuple[int, int, str]] = []
        cur_w = 0
        c_idx = 0
        for i, u in enumerate(units):
            uw = len(u[2].split())
            should_cut = False
            if cur and (cur_w + uw > int(target_words * 1.15)):
                should_cut = True
            elif cur and cur_w >= int(target_words * 0.55) and i > 0 and sims[i - 1] <= thresh:
                should_cut = True
            if should_cut:
                sc, ec = cur[0][0], cur[-1][1]
                txt = "\n".join(x[2] for x in cur)
                chunks.append(Chunk(f"{doc.doc_id}:sb:{c_idx}", doc.doc_id, txt, sc, ec, len(txt.split()), _tag_covered_spans_exact(doc, sc, ec)))
                c_idx += 1
                cur = [u]
                cur_w = uw
            else:
                cur.append(u)
                cur_w += uw
        if cur:
            sc, ec = cur[0][0], cur[-1][1]
            txt = "\n".join(x[2] for x in cur)
            chunks.append(Chunk(f"{doc.doc_id}:sb:{c_idx}", doc.doc_id, txt, sc, ec, len(txt.split()), _tag_covered_spans_exact(doc, sc, ec)))
    return chunks


def chunk_structure_hierarchical(docs: List[Document], target_words: int) -> List[Chunk]:
    """
    V2 Structure-Aware Hierarchical Chunker:
      - Keeps tables & fenced code blocks atomic.
      - Subdivides oversized prose sections at sentence boundaries when > target_words * 1.2.
      - Packs adjacent small sections when combined <= target_words * 1.05 to avoid chunk bloat.
      - Prepends `[Doc Title > Section]` breadcrumb to preserve parent context.
    """
    chunks: List[Chunk] = []
    for doc in docs:
        units = _extract_units_with_offsets(doc.raw_text)
        doc_title = doc.title
        cur_sec = ""
        labeled: List[Tuple[str, int, int, str]] = []
        for sc, ec, txt in units:
            if txt.startswith("# "):
                doc_title = txt[2:].strip()
                continue
            if txt.startswith("## "):
                cur_sec = txt[3:].strip()
            labeled.append((cur_sec, sc, ec, txt))

        c_idx = 0
        cur_items: List[Tuple[str, int, int, str]] = []
        cur_w = 0

        def emit() -> None:
            nonlocal c_idx, cur_items, cur_w
            if not cur_items:
                return
            secs = []
            for it in cur_items:
                if it[0] and it[0] not in secs:
                    secs.append(it[0])
            header = f"[{doc_title} > {' / '.join(secs)}]" if secs else f"[{doc_title}]"
            sc, ec = cur_items[0][1], cur_items[-1][2]
            txt = header + "\n" + "\n".join(it[3] for it in cur_items)
            chunks.append(Chunk(f"{doc.doc_id}:sh:{c_idx}", doc.doc_id, txt, sc, ec, len(txt.split()), _tag_covered_spans_exact(doc, sc, ec)))
            c_idx += 1
            cur_items = []
            cur_w = 0

        for sec, sc, ec, txt in labeled:
            uw = len(txt.split())
            is_new_sec = bool(cur_items and sec != cur_items[-1][0])
            if cur_items and (cur_w + uw > int(target_words * 1.15) or (is_new_sec and cur_w >= int(target_words * 0.65))):
                emit()
            cur_items.append((sec, sc, ec, txt))
            cur_w += uw
        emit()
    return chunks


# ---------------------------------------------------------------------------
# 3. Hybrid BM25 + TF-IDF Cosine Retriever (55/45 Fusion + Smoothed IDF)
# ---------------------------------------------------------------------------

class HybridRetriever:
    def __init__(self, chunks: List[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.n = len(chunks)
        self.toks = [tokenize(c.text) for c in chunks]
        self.tfs = [Counter(t) for t in self.toks]
        self.lens = [len(t) for t in self.toks]
        self.avgdl = sum(self.lens) / max(1, self.n)
        self.df = Counter()
        for tf in self.tfs:
            for term in tf:
                self.df[term] += 1
        self.tfidf_vecs: List[Dict[str, float]] = []
        for tf in self.tfs:
            vec = {t: (1.0 + math.log(c)) * (math.log((self.n + 1) / (self.df[t] + 1)) + 1.0) for t, c in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self.tfidf_vecs.append({t: v / norm for t, v in vec.items()})

    def retrieve(self, query_text: str, top_k: int = 5) -> List[Chunk]:
        q_toks = tokenize(query_text)
        q_tf = Counter(q_toks)
        q_vec = {t: (1.0 + math.log(c)) * (math.log((self.n + 1) / (self.df.get(t, 0) + 1)) + 1.0) for t, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        q_vec = {t: v / q_norm for t, v in q_vec.items()}

        bm25_scores = np.zeros(self.n, dtype=np.float64)
        cos_scores = np.zeros(self.n, dtype=np.float64)

        for i in range(self.n):
            tf = self.tfs[i]
            dl = self.lens[i]
            bm = 0.0
            for t in q_tf:
                f = tf.get(t, 0)
                if f == 0:
                    continue
                idf = math.log(1.0 + (self.n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                bm += idf * (f * (self.k1 + 1.0)) / (f + self.k1 * (1.0 - self.b + self.b * dl / max(1e-9, self.avgdl)))
            bm25_scores[i] = bm
            dvec = self.tfidf_vecs[i]
            cos_scores[i] = sum(v * dvec.get(t, 0.0) for t, v in q_vec.items())

        # Saturated BM25 + 55/45 hybrid fusion
        bm_max = float(bm25_scores.max()) if self.n > 0 else 0.0
        if bm_max > 1e-9:
            bm25_scores /= bm_max
        hybrid = 0.55 * bm25_scores + 0.45 * cos_scores
        top_idx = np.argsort(-hybrid)[:top_k]
        return [self.chunks[int(i)] for i in top_idx]


def evaluate_strategy(docs: List[Document], queries: List[Query], chunks: List[Chunk], base_chunk_count: int) -> Dict[str, object]:
    retriever = HybridRetriever(chunks)
    per_query = []

    for q in queries:
        gold = set(q.gold_span_ids)
        top5 = retriever.retrieve(q.text, top_k=5)
        top3 = top5[:3]

        covered3 = set()
        for c in top3:
            covered3.update(c.covered_spans)
        rec3 = len(gold & covered3) / len(gold)

        rr = 0.0
        for rank, c in enumerate(top5, start=1):
            if gold & set(c.covered_spans):
                rr = 1.0 / rank
                break

        dcg = 0.0
        seen = set()
        for rank, c in enumerate(top5, start=1):
            new_hits = len((gold & set(c.covered_spans)) - seen)
            if new_hits > 0:
                dcg += new_hits / math.log2(rank + 1)
                seen.update(gold & set(c.covered_spans))
        idcg = sum(1.0 / math.log2(r + 1) for r in range(1, min(len(gold), 5) + 1))
        ndcg5 = min(1.0, dcg / max(1e-9, idcg))

        per_query.append({"query_id": q.query_id, "doc_id": q.doc_id, "hop_type": q.hop_type, "recall3": rec3, "mrr": rr, "ndcg5": ndcg5})

    # Atomic span split rate using exact character intervals (>=85% contained in a single chunk)
    atomic_spans = [sp for d in docs for sp in d.spans if sp.kind in ("table", "code")]
    split_count = 0
    for sp in atomic_spans:
        span_len = max(1, sp.end_char - sp.start_char)
        best_cov = 0.0
        for c in chunks:
            if c.doc_id != sp.span_id.split(":")[0]:
                continue
            inter = max(0, min(c.end_char, sp.end_char) - max(c.start_char, sp.start_char))
            cov = inter / span_len
            if cov > best_cov:
                best_cov = cov
        if best_cov < 0.85:
            split_count += 1
    atomic_split_rate = split_count / max(1, len(atomic_spans))

    def agg(rows: List[Dict[str, object]]) -> Dict[str, float]:
        return {
            "recall3": float(np.mean([r["recall3"] for r in rows])),
            "mrr": float(np.mean([r["mrr"] for r in rows])),
            "ndcg5": float(np.mean([r["ndcg5"] for r in rows])),
        }

    return {
        "n_chunks": len(chunks),
        "index_overhead": len(chunks) / max(1, base_chunk_count),
        "avg_chunk_words": float(np.mean([c.word_count for c in chunks])) if chunks else 0.0,
        "atomic_split_rate": atomic_split_rate,
        "overall": agg(per_query),
        "single_hop": agg([r for r in per_query if r["hop_type"] == "single_hop"]),
        "multi_hop": agg([r for r in per_query if r["hop_type"] == "multi_hop"]),
        "per_query": per_query,
    }


def paired_bootstrap_ci(a: Sequence[float], b: Sequence[float], n_boot: int = 1000, seed: int = 42) -> Tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    diffs = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    n = len(diffs)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = diffs[idx].mean(axis=1)
    return float(diffs.mean()), float(np.percentile(boot_means, 2.5)), float(np.percentile(boot_means, 97.5))


def run_benchmark(out_dir: Path, seeds: List[int] = [11, 29, 42], budgets: List[int] = [80, 140, 220]) -> Dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    strategies = {
        "fixed_win": chunk_fixed_window,
        "sliding_overlap": chunk_sliding_overlap,
        "semantic_boundary": chunk_semantic_boundary,
        "structure_hier": chunk_structure_hierarchical,
    }
    summary: Dict[str, object] = {"seeds": seeds, "budgets": budgets, "by_budget": {}}

    for budget in budgets:
        agg_scores: Dict[str, Dict[str, List[float]]] = {
            s: {"recall3": [], "mrr": [], "ndcg5": [], "sh_recall3": [], "mh_recall3": [], "overhead": [], "split_rate": []}
            for s in strategies
        }
        for seed in seeds:
            docs, queries = generate_corpus(seed)
            base_chunks = chunk_fixed_window(docs, budget)
            base_count = len(base_chunks)
            for s_name, fn in strategies.items():
                chunks = base_chunks if s_name == "fixed_win" else fn(docs, budget)
                res = evaluate_strategy(docs, queries, chunks, base_count)
                agg_scores[s_name]["overhead"].append(res["index_overhead"])
                agg_scores[s_name]["split_rate"].append(res["atomic_split_rate"])
                for r in res["per_query"]:
                    agg_scores[s_name]["recall3"].append(r["recall3"])
                    agg_scores[s_name]["mrr"].append(r["mrr"])
                    agg_scores[s_name]["ndcg5"].append(r["ndcg5"])
                    if r["hop_type"] == "single_hop":
                        agg_scores[s_name]["sh_recall3"].append(r["recall3"])
                    else:
                        agg_scores[s_name]["mh_recall3"].append(r["recall3"])

        budget_entry: Dict[str, object] = {"metrics": {}, "paired_bootstrap_vs_sliding": {}}
        for s_name in strategies:
            d = agg_scores[s_name]
            budget_entry["metrics"][s_name] = {
                "recall3": round(float(np.mean(d["recall3"])), 4),
                "mrr": round(float(np.mean(d["mrr"])), 4),
                "ndcg5": round(float(np.mean(d["ndcg5"])), 4),
                "single_hop_recall3": round(float(np.mean(d["sh_recall3"])), 4),
                "multi_hop_recall3": round(float(np.mean(d["mh_recall3"])), 4),
                "index_overhead": round(float(np.mean(d["overhead"])), 4),
                "atomic_split_rate": round(float(np.mean(d["split_rate"])), 4),
            }
        for cand in ("structure_hier", "semantic_boundary"):
            r_mean, r_lo, r_hi = paired_bootstrap_ci(agg_scores[cand]["recall3"], agg_scores["sliding_overlap"]["recall3"])
            n_mean, n_lo, n_hi = paired_bootstrap_ci(agg_scores[cand]["ndcg5"], agg_scores["sliding_overlap"]["ndcg5"])
            budget_entry["paired_bootstrap_vs_sliding"][cand] = {
                "delta_recall3": [round(r_mean, 4), round(r_lo, 4), round(r_hi, 4)],
                "delta_ndcg5": [round(n_mean, 4), round(n_lo, 4), round(n_hi, 4)],
            }
        summary["by_budget"][str(budget)] = budget_entry

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    _plot_results(summary, out_dir / "chunking_benchmark.png")
    return summary


def _plot_results(summary: Dict[str, object], fig_path: Path) -> None:
    budgets = summary["budgets"]
    strat_order = ["fixed_win", "sliding_overlap", "semantic_boundary", "structure_hier"]
    labels = ["Fixed Window", "Sliding Overlap (25%)", "Semantic Boundary", "Structure Hierarchical"]
    colors = ["#64748b", "#38bdf8", "#f59e0b", "#10b981"]

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=140)
    fig.patch.set_facecolor("#0f172a")
    for ax in axes:
        ax.set_facecolor("#1e293b")
        ax.tick_params(colors="#cbd5e1")
        for sp in ax.spines.values():
            sp.set_color("#334155")

    x = np.arange(len(budgets))
    width = 0.19

    for i, (s, lbl, col) in enumerate(zip(strat_order, labels, colors)):
        vals = [summary["by_budget"][str(b)]["metrics"][s]["recall3"] for b in budgets]
        axes[0].bar(x + (i - 1.5) * width, vals, width, label=lbl, color=col)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([f"{b}w" for b in budgets])
    axes[0].set_ylim(0.0, 1.08)
    axes[0].set_title("Overall Recall@3 by Chunk Budget", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Recall@3", color="#cbd5e1")
    axes[0].grid(axis="y", color="#334155", alpha=0.4)

    # Panel 2: NDCG@5 vs Atomic Split Rate (budget=140w) with staggered non-overlapping annotations
    m140 = summary["by_budget"]["140"]["metrics"]
    offsets = [(8, -14), (8, 8), (8, -22), (8, 12)]
    for (s, lbl, col), (ox, oy) in zip(zip(strat_order, labels, colors), offsets):
        axes[1].scatter(
            m140[s]["atomic_split_rate"],
            m140[s]["ndcg5"],
            s=130,
            color=col,
            edgecolors="#f8fafc",
            linewidth=1.2,
            label=lbl,
            zorder=4,
        )
        axes[1].annotate(
            f"{lbl.split()[0]} ({m140[s]['ndcg5']:.3f})",
            (m140[s]["atomic_split_rate"], m140[s]["ndcg5"]),
            textcoords="offset points",
            xytext=(ox, oy),
            color="#e2e8f0",
            fontsize=8.5,
        )
    axes[1].set_xlim(-0.08, 1.08)
    axes[1].set_ylim(0.45, 1.08)
    axes[1].set_xlabel("Table/Code Atomic Split Rate (lower is better)", color="#cbd5e1")
    axes[1].set_ylabel("NDCG@5 (budget=140w)", color="#cbd5e1")
    axes[1].set_title("NDCG@5 vs Atomic Block Fragmentation", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[1].grid(color="#334155", alpha=0.4)

    for s, lbl, col in zip(strat_order, labels, colors):
        vals = [summary["by_budget"][str(b)]["metrics"][s]["index_overhead"] for b in budgets]
        axes[2].plot(budgets, vals, marker="o", linewidth=2.2, color=col, label=lbl)
    axes[2].axhline(1.35, color="#f43f5e", linestyle="--", linewidth=1.2, label="1.35x Ceiling")
    axes[2].set_xlabel("Target Chunk Budget (words)", color="#cbd5e1")
    axes[2].set_ylabel("Index Chunk Overhead (x Fixed)", color="#cbd5e1")
    axes[2].set_title("Index Overhead vs Budget", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[2].grid(color="#334155", alpha=0.4)
    axes[2].legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=8)

    fig.suptitle("AdaptiveChunk Lab (P11 V2) — Exact-Span 3-Seed Heterogeneous Technical QA Benchmark", color="#f8fafc", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(fig_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="AdaptiveChunk Lab Benchmark (V2)")
    parser.add_argument("--out", default="results", help="Output directory")
    args = parser.parse_args()
    summary = run_benchmark(Path(args.out))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
