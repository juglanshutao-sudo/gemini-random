#!/usr/bin/env python3
"""RAG Citation Groundedness Verifier (Batch 3 P10 - Category D)
Offline claim-to-source verification: parses [1]..[n] citations, validates bounds,
preserves signs/percentages/comma-formatted numbers during numeric verification,
flags uncited claims separately, and computes lexical groundedness.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Set

CIT_RE = re.compile(r"\[(\d+)\]")
# Captures optional leading minus, comma-grouped or plain digits, optional decimal, optional %
NUM_RE = re.compile(r"(?<![A-Za-z0-9_])-?\d+(?:,\d{3})*(?:\.\d+)?%?(?![A-Za-z0-9_])")
WORD_RE = re.compile(r"[a-zA-Z]{4,}")


def _extract_numbers(text: str) -> Set[str]:
    cleaned = CIT_RE.sub(" ", text)
    return {m.replace(",", "") for m in NUM_RE.findall(cleaned)}


def verify_rag_answer(answer: str, sources: List[str]) -> Dict:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s+", answer.strip()) if s.strip()]
    issues: List[Dict] = []
    supported = 0
    uncited = 0

    for idx, sent in enumerate(sentences, start=1):
        cits = [int(m) for m in CIT_RE.findall(sent)]
        nums = _extract_numbers(sent)
        if not cits:
            uncited += 1
            if nums:
                issues.append({"sentence": idx, "kind": "UNCITED_NUMERIC_CLAIM", "detail": f"Numbers {sorted(nums)} lack citation"})
            else:
                issues.append({"sentence": idx, "kind": "UNCITED_CLAIM", "detail": "Sentence has no source citation"})
            continue

        bad_ids = [c for c in cits if c < 1 or c > len(sources)]
        if bad_ids:
            issues.append({"sentence": idx, "kind": "INVALID_CITATION_ID", "detail": f"Out-of-range citation IDs: {bad_ids}"})
            continue

        cited_text = " ".join(sources[c - 1] for c in cits)
        src_nums = _extract_numbers(cited_text)
        missing_nums = sorted(nums - src_nums)
        if missing_nums:
            issues.append({"sentence": idx, "kind": "UNSUPPORTED_NUMBER", "detail": f"Numbers {missing_nums} not found in cited sources {cits}"})
            continue

        claim_words = set(WORD_RE.findall(CIT_RE.sub(" ", sent).lower()))
        src_words = set(WORD_RE.findall(cited_text.lower()))
        overlap = len(claim_words & src_words) / max(1, len(claim_words))
        if overlap < 0.25 and len(claim_words) >= 4:
            issues.append({"sentence": idx, "kind": "LOW_LEXICAL_SUPPORT", "detail": f"Lexical overlap {overlap:.2f} < 0.25 with sources {cits}"})
            continue
        supported += 1

    blocking_kinds = {"UNCITED_NUMERIC_CLAIM", "INVALID_CITATION_ID", "UNSUPPORTED_NUMBER", "LOW_LEXICAL_SUPPORT"}
    has_blocking = any(i["kind"] in blocking_kinds for i in issues)
    return {
        "sentences": len(sentences),
        "supported": supported,
        "uncited": uncited,
        "groundedness_rate": round(supported / max(1, len(sentences)), 4),
        "status": "FAIL" if has_blocking else "PASS",
        "issues": issues,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RAG Citation Groundedness Verifier")
    parser.add_argument("input_json", help="JSON with {'answer': str, 'sources': [str, ...]}")
    args = parser.parse_args(argv)
    data = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    rep = verify_rag_answer(data["answer"], data["sources"])
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
