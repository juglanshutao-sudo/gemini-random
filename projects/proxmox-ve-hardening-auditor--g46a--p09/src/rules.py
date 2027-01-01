"""Proxmox VE offline hardening rules (CVE-2026-157312, CVE-2026-137688, CVE-2026-158251)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        is_version_below, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        is_version_below, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _parse_pve_versions(path: Path) -> Dict[str, Tuple[str, int]]:
    """Parse `pveversion -v` output (`pkg: version`) or key=value inventory files."""
    out: Dict[str, Tuple[str, int]] = {}
    for ln, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line and "=" not in line:
            k, v = line.split(":", 1)
            out[k.strip().lower()] = (v.strip(), ln)
        elif "=" in line:
            k, v = line.split("=", 1)
            out[k.strip().lower()] = (v.strip(), ln)
    return out


def _qemu_below_11_1_3_5(ver: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:-(\d+))?", ver)
    if not m:
        return False
    tup = (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0))
    return tup < (11, 1, 3, 5)


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)

    for p in sorted(target_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.name.lower() in ("pveversion.txt", "pve-versions.txt", "packages.conf"):
            rp = rel_path(p, target_dir)
            pkgs = _parse_pve_versions(p)
            if "spiceterm" in pkgs and is_version_below(pkgs["spiceterm"][0], (3, 4, 3)):
                v, ln = pkgs["spiceterm"]
                findings.append(_F("PVE-CVE-2026-157312-SPICETERM", "CRITICAL", "Proxmox VE spiceterm host root code execution (CVE-2026-157312)",
                                   f"spiceterm {v} (< 3.4.3) is vulnerable to CVSS 9.9 CVE-2026-157312",
                                   rp, ln, "Upgrade spiceterm to >= 3.4.3 and restart active SPICE consoles.", cve="CVE-2026-157312"))
            if "vncterm" in pkgs and is_version_below(pkgs["vncterm"][0], (1, 9, 3)):
                v, ln = pkgs["vncterm"]
                findings.append(_F("PVE-CVE-2026-157312-VNCTERM", "CRITICAL", "Proxmox VE vncterm console vulnerability (CVE-2026-157312)",
                                   f"vncterm {v} (< 1.9.3) is vulnerable to Proxmox console advisory PSA-2026-00144-1",
                                   rp, ln, "Upgrade vncterm to >= 1.9.3 and close/reopen VNC sessions.", cve="CVE-2026-157312"))
            if "pve-qemu-kvm" in pkgs and _qemu_below_11_1_3_5(pkgs["pve-qemu-kvm"][0]):
                v, ln = pkgs["pve-qemu-kvm"]
                findings.append(_F("PVE-CVE-2026-137688-QEMU", "CRITICAL", "Proxmox VE QEMU vhost-net host code execution (CVE-2026-137688)",
                                   f"pve-qemu-kvm {v} (< 11.1.3-5) is vulnerable to CVE-2026-137688 guest-to-host escape",
                                   rp, ln, "Upgrade pve-qemu-kvm to >= 11.1.3-5 and stop/start or live-migrate running VMs.", cve="CVE-2026-137688"))
            if "pve-manager" in pkgs and is_version_below(pkgs["pve-manager"][0], (9, 0, 0)):
                v, ln = pkgs["pve-manager"]
                findings.append(_F("PVE-EOL-VE8", "HIGH", "End-of-Life Proxmox VE 8 detected",
                                   f"pve-manager {v} is on EOL Proxmox VE 8 (unsupported since Aug 2026)",
                                   rp, ln, "Upgrade cluster nodes to supported Proxmox VE 9.x."))
            if "libpve-network-perl" in pkgs and is_version_below(pkgs["libpve-network-perl"][0], (1, 1, 2)):
                v, ln = pkgs["libpve-network-perl"]
                findings.append(_F("PVE-CVE-2026-158251-SDN", "CRITICAL", "Proxmox VE SDN subnet OS command injection (CVE-2026-158251)",
                                   f"libpve-network-perl {v} (< 1.1.2) is affected by CVSS 9.1 CVE-2026-158251",
                                   rp, ln, "Upgrade libpve-network-perl to >= 1.1.2 and restrict SDN.Allocate privileges.", cve="CVE-2026-158251"))

    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        for svc in parse_compose_services(cf):
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":8006", ":3128")):
                    findings.append(_F("PVE-CONSOLE-API-PUBLIC", "HIGH", "Proxmox API (8006) or SPICE proxy (3128) exposed publicly",
                                       f"Service '{svc.name}' exposes Proxmox management/SPICE port '{port_spec}' publicly", rcf, pln,
                                       "Restrict ports 8006 and 3128 to an administrative VPN or management VLAN."))
    return findings
