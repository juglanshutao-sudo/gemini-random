#!/usr/bin/env python3
"""
RFC 9309 robots.txt Security & Crawler Policy Auditor (P07).
Implements RFC 9309 group parsing, longest product-token User-agent matching,
longest-match Allow/Disallow precedence, and security checks (sensitive path
disclosure, accidental site-wide block, cleartext Sitemaps, orphan directives,
and oversized files >500 KiB).
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

SENSITIVE_PATTERNS = re.compile(
    r"/(admin|wp-admin|phpmyadmin|backup|backups|db|database|internal|staging|secret|private|\.git|\.env|config|debug|metrics|actuator)(?:/|$|\?|#)",
    re.IGNORECASE,
)

def parse_robots(text: str) -> dict:
    if text.startswith("\ufeff"):
        text = text[1:]
    groups = []
    sitemaps = []
    orphan_rules = []
    nonstandard = []
    cur_agents = []
    cur_rules = []
    seen_rule_in_group = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            nonstandard.append((lineno, raw.strip()))
            continue
        field, value = line.split(":", 1)
        field_l = field.strip().lower()
        value = value.strip()
        if field_l == "user-agent":
            if seen_rule_in_group:
                groups.append({"agents": cur_agents, "rules": cur_rules})
                cur_agents = []
                cur_rules = []
                seen_rule_in_group = False
            cur_agents.append(value.lower())
        elif field_l in ("allow", "disallow"):
            if not cur_agents:
                orphan_rules.append((lineno, field_l, value))
            else:
                cur_rules.append({"type": field_l, "path": value, "line": lineno})
                seen_rule_in_group = True
        elif field_l == "sitemap":
            sitemaps.append({"url": value, "line": lineno})
        else:
            nonstandard.append((lineno, f"{field.strip()}: {value}"))
    if cur_agents:
        groups.append({"agents": cur_agents, "rules": cur_rules})
    return {
        "groups": groups,
        "sitemaps": sitemaps,
        "orphan_rules": orphan_rules,
        "nonstandard": nonstandard,
        "byte_size": len(text.encode("utf-8")),
    }

def pattern_to_regex(pat: str) -> re.Pattern:
    anchored = pat.endswith("$")
    core = pat[:-1] if anchored else pat
    parts = [re.escape(p) for p in core.split("*")]
    rx = "^" + ".*".join(parts) + ("$" if anchored else "")
    return re.compile(rx)

def is_allowed(parsed: dict, user_agent: str, path: str) -> bool:
    ua = user_agent.lower()
    # RFC 9309 Section 2.2.1: longest matching product-token prefix wins; fallback to '*'
    best_agent_len = -1
    chosen = []
    for g in parsed["groups"]:
        g_best = -1
        for a in g["agents"]:
            if a and a != "*" and ua.startswith(a):
                if len(a) > g_best:
                    g_best = len(a)
        if g_best > best_agent_len:
            best_agent_len = g_best
            chosen = [g]
        elif g_best == best_agent_len and g_best >= 0:
            chosen.append(g)
    if not chosen:
        chosen = [g for g in parsed["groups"] if "*" in g["agents"]]

    matched_rules = []
    for g in chosen:
        matched_rules.extend(g["rules"])

    best_len = -1
    best_allow = True
    for r in matched_rules:
        if r["path"] == "":
            continue
        if pattern_to_regex(r["path"]).search(path):
            plen = len(r["path"])
            if plen > best_len or (plen == best_len and r["type"] == "allow"):
                best_len = plen
                best_allow = (r["type"] == "allow")
    return best_allow

def audit_robots(text: str) -> dict:
    parsed = parse_robots(text)
    findings = []

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "line": line,
            "message": message,
            "remediation": remediation,
        })

    if parsed["byte_size"] > 500 * 1024:
        add("ROB-001", "HIGH", 0,
            f"robots.txt is {parsed['byte_size']} bytes, exceeding the RFC 9309 500 KiB limit.",
            "Trim robots.txt below 512,000 bytes so crawlers do not truncate trailing rules.")

    for lineno, ftype, val in parsed["orphan_rules"]:
        add("ROB-002", "MEDIUM", lineno,
            f"Orphan '{ftype}: {val}' appears before any User-agent line and is ignored under RFC 9309.",
            "Place a 'User-agent:' header above this directive.")

    for g in parsed["groups"]:
        for r in g["rules"]:
            if r["type"] == "disallow":
                if SENSITIVE_PATTERNS.search(r["path"]):
                    add("ROB-003", "HIGH", r["line"],
                        f"Sensitive path '{r['path']}' listed in Disallow acts as a public reconnaissance map.",
                        "Protect sensitive endpoints with authentication/IP allowlists and noindex headers rather than listing them in robots.txt.")
                if "*" in g["agents"] and r["path"] == "/":
                    # Only suppress site-wide block warning if a broad Allow (root or directory) exists
                    broad_allow = any(
                        x["type"] == "allow" and (x["path"] == "/" or x["path"].endswith("/"))
                        for x in g["rules"]
                    )
                    if not broad_allow:
                        add("ROB-004", "MEDIUM", r["line"],
                            "Wildcard 'User-agent: *' with 'Disallow: /' blocks all compliant search crawlers (even if a single static asset is allowed).",
                            "Confirm this is intentional (e.g. staging) or add explicit directory-level Allow rules.")

    for sm in parsed["sitemaps"]:
        p = urlparse(sm["url"])
        if p.scheme.lower() != "https":
            add("ROB-005", "LOW", sm["line"],
                f"Sitemap URL '{sm['url']}' does not use https://.",
                "Serve Sitemap over HTTPS and update the Sitemap directive.")

    for lineno, raw in parsed["nonstandard"]:
        add("ROB-006", "LOW", lineno,
            f"Non-standard or malformed directive '{raw}' is not part of RFC 9309.",
            "Remove non-standard directives (e.g., Crawl-delay is ignored by Googlebot) or document crawler-specific intent.")

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings, "parsed": parsed}

def run_self_test():
    bad = """\ufeffDisallow: /orphan
