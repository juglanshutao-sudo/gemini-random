"""Offline WireGuard wg-quick (.conf) security auditor CLI."""
from __future__ import annotations
import argparse
import base64
import json
import pathlib
import re
import sys
from typing import Any, Dict, List


def _is_valid_wg_key(val: str) -> bool:
    try:
        raw = base64.b64decode(val.strip(), validate=True)
        return len(raw) == 32
    except Exception:
        return False


def audit_wireguard_config(raw_conf: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    section = None
    iface: Dict[str, List[str]] = {}
    peers: List[Dict[str, List[str]]] = []

    for line in raw_conf.splitlines():
        s = line.split("#", 1)[0].strip()
        if not s:
            continue
        if s.startswith("[") and s.endswith("]"):
            sec = s[1:-1].strip().lower()
            section = sec
            if sec == "peer":
                peers.append({})
            continue
        if "=" in s and section:
            k, v = [p.strip() for p in s.split("=", 1)]
            kl = k.lower()
            if section == "interface":
                iface.setdefault(kl, []).append(v)
            elif section == "peer" and peers:
                peers[-1].setdefault(kl, []).append(v)

    # WG001: PrivateKey validation
    pkeys = iface.get("privatekey", [])
    if not pkeys:
        findings.append({"id": "WG001", "severity": "CRITICAL", "message": "[Interface] missing PrivateKey."})
    elif not _is_valid_wg_key(pkeys[0]):
        findings.append({"id": "WG001", "severity": "CRITICAL", "message": "[Interface] PrivateKey is not a valid 32-byte base64 WireGuard key."})

    # WG002: SaveConfig = true risk (overwrites manual hardening)
    if any(v.lower() == "true" for v in iface.get("saveconfig", [])):
        findings.append({"id": "WG002", "severity": "LOW", "message": "SaveConfig = true may overwrite manual PostUp/PreDown hardening rules on shutdown."})

    has_killswitch = any(
        ("iptables" in cmd or "nft" in cmd) and ("REJECT" in cmd or "DROP" in cmd)
        for cmd in iface.get("postup", [])
    )

    seen_pubkeys = set()
    for idx, peer in enumerate(peers):
        pk_list = peer.get("publickey", [])
        if not pk_list or not _is_valid_wg_key(pk_list[0]):
            findings.append({"id": "WG003", "severity": "CRITICAL", "message": f"[Peer #{idx+1}] missing or invalid 32-byte base64 PublicKey."})
        else:
            pk = pk_list[0]
            if pk in seen_pubkeys:
                findings.append({"id": "WG004", "severity": "HIGH", "message": f"[Peer #{idx+1}] duplicate PublicKey detected."})
            seen_pubkeys.add(pk)

        # WG005: Missing PresharedKey (post-quantum defense-in-depth)
        psk = peer.get("presharedkey", [])
        if not psk:
            findings.append({"id": "WG005", "severity": "MEDIUM", "message": f"[Peer #{idx+1}] missing PresharedKey (recommended for post-quantum defense-in-depth)."})
        elif not _is_valid_wg_key(psk[0]):
            findings.append({"id": "WG005", "severity": "HIGH", "message": f"[Peer #{idx+1}] PresharedKey is not a valid 32-byte base64 key."})

        # WG006: Full-tunnel AllowedIPs = 0.0.0.0/0 or ::/0 without kill-switch
        aips = ",".join(peer.get("allowedips", []))
        if re.search(r"\b(0\.0\.0\.0/0|::/0)\b", aips):
            if not has_killswitch:
                findings.append({"id": "WG006", "severity": "HIGH", "message": f"[Peer #{idx+1}] routes full tunnel (0.0.0.0/0 or ::/0) without PostUp firewall kill-switch."})
            if not iface.get("dns"):
                findings.append({"id": "WG007", "severity": "MEDIUM", "message": f"[Peer #{idx+1}] routes full tunnel without [Interface] DNS set (DNS leak risk)."})

        # WG008: Endpoint without PersistentKeepalive
        if peer.get("endpoint") and not peer.get("persistentkeepalive"):
            findings.append({"id": "WG008", "severity": "LOW", "message": f"[Peer #{idx+1}] specifies Endpoint without PersistentKeepalive (NAT traversal drops)."})

    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline WireGuard wg-quick config security auditor")
    ap.add_argument("config", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_wireguard_config(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": str(args.config), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
