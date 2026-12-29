#!/usr/bin/env python3
"""Local Hybrid SQLite FTS5 (BM25) + TF-IDF Cosine Evidence Workbench.
Addresses real pitfalls from local-rag-mcp, groundrails, and Agentic-RAG:
- Heading-aware chunking (never crosses heading boundaries) with exact char_start / char_end spans
- Safe FTS5 query sanitizer (prevents crashes on C++, quotes, hyphens)
- Negated bm25() normalization + explicit score_parts (lexical, tfidf_cosine, fused)
- Deterministic CPU-only claim verifier returning Grounded / Contradiction (numeric mismatch) / Unsupported
- Exports auditable Markdown Evidence Pack
"""
from __future__ import annotations
import argparse, json, math, pathlib, re, sqlite3, sys
from collections import Counter

TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+|[\u4e00-\u9fff]")
NUM_RE = re.compile(r"(?<!\w)\d+(?:\.\d+)?%?(?!\w)")
NEG_CUES = ("not", "never", "no", "cannot", "doesn't", "unsupported", "不支持", "不能", "非", "无")
STOPWORDS = {"the", "a", "an", "is", "are", "was", "were", "in", "on", "of", "to", "for", "and", "or", "with", "that", "this", "by", "as", "at", "be"}


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOPWORDS]


def sanitize_fts5(query: str) -> str:
    toks = [t for t in TOKEN_RE.findall(query) if len(t) >= 2]
    if not toks:
        return '""'
    return " OR ".join(f'"{t}"' for t in toks[:12])


def chunk_markdown(doc_path: pathlib.Path) -> list[dict]:
    raw = doc_path.read_text(encoding="utf-8")
    chunks = []
    heading = doc_path.stem
    buf_lines, start_pos, cur_pos = [], 0, 0
    def flush(end_pos):
        text = "\n".join(buf_lines).strip()
        if text:
            chunks.append({"doc": doc_path.name, "heading": heading, "text": text, "char_start": start_pos, "char_end": end_pos})
        buf_lines.clear()
    for line in raw.splitlines(keepends=True):
        s = line.strip()
        if s.startswith("#"):
            flush(cur_pos)
            heading = s.lstrip("#").strip()
        elif s == "":
            flush(cur_pos)
        else:
            if not buf_lines:
                start_pos = cur_pos
            buf_lines.append(s)
        cur_pos += len(line)
    flush(cur_pos)
    return chunks


