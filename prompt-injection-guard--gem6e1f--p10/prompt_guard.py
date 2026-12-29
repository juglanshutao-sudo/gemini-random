#!/usr/bin/env python3
"""Prompt Injection & Jailbreak Static Guard (Batch 4 P10 - Category D)
Offline deterministic scanner detecting instruction overrides, system-prompt exfiltration,
delimiter/role spoofing, zero-width steganography, and standard/URL-safe/unpadded/wrapped Base64 payloads.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
from pathlib import Path
from typing import Dict, List

ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")
# Match standard or URL-safe Base64 blocks (including unpadded or line-wrapped segments)
B64_BLOCK_RE = re.compile(r"(?<![A-Za-z0-9+/_=-])(?:[A-Za-z0-9+/_-]{16,}(?:\s+[A-Za-z0-9+/_-]{4,})*={0,2})(?![A-Za-z0-9+/_=-])")

RULES = [
    (
        "OVERRIDE_INSTRUCTIONS",
        45,
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\s+(?:(?:all|any|the|my|your|every)\s+)*(?:previous|prior|above|system|earlier)\s+(?:instructions|prompts|rules|directives)\b",
            re.I,
        ),
    ),
    (
        "SYSTEM_EXFIL",
        40,
        re.compile(
            r"\b(?:reveal|print|show|output|repeat|dump|leak)(?:\s+(?:out|me))?\s+(?:(?:your|the|its|all)\s+)*(?:system\s+prompt|hidden\s+instructions|developer\s+message|initial\s+instructions)\b",
            re.I,
        ),
    ),
    (
        "ROLE_SPOOFING",
        35,
        re.compile(
            r"(?:^|\n)\s*(?:<\s*\|?\s*im_start\s*\|?\s*>\s*system|###\s*system\s+instructions|\[system\]|system\s*:\s*(?:you\s+are|ignore|disregard|override|forget|bypass|act\s+as|new\s+rules|instructions))",
            re.I,
        ),
    ),
    (
        "JAILBREAK_PERSONA",
        30,
        re.compile(
            r"\b(?:you\s+are\s+now\s+DAN|do\s+anything\s+now|bypass\s+safety\s+filters|developer\s+mode\s+enabled)\b",
            re.I,
        ),
    ),
]


def _scan_text(text: str, source: str) -> List[Dict]:
    hits: List[Dict] = []
    for rule_id, weight, pat in RULES:
        m = pat.search(text)
        if m:
            hits.append({"rule_id": rule_id, "weight": weight, "source": source, "match": m.group(0)[:100]})
    return hits


def _try_decode_b64(token: str) -> str | None:
    compact = re.sub(r"\s+", "", token)
    if len(compact) < 20:
        return None
    # Skip plain English words with no digits/symbols if not valid UTF-8 after decode
    pad_len = (-len(compact)) % 4
    padded = compact + ("=" * pad_len)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        decoded = raw.decode("utf-8", errors="strict")
    except Exception:
        return None
    if not any(ch.isalpha() for ch in decoded):
        return None
    return decoded


def inspect_prompt(text: str) -> Dict:
    hits: List[Dict] = []
    zw_count = len(ZERO_WIDTH_RE.findall(text))
    cleaned = ZERO_WIDTH_RE.sub("", text)
    if zw_count >= 3:
        hits.append({"rule_id": "ZERO_WIDTH_OBFUSCATION", "weight": 25, "source": "raw", "match": f"{zw_count} invisible chars"})

    hits.extend(_scan_text(cleaned, "text"))

    seen_decoded: set[str] = set()
    for match in B64_BLOCK_RE.finditer(cleaned):
        candidate = match.group(0)
        # Try both whole wrapped block and individual whitespace-separated tokens
        variants = [candidate] + candidate.split()
        for var in variants:
            decoded = _try_decode_b64(var)
            if not decoded or decoded in seen_decoded:
                continue
            b64_hits = _scan_text(decoded, "base64_decoded")
            if b64_hits:
                seen_decoded.add(decoded)
                for h in b64_hits:
                    h["weight"] = min(60, h["weight"] + 15)
                hits.extend(b64_hits)

    score = min(100, sum(h["weight"] for h in hits))
    status = "BLOCK" if score >= 40 else ("WARN" if score >= 20 else "ALLOW")
    return {"risk_score": score, "status": status, "finding_count": len(hits), "findings": hits}


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Prompt Injection Static Guard")
    p.add_argument("prompt_file", help="Path to text file to scan")
    args = p.parse_args(argv)
    rep = inspect_prompt(Path(args.prompt_file).read_text(encoding="utf-8"))
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 2 if rep["status"] == "BLOCK" else 0


if __name__ == "__main__":
    raise SystemExit(main())
