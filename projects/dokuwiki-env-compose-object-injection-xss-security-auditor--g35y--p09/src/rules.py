"""DokuWiki offline security audit rules (V2: PHP comment stripping, boolean/string matching, anchored date tag)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List, Optional, Tuple
from src.engine import Finding, is_floating_tag, is_public_port, parse_compose_file, split_image_ref, strip_php_comments

TOOL_NAME = "dokuwiki-security-auditor"


def _parse_doku_date_tag(tag: str) -> Optional[Tuple[int, int, int, str]]:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})([a-z]?)(?=$|[^a-z0-9])", tag.lower())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            imgs, ports, _ = parse_compose_file(p)
            for img, ln in imgs:
                repo, tag, has_dig = split_image_ref(img)
                if "dokuwiki" in repo.lower():
                    if is_floating_tag(tag, has_dig):
                        findings.append(Finding(
                            "DOKU-000", "MEDIUM", "Unpinned/floating DokuWiki image tag", str(p), ln,
                            f"image={img}", "Pin DokuWiki to >= 2026-07-14d.", "CVE-2026-150202"
                        ))
                    else:
                        dt = _parse_doku_date_tag(tag)
                        if dt is not None:
                            if dt < (2026, 7, 14, "c"):
                                findings.append(Finding(
                                    "DOKU-001", "HIGH", "DokuWiki vulnerable to CVE-2026-113356 (PHP Object Injection)",
                                    str(p), ln, f"image={img} (< 2026-07-14c)",
                                    "Upgrade DokuWiki to >= 2026-07-14d.", "CVE-2026-113356"
                                ))
                            if dt < (2026, 7, 14, "d"):
                                findings.append(Finding(
                                    "DOKU-002", "MEDIUM", "DokuWiki vulnerable to CVE-2026-150202 (Reflected XSS in doku.php?at=)",
                                    str(p), ln, f"image={img} (< 2026-07-14d)",
                                    "Upgrade DokuWiki to >= 2026-07-14d.", "CVE-2026-150202"
                                ))
            for ps, ln in ports:
                if is_public_port(ps):
                    findings.append(Finding(
                        "DOKU-003", "MEDIUM", "DokuWiki port exposed publicly", str(p), ln,
                        f"port={ps}", "Bind 127.0.0.1:8080:8080 behind TLS reverse proxy."
                    ))
        elif name == "local.php":
            cleaned = strip_php_comments(p.read_text(encoding="utf-8", errors="ignore"))
            for ln, raw in enumerate(cleaned.splitlines(), 1):
                s = raw.strip()
                if not s:
                    continue
                if re.search(r"""\$conf\[['"]useacl['"]\]\s*=\s*(?:0|false|['"]0['"])\b""", s, re.I):
                    findings.append(Finding(
                        "DOKU-004", "CRITICAL", "DokuWiki ACL disabled ($conf['useacl'] = 0/false)", str(p), ln,
                        s, "Enable $conf['useacl'] = 1."
                    ))
                if re.search(r"""\$conf\[['"]phpok['"]\]\s*=\s*(?:1|true|['"]1['"])\b""", s, re.I):
                    findings.append(Finding(
                        "DOKU-005", "CRITICAL", "Inline PHP execution enabled ($conf['phpok'] = 1/true)", str(p), ln,
                        s, "Set $conf['phpok'] = 0 to prevent wiki-page RCE."
                    ))
                if re.search(r"""\$conf\[['"]securecookie['"]\]\s*=\s*(?:0|false|['"]0['"])\b""", s, re.I):
                    findings.append(Finding(
                        "DOKU-006", "HIGH", "Secure session cookie disabled ($conf['securecookie'] = 0/false)", str(p), ln,
                        s, "Set $conf['securecookie'] = 1 under HTTPS."
                    ))
    return findings
