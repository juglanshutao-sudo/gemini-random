#!/usr/bin/env python3
"""SRT/WebVTT Timing Repair, Two-Point Linear FPS Drift Resync, Overlap Resolver & CPS QC Linter."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict

TIME_RE = re.compile(r"(?:(\d{2,}):)?(\d{2}):(\d{2})[,.](\d{3})")


@dataclass
class Cue:
    index: int
    start_ms: int
    end_ms: int
    text: str


def parse_ts(s: str) -> int:
    m = TIME_RE.search(s.strip())
    if not m:
        raise ValueError(f"Invalid timestamp: {s}")
    h_s, mi_s, sec_s, ms_s = m.groups()
    h, mi, sec, ms = int(h_s or 0), int(mi_s), int(sec_s), int(ms_s)
    return ((h * 3600 + mi * 60 + sec) * 1000) + ms


def fmt_ts(ms: int, vtt: bool = False) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3_600_000)
    mi, rem = divmod(rem, 60_000)
    sec, rem = divmod(rem, 1000)
    sep = "." if vtt else ","
    return f"{h:02d}:{mi:02d}:{sec:02d}{sep}{rem:03d}"


def parse_subtitles(raw: str) -> list[Cue]:
    raw = raw.lstrip("\ufeff").replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", raw.strip())
    cues = []
    idx = 1
    for blk in blocks:
        lines = [l for l in blk.split("\n") if l.strip() != ""]
        if not lines or lines[0].startswith("WEBVTT") or lines[0].startswith("NOTE"):
            continue
        arrow_i = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if arrow_i is None:
            continue
        left, right = lines[arrow_i].split("-->", 1)
        start_ms = parse_ts(left)
        end_ms = parse_ts(right.split()[0])
        text = "\n".join(lines[arrow_i + 1 :]).strip()
        cues.append(Cue(idx, start_ms, end_ms, text))
        idx += 1
    return cues


def serialize_subtitles(cues: list[Cue], vtt: bool = False) -> str:
    out = ["WEBVTT\n"] if vtt else []
    for i, c in enumerate(cues, 1):
        head = f"{fmt_ts(c.start_ms, vtt)} --> {fmt_ts(c.end_ms, vtt)}"
        if vtt:
            out.append(f"{head}\n{c.text}\n")
        else:
            out.append(f"{i}\n{head}\n{c.text}\n")
    return "\n".join(out)


def linear_resync(cues: list[Cue], scale: float = 1.0, offset_ms: float = 0.0) -> list[Cue]:
    out = []
    for c in cues:
        s_raw = int(round(c.start_ms * scale + offset_ms))
        e_raw = int(round(c.end_ms * scale + offset_ms))
        if e_raw <= 0:
            continue  # V2 fix: drop fully-negative cues instead of 1ms ghost cues
        s = max(0, s_raw)
        e = max(s + 1, e_raw)
        out.append(Cue(len(out) + 1, s, e, c.text))
    return out


def two_point_resync(cues: list[Cue], s1: int, t1: int, s2: int, t2: int) -> tuple[list[Cue], float, float]:
    if s2 == s1:
        raise ValueError("Two sync anchor points must have distinct source times")
    scale = (t2 - t1) / (s2 - s1)
    offset = t1 - scale * s1
    return linear_resync(cues, scale=scale, offset_ms=offset), scale, offset


def qc_check(cues: list[Cue], max_cps: float = 17.0, max_lines: int = 2, max_chars_per_line: int = 42, min_gap_ms: int = 40) -> list[dict]:
    issues = []
    for i, c in enumerate(cues):
        dur_s = max((c.end_ms - c.start_ms) / 1000.0, 0.001)
        plain = re.sub(r"<[^>]+>", "", c.text)
        chars = len(plain.replace("\n", ""))
        cps = chars / dur_s
        if c.end_ms <= c.start_ms:
            issues.append({"cue": c.index, "code": "NEG_DUR", "severity": "error", "detail": f"Non-positive duration ({c.end_ms - c.start_ms}ms)"})
        if cps > max_cps:
            issues.append({"cue": c.index, "code": "HIGH_CPS", "severity": "warning", "detail": f"{cps:.1f} CPS > {max_cps} CPS"})
        lines = plain.split("\n")
        if len(lines) > max_lines:
            issues.append({"cue": c.index, "code": "TOO_MANY_LINES", "severity": "warning", "detail": f"{len(lines)} lines > {max_lines}"})
        if any(len(l) > max_chars_per_line for l in lines):
            issues.append({"cue": c.index, "code": "LONG_LINE", "severity": "warning", "detail": f"Line length {max(len(l) for l in lines)} > {max_chars_per_line}"})
        if i > 0:
            gap = c.start_ms - cues[i - 1].end_ms
            if gap <= 0:
                issues.append({"cue": c.index, "code": "OVERLAP", "severity": "error", "detail": f"Overlaps/touches previous cue by {gap}ms (YouTube-unsafe)"})
            elif gap < min_gap_ms:
                issues.append({"cue": c.index, "code": "TIGHT_GAP", "severity": "warning", "detail": f"Gap {gap}ms < {min_gap_ms}ms"})
    return issues


def resolve_overlaps(cues: list[Cue], min_gap_ms: int = 40) -> tuple[list[Cue], int]:
    fixed = [Cue(c.index, c.start_ms, c.end_ms, c.text) for c in cues]
    fixes = 0
    for i in range(1, len(fixed)):
        prev, cur = fixed[i - 1], fixed[i]
        if cur.start_ms < prev.end_ms + min_gap_ms:
            target_end = cur.start_ms - min_gap_ms
            if target_end > prev.start_ms + 250:
                prev.end_ms = target_end
            else:
                cur.start_ms = prev.end_ms + min_gap_ms
                if cur.end_ms <= cur.start_ms + 250:
                    cur.end_ms = cur.start_ms + 500
            fixes += 1
    return fixed, fixes


def main():
    p = argparse.ArgumentParser(description="SRT/VTT Linear Resync & QC Linter")
    p.add_argument("input", type=pathlib.Path)
    p.add_argument("--fps-from", type=float, default=None)
    p.add_argument("--fps-to", type=float, default=None)
    p.add_argument("--shift-ms", type=float, default=0.0)
    p.add_argument("--anchor1", default=None, help="SRC=DST first anchor")
    p.add_argument("--anchor2", default=None, help="SRC=DST second anchor")
    p.add_argument("--fix-overlaps", action="store_true")
    p.add_argument("--max-cps", type=float, default=17.0)
    p.add_argument("--out", type=pathlib.Path, default=None)
    p.add_argument("--vtt", action="store_true")
    p.add_argument("--report", type=pathlib.Path, default=None)
    args = p.parse_args()

    cues = parse_subtitles(args.input.read_text(encoding="utf-8"))
    before_issues = qc_check(cues, max_cps=args.max_cps)
    scale = (args.fps_from / args.fps_to) if (args.fps_from and args.fps_to) else 1.0
    if args.anchor1 and args.anchor2:
        a1s, a1t = args.anchor1.split("=", 1)
        a2s, a2t = args.anchor2.split("=", 1)
        cues, scale, _ = two_point_resync(cues, parse_ts(a1s), parse_ts(a1t), parse_ts(a2s), parse_ts(a2t))
    elif scale != 1.0 or args.shift_ms != 0.0:
        cues = linear_resync(cues, scale=scale, offset_ms=args.shift_ms)
    overlap_fixes = 0
    if args.fix_overlaps:
        cues, overlap_fixes = resolve_overlaps(cues)
    after_issues = qc_check(cues, max_cps=args.max_cps)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(serialize_subtitles(cues, vtt=args.vtt), encoding="utf-8")
    summary = {
        "cues": len(cues), "scale": scale, "shift_ms": args.shift_ms,
        "overlap_fixes": overlap_fixes,
        "issues_before": len(before_issues), "issues_after": len(after_issues),
        "remaining_issues": after_issues,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    sys.exit(1 if any(x["severity"] == "error" for x in after_issues) else 0)

if __name__ == "__main__":
    main()
