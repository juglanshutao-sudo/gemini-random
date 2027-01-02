"""Mailcow & SOGo offline hardening rules (CVE-2026-160795 actively exploited)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _read_extra_kv(target_dir: Path, names: Tuple[str, ...]) -> Dict[str, Tuple[str, int, str]]:
    out: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target_dir.rglob("*")):
        if p.is_file() and p.name in names:
            rp = rel_path(p, target_dir)
            for k, (v, ln) in parse_env_file(p).items():
                out[k] = (v, ln, rp)
    return out


MAILCOW_RE = re.compile(r"(20\d{2})-(\d{2})([a-z]?)", re.I)


def _mailcow_lt_2026_12b(tag: str) -> bool:
    m = MAILCOW_RE.search(tag)
    if not m:
        return False
    yr, mo, suf = int(m.group(1)), int(m.group(2)), m.group(3).lower()
    return (yr, mo) < (2026, 12) or ((yr, mo) == (2026, 12) and suf in ("", "a"))


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k] = (v, ln, rp)
    for k, tup in _read_extra_kv(target_dir, ("mailcow.conf",)).items():
        env_map[k] = tup

    parsed_compose = []
    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        svcs = parse_compose_services(cf)
        for svc in svcs:
            for k, (v, ln) in svc.env.items():
                env_map[k] = (v, ln, rcf)
        parsed_compose.append((rcf, svcs))

    skip_sogo = env_map.get("SKIP_SOGO", ("n", 0, ""))[0].lower() in ("y", "yes", "true", "1")

    for rcf, svcs in parsed_compose:
        for svc in svcs:
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and ":20000" in port_spec:
                    findings.append(_F("SOGO-PORT-20000-EXPOSED", "CRITICAL", "SOGo port 20000 exposed externally",
                                       f"Service '{svc.name}' exposes SOGo port '{port_spec}' externally", rcf, pln,
                                       "Bind SOGo port 20000 to 127.0.0.1 or internal Docker network."))
            if not svc.image:
                continue
            tag, _digest = parse_image_ref(svc.image)
            low = svc.image.lower()
            if "sogo" in low and not skip_sogo and is_version_below(tag, (5, 12, 15)):
                findings.append(_F("SOGO-CVE-2026-160795", "CRITICAL", "SOGo unauthenticated file read (CVE-2026-160795)",
                                   f"SOGo '{svc.image}' (< 5.12.15) is vulnerable to actively exploited CVE-2026-160795 unauthenticated file read",
                                   rcf, svc.image_line, "Upgrade SOGo to >= 5.12.15 (mailcow >= 2026-12b) or set SKIP_SOGO=y, then rotate passwords.",
                                   cve="CVE-2026-160795"))
            if "mailcow" in low and not skip_sogo and _mailcow_lt_2026_12b(tag):
                findings.append(_F("MAILCOW-CVE-2026-160795", "CRITICAL", "mailcow SOGo stack unauthenticated file read (CVE-2026-160795)",
                                   f"mailcow '{svc.image}' (< 2026-12b) with SOGo enabled is vulnerable to CVE-2026-160795",
                                   rcf, svc.image_line, "Upgrade mailcow to 2026-12b+ and rotate exposed credentials.",
                                   cve="CVE-2026-160795"))

    for key in ("DBPASS", "DBROOT", "API_KEY"):
        if key in env_map:
            v, ln, fp = env_map[key]
            if is_weak_secret(v):
                findings.append(_F("MAILCOW-WEAK-SECRET", "HIGH", "Weak mailcow credential configured",
                                   f"Weak {key} detected in mailcow configuration", fp, ln,
                                   f"Replace {key} with a >= 24-character random secret."))
    return findings
