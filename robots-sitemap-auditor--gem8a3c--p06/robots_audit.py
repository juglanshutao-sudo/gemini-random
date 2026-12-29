#!/usr/bin/env python3
"""RFC 9309 robots.txt & XML Sitemap Compliance Auditor CLI (Batch 5 P06 - Category C)
Zero-dependency parser & auditor implementing RFC 9309 longest-match precedence,
most-specific User-agent selection, wildcard (*) and end-anchor ($) path matching,
and cross-checking XML sitemap <url><loc> URLs against robots.txt disallow rules.
"""
from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse


def _compile_pattern(pattern: str) -> re.Pattern:
    anchored = pattern.endswith("$")
    core = pattern[:-1] if anchored else pattern
    parts = [re.escape(seg) for seg in core.split("*")]
    regex = "^" + ".*".join(parts) + ("$" if anchored else "")
    return re.compile(regex)


def parse_robots(text: str) -> Dict:
    groups: List[Dict] = []
    sitemaps: List[str] = []
    cur_agents: List[str] = []
    cur_rules: List[Tuple[str, str]] = []
    seen_rule = False

    def flush():
        nonlocal cur_agents, cur_rules, seen_rule
        if cur_agents:
            groups.append({"agents": [a.lower() for a in cur_agents], "rules": list(cur_rules)})
        cur_agents, cur_rules, seen_rule = [], [], False

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, val = [x.strip() for x in line.split(":", 1)]
        fl = field.lower()
        if fl == "user-agent":
            if seen_rule:
                flush()
            cur_agents.append(val)
        elif fl in ("allow", "disallow"):
            seen_rule = True
            cur_rules.append((fl, val))
        elif fl == "sitemap":
            sitemaps.append(val)
    flush()
    return {"groups": groups, "sitemaps": sitemaps}


def is_allowed(robots: Dict, path: str, user_agent: str = "Googlebot") -> Tuple[bool, str | None]:
    ua = user_agent.lower().split("/", 1)[0]
    # RFC 9309: select only the most-specific (longest) matching User-agent token(s);
    # require exact product token match or explicit prefix only when exact token matches
    best_agent_len = 0
    specific_groups: List[Dict] = []
    for g in robots["groups"]:
        matched_lens = [len(a) for a in g["agents"] if a != "*" and (ua == a or ua.startswith(a + "-"))]
        if matched_lens:
            mx = max(matched_lens)
            if mx > best_agent_len:
                best_agent_len = mx
                specific_groups = [g]
            elif mx == best_agent_len:
                specific_groups.append(g)

    target_groups = specific_groups if specific_groups else [g for g in robots["groups"] if "*" in g["agents"]]
    matched_rules: List[Tuple[str, str]] = []
    for g in target_groups:
        matched_rules.extend(g["rules"])

    best_len = -1
    best_kind = "allow"
    best_pat: str | None = None
    for kind, pat in matched_rules:
        if kind == "disallow" and pat == "":
            continue
        if not pat:
            continue
        if _compile_pattern(pat).search(path):
            # Compare octet length excluding trailing $ anchor so /foo vs /foo$ tie favors Allow
            plen = len(pat[:-1].encode("utf-8")) if pat.endswith("$") else len(pat.encode("utf-8"))
            if plen > best_len or (plen == best_len and kind == "allow"):
                best_len = plen
                best_kind = kind
                best_pat = pat
    return (best_kind == "allow"), best_pat


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def audit_robots_and_sitemap(robots_text: str, sitemap_xml: str, user_agent: str = "Googlebot") -> Dict:
    robots = parse_robots(robots_text)
    root = ET.fromstring(sitemap_xml)
    urls: List[str] = []
    for url_el in root.iter():
        if _local_tag(url_el.tag) in ("url", "sitemap"):
            for child in list(url_el):
                if _local_tag(child.tag) == "loc" and child.text:
                    urls.append(child.text.strip())

    seen = set()
    duplicates: List[str] = []
    malformed: List[str] = []
    blocked: List[Dict] = []

    for u in urls:
        if u in seen:
            duplicates.append(u)
        seen.add(u)
        parsed = urlparse(u)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            malformed.append(u)
            continue
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        allowed, rule = is_allowed(robots, path, user_agent)
        if not allowed:
            blocked.append({"url": u, "matched_disallow": rule})

    status = "FAIL" if (blocked or malformed or duplicates) else "PASS"
    return {
        "status": status,
        "user_agent": user_agent,
        "sitemap_url_count": len(urls),
        "robots_sitemaps": robots["sitemaps"],
        "blocked_urls": blocked,
        "duplicate_urls": duplicates,
        "malformed_urls": malformed,
    }


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="RFC 9309 robots.txt & XML Sitemap Auditor")
    p.add_argument("robots_file")
    p.add_argument("sitemap_file")
    p.add_argument("--agent", default="Googlebot")
    args = p.parse_args(argv)
    rep = audit_robots_and_sitemap(
        Path(args.robots_file).read_text(encoding="utf-8"),
        Path(args.sitemap_file).read_text(encoding="utf-8"),
        args.agent,
    )
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
