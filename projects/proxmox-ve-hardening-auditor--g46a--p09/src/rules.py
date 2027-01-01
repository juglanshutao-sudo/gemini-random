"""Proxmox VE offline security hardening rules (CVE-2026-157312, CVE-2026-137688, CVE-2026-158251)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.engine import (
    Finding,
    collect_config_files,
    is_public_bind,
    parse_compose_services,
    parse_port_target,
    rel_path,
)

def _F(rid: str, sev: str, fp: str, ln: int, msg: str, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _parse_deb_version(ver: str) -> Optional[Tuple[int, int, int, int, int, int]]:
    """Parse Debian version [epoch:]maj.min[.pat][-rev][~tilde] -> (epoch, maj, min, pat, rev, tilde_rank)."""
    m = re.match(r"^(?:(\d+):)?(\d+)\.(\d+)(?:\.(\d+))?(?:-(\d+))?(~)?", ver.strip())
    if not m:
        return None
    epoch = int(m.group(1) or 0)
    maj = int(m.group(2))
    minor = int(m.group(3))
    pat = int(m.group(4) or 0)
    rev = int(m.group(5) or 0)
    tilde_rank = 0 if m.group(6) else 1  # ~ sorts strictly before non-tilde
    return (epoch, maj, minor, pat, rev, tilde_rank)


def _deb_below(ver: str, min_tuple: Tuple[int, int, int, int, int, int]) -> bool:
    parsed = _parse_deb_version(ver)
    if not parsed:
        return False
    return parsed < min_tuple


def _parse_pveversion(path: Path) -> Dict[str, Tuple[str, int]]:
    pkgs: Dict[str, Tuple[str, int]] = {}
    for ln, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        pkg, ver = line.split(":", 1)
        pkgs[pkg.strip().lower()] = (ver.strip(), ln)
    return pkgs


def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(root)

    pve_files: List[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        low = p.name.lower()
        if "pveversion" in low or low in ("pve-versions.txt", "packages.conf"):
            pve_files.append(p)

    for pf in pve_files:
        rf = rel_path(pf, root)
        pkgs = _parse_pveversion(pf)
        if "spiceterm" in pkgs:
            ver, ln = pkgs["spiceterm"]
            if _deb_below(ver, (0, 3, 4, 3, 0, 1)):
                findings.append(_F(
                    "PVE-CVE-2026-157312-SPICETERM", "CRITICAL", rf, ln,
                    f"spiceterm {ver} is below 3.4.3 (CVSS 9.9 CVE-2026-157312 host root RCE).",
                    "Upgrade spiceterm to >= 3.4.3 immediately.",
                    cve="CVE-2026-157312",
                ))
        if "vncterm" in pkgs:
            ver, ln = pkgs["vncterm"]
            if _deb_below(ver, (0, 1, 9, 3, 0, 1)):
                findings.append(_F(
                    "PVE-CVE-2026-157312-VNCTERM", "CRITICAL", rf, ln,
                    f"vncterm {ver} is below 1.9.3 (CVSS 9.9 CVE-2026-157312 host root RCE).",
                    "Upgrade vncterm to >= 1.9.3 immediately.",
                    cve="CVE-2026-157312",
                ))
        if "pve-qemu-kvm" in pkgs:
            ver, ln = pkgs["pve-qemu-kvm"]
            if _deb_below(ver, (0, 11, 1, 3, 5, 1)):
                findings.append(_F(
                    "PVE-CVE-2026-137688-QEMU", "CRITICAL", rf, ln,
                    f"pve-qemu-kvm {ver} is below 11.1.3-5 (CVE-2026-137688 VM escape / host RCE).",
                    "Upgrade pve-qemu-kvm to >= 11.1.3-5.",
                    cve="CVE-2026-137688",
                ))
        if "libpve-network-perl" in pkgs:
            ver, ln = pkgs["libpve-network-perl"]
            if _deb_below(ver, (0, 1, 1, 2, 0, 1)):
                findings.append(_F(
                    "PVE-CVE-2026-158251-SDN", "CRITICAL", rf, ln,
                    f"libpve-network-perl {ver} is below 1.1.2 (CVSS 9.1 CVE-2026-158251 SDN command injection).",
                    "Upgrade libpve-network-perl to >= 1.1.2.",
                    cve="CVE-2026-158251",
                ))
        if "pve-manager" in pkgs:
            ver, ln = pkgs["pve-manager"]
            if _deb_below(ver, (0, 9, 0, 0, 0, 1)):
                findings.append(_F(
                    "PVE-EOL-VE8", "HIGH", rf, ln,
                    f"pve-manager {ver} is on Proxmox VE 8.x (approaching/past EOL; upgrade to VE 9.x).",
                    "Plan upgrade to Proxmox VE 9.x for ongoing security updates.",
                ))

    for cf in compose_files:
        rf = rel_path(cf, root)
        for svc in parse_compose_services(cf):
            for port_spec, ln in svc.ports:
                if parse_port_target(port_spec) in (8006, 3128) and is_public_bind(port_spec):
                    findings.append(_F(
                        "PVE-CONSOLE-API-PUBLIC", "HIGH", rf, ln,
                        f"Proxmox VE management/SPICE port is exposed on a public interface ({port_spec}).",
                        "Restrict ports 8006 and 3128 to a dedicated management VLAN or VPN.",
                    ))
    return findings