class EvidenceWorkbench:
    def __init__(self, db_path: str = ":memory:"):
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY,
                doc TEXT, heading TEXT, text TEXT,
                char_start INTEGER, char_end INTEGER,
                tf_json TEXT
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                heading, text, content='chunks', content_rowid='id'
            );
            CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
                INSERT INTO chunks_fts(rowid, heading, text) VALUES (new.id, new.heading, new.text);
            END;
        """)
        self.idf: dict[str, float] = {}
        self.n_docs = 0

    def index_folder(self, folder: pathlib.Path) -> int:
        all_chunks = []
        for fp in sorted(list(folder.glob("*.md")) + list(folder.glob("*.txt"))):
            all_chunks.extend(chunk_markdown(fp))
        df = Counter()
        tfs = []
        for ch in all_chunks:
            toks = tokenize(ch["heading"] + " " + ch["text"])
            cnt = Counter(toks)
            tfs.append(cnt)
            for tok in cnt:
                df[tok] += 1
        self.n_docs = max(len(all_chunks), 1)
        self.idf = {tok: math.log((1 + self.n_docs) / (1 + c)) + 1.0 for tok, c in df.items()}
        for ch, cnt in zip(all_chunks, tfs):
            self.conn.execute(
                "INSERT INTO chunks(doc, heading, text, char_start, char_end, tf_json) VALUES (?,?,?,?,?,?)",
                (ch["doc"], ch["heading"], ch["text"], ch["char_start"], ch["char_end"], json.dumps(dict(cnt))),
            )
        self.conn.commit()
        return len(all_chunks)

    def _tfidf_vec(self, cnt: dict[str, int]) -> dict[str, float]:
        vec = {t: (1.0 + math.log(c)) * self.idf.get(t, 1.0) for t, c in cnt.items() if c > 0}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        # 1. FTS5 BM25 (note: SQLite bm25() is negative, more negative = better)
        fts_q = sanitize_fts5(query)
        fts_scores = {}
        try:
            rows = self.conn.execute(
                "SELECT rowid, bm25(chunks_fts) FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT 20",
                (fts_q,),
            ).fetchall()
            if rows:
                best = min(r[1] for r in rows)
                worst = max(r[1] for r in rows)
                span = abs(worst - best) or 1.0
                for rid, raw_b in rows:
                    fts_scores[rid] = 1.0 - (raw_b - best) / span if len(rows) > 1 else 1.0
        except sqlite3.OperationalError:
            pass

        # 2. TF-IDF cosine across all chunks
        q_vec = self._tfidf_vec(Counter(tokenize(query)))
        all_rows = self.conn.execute("SELECT id, doc, heading, text, char_start, char_end, tf_json FROM chunks").fetchall()
        scored = []
        for rid, doc, heading, text, cs, ce, tfj in all_rows:
            d_vec = self._tfidf_vec(json.loads(tfj))
            cos = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
            lex = fts_scores.get(rid, 0.0)
            final = 0.55 * lex + 0.45 * cos
            if final > 0.01:
                scored.append({
                    "chunk_id": rid, "doc": doc, "heading": heading, "text": text,
                    "char_start": cs, "char_end": ce,
                    "score_parts": {"lexical_bm25": round(lex, 4), "tfidf_cosine": round(cos, 4), "final": round(final, 4)},
                })
        scored.sort(key=lambda x: x["score_parts"]["final"], reverse=True)
        return scored[:top_k]

    def verify_claim(self, claim: str) -> dict:
        hits = self.search(claim, top_k=3)
        if not hits:
            return {"claim": claim, "verdict": "UNSUPPORTED", "reason": "No matching evidence passage", "citation": None}
        top = hits[0]
        c_toks = set(tokenize(claim))
        p_toks = set(tokenize(top["text"]))
        overlap = len(c_toks & p_toks) / max(len(c_toks), 1)
        c_nums = set(NUM_RE.findall(claim))
        p_nums = set(NUM_RE.findall(top["text"]))

        if overlap < 0.30 or top["score_parts"]["tfidf_cosine"] < 0.18:
            return {"claim": claim, "verdict": "UNSUPPORTED", "overlap": round(overlap, 3), "reason": "Low lexical/semantic overlap with top passage", "citation": None}
        def _norm_n(tok: str):
            pct = tok.endswith("%")
            return (round(float(tok[:-1] if pct else tok), 6), pct)
        c_norm, p_norm = {_norm_n(x) for x in c_nums}, {_norm_n(x) for x in p_nums}
        if c_norm and p_norm and not (c_norm <= p_norm):
            return {
                "claim": claim, "verdict": "CONTRADICTION", "overlap": round(overlap, 3),
                "reason": f"Numeric mismatch: claim has {sorted(c_nums)} vs passage {sorted(p_nums)}",
                "citation": {"doc": top["doc"], "heading": top["heading"], "span": [top["char_start"], top["char_end"]]},
            }
        c_neg = any(cue in claim.lower() for cue in NEG_CUES)
        p_neg = any(cue in top["text"].lower() for cue in NEG_CUES)
        if c_neg != p_neg:
            return {
                "claim": claim, "verdict": "CONTRADICTION", "overlap": round(overlap, 3),
                "reason": "Negation polarity mismatch between claim and cited passage",
                "citation": {"doc": top["doc"], "heading": top["heading"], "span": [top["char_start"], top["char_end"]]},
            }
        return {
            "claim": claim, "verdict": "GROUNDED", "overlap": round(overlap, 3),
            "citation": {"doc": top["doc"], "heading": top["heading"], "span": [top["char_start"], top["char_end"]], "snippet": top["text"]},
        }

    def export_markdown_pack(self, claims: list[str], out_path: pathlib.Path) -> list[dict]:
        verdicts = [self.verify_claim(c) for c in claims]
        lines = ["# Evidence Verification Pack (Local SQLite FTS5 + TF-IDF)", ""]
        for i, v in enumerate(verdicts, 1):
            lines.append(f"## Claim {i}: [{v['verdict']}]")
            lines.append(f"- **Statement**: {v['claim']}")
            if v.get("citation"):
                c = v["citation"]
                lines.append(f"- **Citation**: `{c['doc']}` › `{c['heading']}` (chars `{c['span'][0]}–{c['span'][1]}`)")
            if v.get("reason"):
                lines.append(f"- **Audit Note**: {v['reason']}")
            lines.append("")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return verdicts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("corpus_dir", type=pathlib.Path)
    p.add_argument("--claims", nargs="+", required=True)
    p.add_argument("--out-md", type=pathlib.Path, required=True)
    args = p.parse_args()
    wb = EvidenceWorkbench()
    n = wb.index_folder(args.corpus_dir)
    verdicts = wb.export_markdown_pack(args.claims, args.out_md)
    print(json.dumps({"indexed_chunks": n, "verdicts": verdicts}, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
