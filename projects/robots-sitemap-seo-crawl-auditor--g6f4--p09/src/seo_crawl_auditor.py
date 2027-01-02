"""Offline robots.txt (RFC 9309) & sitemap.xml crawlability auditor CLI (V2)."""

from __future__ import annotations
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    target: str
    message: str


def _valid_iso_date(val: str) -> bool:
    try:
        datetime.fromisoformat(val.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def parse_robots(text: str) -> tuple[dict[str, list[tuple[str, str]]], list[str], list[Finding]]:
    text = text.lstrip("\ufeff")
    groups: dict[str, list[tuple[str, str]]] = {}
    sitemaps: list[str] = []
    findings: list[Finding] = []
    current_agents: list[str] = []
    saw_rule = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            findings.append(Finding("ROB001", "MEDIUM", f"L{lineno}", f"Malformed robots.txt line missing ':': '{line}'"))
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        kl = key.lower()
        if kl == "user-agent":
            if saw_rule:
                current_agents = []
                saw_rule = False
            agent = val.lower()
            current_agents.append(agent)
            groups.setdefault(agent, [])
        elif kl in ("allow", "disallow"):
            if not current_agents:
                findings.append(Finding("ROB002", "HIGH", f"L{lineno}", f"Orphaned '{key}' rule before any User-agent directive."))
                continue
            saw_rule = True
            for ag in current_agents:
                groups[ag].append((kl, val))
        elif kl == "sitemap":
            sitemaps.append(val)
            p = urlparse(val)
            if p.scheme not in ("http", "https") or not p.netloc:
                findings.append(Finding("ROB003", "HIGH", f"L{lineno}", f"Sitemap directive must be an absolute HTTP(S) URL: '{val}'"))

    for rule, path in groups.get("*", []):
        if rule == "disallow" and path == "/":
            findings.append(Finding("ROB004", "HIGH", "User-agent: *", "Wildcard 'Disallow: /' blocks all crawlers from the entire site."))
    return groups, sitemaps, findings


def _pattern_to_regex(pattern: str) -> re.Pattern:
    end_anchor = pattern.endswith("$")
    core = pattern[:-1] if end_anchor else pattern
    core = re.sub(r"\*+", "*", core)  # prevent ReDoS from repeated wildcards
    esc = re.escape(core).replace(r"\*", ".*")
    return re.compile("^" + esc + ("$" if end_anchor else ""))


def _select_agent_rules(groups: dict[str, list[tuple[str, str]]], user_agent: str) -> list[tuple[str, str]]:
    ag = user_agent.lower()
    # RFC 9309 longest prefix match on product token before falling back to '*'
    best_ag = None
    for k in groups:
        if k != "*" and ag.startswith(k):
            if best_ag is None or len(k) > len(best_ag):
                best_ag = k
    if best_ag is not None:
        return groups[best_ag]
    return groups.get("*", [])


def is_allowed(groups: dict[str, list[tuple[str, str]]], user_agent: str, path: str) -> bool:
    rules = _select_agent_rules(groups, user_agent)
    best_len = -1
    best_allow = True
    for kind, pattern in rules:
        if not pattern:
            continue
        if _pattern_to_regex(pattern).match(path):
            plen = len(pattern)
            if plen > best_len or (plen == best_len and kind == "allow"):
                best_len = plen
                best_allow = kind == "allow"
    return best_allow


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def audit_sitemap_xml(xml_text: str, robots_groups: dict[str, list[tuple[str, str]]] | None = None) -> list[Finding]:
    xml_text = xml_text.lstrip("\ufeff")
    if "<!DOCTYPE" in xml_text.upper() or "<!ENTITY" in xml_text.upper():
        return [Finding("MAP000", "HIGH", "sitemap.xml", "Rejected XML containing DOCTYPE/ENTITY declarations.")]
    findings: list[Finding] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return [Finding("MAP000", "HIGH", "sitemap.xml", f"Invalid XML syntax: {exc}")]

    urls = [el for el in root if _local_tag(el.tag) == "url"]
    if len(urls) > 50_000:
        findings.append(Finding("MAP001", "HIGH", "sitemap.xml", f"Sitemap exceeds 50,000 URL protocol limit ({len(urls)})."))
    seen = set()
    for idx, url_el in enumerate(urls):
        loc_el = next((c for c in url_el if _local_tag(c.tag) == "loc"), None)
        lastmod_el = next((c for c in url_el if _local_tag(c.tag) == "lastmod"), None)
        if loc_el is None or not (loc_el.text or "").strip():
            findings.append(Finding("MAP002", "HIGH", f"url[{idx}]", "Missing <loc> element."))
            continue
        loc = loc_el.text.strip()
        parsed = urlparse(loc)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            findings.append(Finding("MAP003", "HIGH", f"url[{idx}]", f"Non-absolute or invalid <loc> URL: '{loc}'"))
        if loc in seen:
            findings.append(Finding("MAP004", "MEDIUM", f"url[{idx}]", f"Duplicate <loc> URL: '{loc}'"))
        seen.add(loc)
        if lastmod_el is not None and (lastmod_el.text or "").strip():
            lm = lastmod_el.text.strip()
            if not _valid_iso_date(lm):
                findings.append(Finding("MAP005", "MEDIUM", f"url[{idx}]", f"Invalid W3C ISO-8601 <lastmod>: '{lm}'"))
        if robots_groups is not None:
            target = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
            if not is_allowed(robots_groups, "*", target):
                findings.append(Finding("MAP006", "HIGH", f"url[{idx}]", f"Sitemap URL '{loc}' is blocked by robots.txt!"))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit robots.txt (RFC 9309) and sitemap.xml.")
    ap.add_argument("--robots", help="Path to robots.txt")
    ap.add_argument("--sitemap", help="Path to sitemap.xml")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    findings: list[Finding] = []
    groups = None
    if args.robots:
        groups, _, rf = parse_robots(Path(args.robots).read_text(encoding="utf-8-sig"))
        findings.extend(rf)
    if args.sitemap:
        findings.extend(audit_sitemap_xml(Path(args.sitemap).read_text(encoding="utf-8-sig"), groups))
    if args.as_json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.target}): {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
