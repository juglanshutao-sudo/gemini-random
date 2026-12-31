#!/usr/bin/env python3
"""
P06: NetBird Self-Hosted Zero-Trust VPN (management.json) Security Auditor
Batch: 20261231-gem-71t5 (gem71t5)
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "netbird", "password", "123456"}


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("management.json root must be a JSON object")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Weak or missing DataStoreEncryptionKey
    dkey = str(cfg.get("DataStoreEncryptionKey", "")).strip()
    if dkey.lower() in WEAK_SECRETS or len(dkey) < 32:
        add("NB-WEAK-STORE-KEY", "CRITICAL", f"DataStoreEncryptionKey is missing, weak, or < 32 chars (len={len(dkey)}).",
            "Generate a 32-byte base64 key via `openssl rand -base64 32`.")

    # 2. Signal / TURN plaintext or weak credentials
    sig = cfg.get("Signal") if isinstance(cfg.get("Signal"), dict) else {}
    raw_proto = sig.get("Protocol", "https")
    sig_proto = raw_proto.strip().lower() if isinstance(raw_proto, str) else ""
    if sig_proto in {"http", "ws"}:
        add("NB-SIGNAL-PLAINTEXT", "HIGH", f"Signal.Protocol is '{sig_proto}' (unencrypted gRPC/control channel).",
            "Set Signal.Protocol to 'https' with valid TLS certificates.")

    turn = cfg.get("TURNConfig") if isinstance(cfg.get("TURNConfig"), dict) else {}
    if turn.get("TimeBasedCredentials") is not True:
        turns_list = turn.get("Turns") if isinstance(turn.get("Turns"), list) else []
        for t in turns_list:
            if isinstance(t, dict):
                pw = str(t.get("Password", "")).strip()
                if pw.lower() in WEAK_SECRETS or len(pw) < 12:
                    add("NB-WEAK-TURN-PASS", "HIGH", "TURN server uses a static weak/short password without TimeBasedCredentials=true.",
                        "Enable TimeBasedCredentials=true or use a >= 20-char random TURN password.")
                    break

    # 3. Relay plaintext scheme & weak/missing secret
    relay = cfg.get("Relay") if isinstance(cfg.get("Relay"), dict) else {}
    r_addrs = relay.get("Addresses") if isinstance(relay.get("Addresses"), list) else []
    if r_addrs:
        if any(isinstance(a, str) and a.strip().lower().startswith("rel://") for a in r_addrs):
            add("NB-RELAY-PLAINTEXT", "HIGH", "Relay.Addresses contains plaintext 'rel://' endpoint instead of TLS 'rels://'.",
                "Use 'rels://' with TLS for all NetBird relay endpoints.")
        rsec = str(relay.get("Secret", "")).strip()
        if rsec.lower() in WEAK_SECRETS or len(rsec) < 24:
            add("NB-WEAK-RELAY-SECRET", "HIGH", "Relay.Secret is missing, weak, or < 24 chars.",
                "Rotate Relay.Secret to a >= 32-char CSPRNG secret.")

    # 4. HttpConfig plaintext AuthIssuer / missing AuthKeysLocation HTTPS
    http_cfg = cfg.get("HttpConfig") if isinstance(cfg.get("HttpConfig"), dict) else {}
    for field in ("AuthIssuer", "AuthKeysLocation"):
        url = str(http_cfg.get(field, "")).strip()
        if url:
            try:
                u = urlparse(url)
                if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                    add(f"NB-HTTP-{field.upper()}", "HIGH", f"HttpConfig.{field} uses plaintext HTTP ('{url}').",
                        f"Use HTTPS for HttpConfig.{field}.")
            except ValueError:
                add(f"NB-INVALID-{field.upper()}", "MEDIUM", f"HttpConfig.{field} is malformed.", "Fix URL format.")

    # 5. IdpManagerConfig weak ClientSecret
    idp = cfg.get("IdpManagerConfig") if isinstance(cfg.get("IdpManagerConfig"), dict) else {}
    if idp.get("ManagerType") and str(idp.get("ManagerType")).lower() != "none":
        cc = idp.get("ClientConfig") if isinstance(idp.get("ClientConfig"), dict) else {}
        csec = str(cc.get("ClientSecret", "")).strip()
        if csec.lower() in WEAK_SECRETS or len(csec) < 16:
            add("NB-WEAK-IDP-SECRET", "CRITICAL", "IdpManagerConfig.ClientConfig.ClientSecret is missing, weak, or < 16 chars.",
                "Use a strong OIDC/IdP client secret (>= 32 chars).")

    return findings


def self_test() -> int:
    insecure = {
        "DataStoreEncryptionKey": "short",
        "Signal": {"Protocol": "http", "URI": "signal.example.com:443"},
        "TURNConfig": {"TimeBasedCredentials": False, "Turns": [{"Proto": "udp", "URI": "turn:t.example.com", "Password": "changeme"}]},
        "Relay": {"Addresses": ["rels://relay.example.com:33080"], "Secret": "weak"},
        "HttpConfig": {"AuthIssuer": "http://idp.example.com/realms/nb", "AuthKeysLocation": "http://idp.example.com/certs"},
        "IdpManagerConfig": {"ManagerType": "keycloak", "ClientConfig": {"ClientSecret": "123456"}},
    }
    hardened = {
        "DataStoreEncryptionKey": "K9xR4mQ7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8==",
        "Signal": {"Protocol": "https", "URI": "signal.example.com:443"},
        "TURNConfig": {"TimeBasedCredentials": True, "Turns": [{"Proto": "udp", "URI": "turn:t.example.com", "Password": "ignored-when-tbc-true"}]},
        "Relay": {"Addresses": ["rels://relay.example.com:33080"], "Secret": "R7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8"},
        "HttpConfig": {"AuthIssuer": "https://idp.example.com/realms/nb", "AuthKeysLocation": "https://idp.example.com/certs"},
        "IdpManagerConfig": {"ManagerType": "keycloak", "ClientConfig": {"ClientSecret": "Z8wN5yB3cD6fG1hJ0kL9mQ4xK8R7vL2p"}},
    }
    f_bad = audit_config(insecure)
    f_good = audit_config(hardened)
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    edge = audit_config({"DataStoreEncryptionKey": "K9xR4mQ7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8==", "Signal": {"Protocol": "ws"}, "TURNConfig": {"TimeBasedCredentials": "false", "Turns": [{"Password": "short"}]}, "Relay": {"Addresses": ["rel://r.example.com:33080"], "Secret": "R7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8"}})
    assert {"NB-SIGNAL-PLAINTEXT", "NB-WEAK-TURN-PASS", "NB-RELAY-PLAINTEXT"}.issubset({x["id"] for x in edge})
    print(f"NETBIRD SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}, edge_checks=PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="NetBird management.json Security Auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide management.json path or --self-test")
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: failed to parse {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
