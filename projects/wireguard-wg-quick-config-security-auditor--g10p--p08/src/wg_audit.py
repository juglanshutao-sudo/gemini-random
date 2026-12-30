"""Offline WireGuard wg-quick (.conf) security auditor CLI (V2 hardened)."""
from __future__ import annotations
import argparse
import base64
import ipaddress
import json
import pathlib
import re
import sys
from typing import Any, Dict, List


def _is_valid_wg_key(val: str) -> bool:
    try:
        raw = base64.b64decode(val.strip(), validate=True)
        return len(raw) == 32 and raw != (b"\x00" * 32)
    except Exception:
        return False


def _is_egress_killswitch(cmd: str) -> bool:
    low = cmd.lower()
    has_fw = any(fw in low for fw in ("iptables", "ip6tables", "nft"))
    has_egress = ("output" in low) and ("! -o" in low or "oifname !=" in low or "oif !=" in low)
    has_block = bool(re.search(r"\b(reject|drop)\b", low))
    return has_fw and has_egress and has_block


def audit_wireguard_config(raw_conf: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    section = None
    iface: Dict[str, List[str]] = {}
    peers: List[Dict[str, List[str]]] = []

    for line in raw_conf.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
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

    pkeys = iface.get("privatekey", [])
    if not pkeys or not all(_is_valid_wg_key(k) for k in pkeys):
        findings.append({"id": "WG001", "severity": "CRITICAL", "message": "[Interface] missing or invalid/all-zero 32-byte base64 PrivateKey."})

    if any(v.lower() == "true" for v in iface.get("saveconfig", [])):
        findings.append({"id": "WG002", "severity": "LOW", "message": "SaveConfig = true may overwrite manual PostUp/PreDown hardening rules."})

    has_killswitch = any(_is_egress_killswitch(cmd) for cmd in iface.get("postup", []))

    seen_pubkeys = set()
    for idx, peer in enumerate(peers):
        pk_list = peer.get("publickey", [])
        if not pk_list or not all(_is_valid_wg_key(k) for k in pk_list):
            findings.append({"id": "WG003", "severity": "CRITICAL", "message": f"[Peer #{idx+1}] missing or invalid/all-zero 32-byte base64 PublicKey."})
        else:
            pk = pk_list[0]
            if pk in seen_pubkeys:
                findings.append({"id": "WG004", "severity": "HIGH", "message": f"[Peer #{idx+1}] duplicate PublicKey detected."})
            seen_pubkeys.add(pk)

        psk = peer.get("presharedkey", [])
        if not psk:
            findings.append({"id": "WG005", "severity": "MEDIUM", "message": f"[Peer #{idx+1}] missing PresharedKey."})
        elif not all(_is_valid_wg_key(k) for k in psk):
            findings.append({"id": "WG005", "severity": "HIGH", "message": f"[Peer #{idx+1}] invalid/all-zero PresharedKey."})

        # Parse AllowedIPs via ipaddress to handle both 0.0.0.0/0 and ::/0 reliably
        full_tunnel = False
        for raw_aips in peer.get("allowedips", []):
            for tok in raw_aips.split(","):
                tok = tok.strip()
                if not tok:
                    continue
                try:
                    net = ipaddress.ip_network(tok, strict=False)
                    if net.prefixlen == 0:
                        full_tunnel = True
                except ValueError:
                    pass

        if full_tunnel:
            if not has_killswitch:
                findings.append({"id": "WG006", "severity": "HIGH", "message": f"[Peer #{idx+1}] routes full tunnel (0.0.0.0/0 or ::/0) without egress PostUp kill-switch."})
            if not iface.get("dns"):
                findings.append({"id": "WG007", "severity": "MEDIUM", "message": f"[Peer #{idx+1}] routes full tunnel without [Interface] DNS set."})

        if peer.get("endpoint"):
            pka = peer.get("persistentkeepalive", [])
            valid_pka = any(v.isdigit() and int(v) > 0 for v in pka)
            if not valid_pka:
                findings.append({"id": "WG008", "severity": "LOW", "message": f"[Peer #{idx+1}] specifies Endpoint without positive PersistentKeepalive."})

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