User-agent: *
Disallow: /admin/
Disallow: /backups/db.sql
Disallow: /
Allow: /favicon.ico
Crawl-delay: 10
Sitemap: http://example.com/sitemap.xml
"""
    res_bad = audit_robots(bad)
    ids = {f["rule_id"] for f in res_bad["findings"]}
    assert {"ROB-002", "ROB-003", "ROB-004", "ROB-005", "ROB-006"}.issubset(ids), ids

    # Test RFC 9309 longest-match precedence & product-token prefix match (Googlebot -> Googlebot-Image)
    good = """User-agent: Googlebot
Disallow: /private/
Allow: /private/public-doc.html
User-agent: *
Disallow: /
Sitemap: https://example.com/sitemap.xml
"""
    res_good = audit_robots(good)
    assert not is_allowed(res_good["parsed"], "Googlebot-Image", "/private/secret.html")
    assert is_allowed(res_good["parsed"], "Googlebot-Image", "/private/public-doc.html")
    assert is_allowed(res_good["parsed"], "Googlebot-Image", "/index.html")
    assert not is_allowed(res_good["parsed"], "OtherBot", "/index.html")

    # Verify /configuration-guide does not false-positive ROB-003
    clean = """User-agent: *
Disallow: /search?
Disallow: /configuration-guide
Sitemap: https://example.com/sitemap.xml
"""
    res_clean = audit_robots(clean)
    assert res_clean["findings_count"] == 0 and res_clean["score"] == 100, res_clean
    print(f"RFC9309 ROBOTS AUDITOR SELF-TEST PASS (bad_score={res_bad['score']}, clean_score={res_clean['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit robots.txt against RFC 9309 and security best practices.")
    ap.add_argument("robots_file", nargs="?", help="Path to robots.txt")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test or not args.robots_file:
        run_self_test()
        return
    res = audit_robots(Path(args.robots_file).read_text(encoding="utf-8"))
    print(json.dumps({k: v for k, v in res.items() if k != "parsed"}, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
