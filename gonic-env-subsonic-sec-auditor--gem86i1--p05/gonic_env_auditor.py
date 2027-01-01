#!/usr/bin/env python3
"""Offline Gonic (Subsonic-compatible music server) .env security & deployment auditor."""
import argparse, ipaddress, json, posixpath, re, sys
from pathlib import Path

SENSITIVE_KEYS = {
    "GONIC_PROXY_PREFIX", "GONIC_LISTEN_ADDR", "GONIC_MUSIC_PATH",
    "GONIC_PODCAST_PATH", "GONIC_CACHE_PATH", "GONIC_DB_PATH",
    "GONIC_SCAN_INTERVAL", "GONIC_SCAN_AT_START_ENABLED", "GONIC_JUKEBOX_ENABLED",
    "GONIC_TLS_CERT", "GONIC_TLS_KEY", "GONIC_HTTP_LOG", "GONIC_MULTI_VALUE_GENRE",
}

EPHEMERAL_ROOTS = ("/tmp", "/var/tmp", "/dev/shm")


def _strip_unquoted_comment(val: str) -> str:
    if not val:
        return val
    if val[0] in ("'", '"'):
        q = val[0]
        i = 1
        while i < len(val):
            if val[i] == "\\" and q == '"' and i + 1 < len(val):
                i += 2
                continue
            if val[i] == q:
                return val[1:i]
            i += 1
        return val[1:]
    # Unquoted: strip inline '#' preceded by whitespace or at start
    for idx, ch in enumerate(val):
        if ch == "#" and (idx == 0 or val[idx - 1].isspace()):
            return val[:idx].strip()
    return val.strip()


def parse_env(text: str):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = _strip_unquoted_comment(v.strip())
        env[k] = (v, lineno)
    return env


def _extract_host(addr: str) -> str:
    a = addr.strip()
    if a.startswith("["):
        end = a.find("]")
        return a[1:end] if end != -1 else a
    if a.startswith(":"):
        return ""
    if a.count(":") == 1:
        return a.rsplit(":", 1)[0]
    return a


def _is_loopback_host(host: str) -> bool:
    h = host.strip().lower()
    if not h or h in ("0.0.0.0", "::", "*"):
        return False
    if h == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def _is_ephemeral_path(p: str) -> bool:
    norm = posixpath.normpath(p)
    return any(norm == r or norm.startswith(r + "/") for r in EPHEMERAL_ROOTS)


def audit_env(text: str):
    env = parse_env(text)
    findings = []

    def add(rule_id, sev, key, msg):
        line = env[key][1] if key in env else 0
        findings.append({"rule": rule_id, "severity": sev, "key": key, "line": line, "message": msg})

    # 1. Public/non-loopback bind without TLS
    addr = env.get("GONIC_LISTEN_ADDR", (":4747", 0))[0]
    host = _extract_host(addr)
    has_tls = bool(env.get("GONIC_TLS_CERT", ("", 0))[0] and env.get("GONIC_TLS_KEY", ("", 0))[0])
    if not _is_loopback_host(host) and not has_tls:
        add("GONIC-001", "HIGH", "GONIC_LISTEN_ADDR",
            f"GONIC_LISTEN_ADDR={addr} binds non-loopback interface without GONIC_TLS_CERT/GONIC_TLS_KEY; bind 127.0.0.1:4747 behind reverse proxy or enable TLS.")

    # 2. TLS cert/key partial configuration
    cert = env.get("GONIC_TLS_CERT", ("", 0))[0]
    key = env.get("GONIC_TLS_KEY", ("", 0))[0]
    if bool(cert) ^ bool(key):
        add("GONIC-002", "HIGH", "GONIC_TLS_CERT" if cert else "GONIC_TLS_KEY",
            "Only one of GONIC_TLS_CERT / GONIC_TLS_KEY is set; TLS will fail to initialize.")

    # 3. Jukebox enabled exposes local host audio device
    jb = env.get("GONIC_JUKEBOX_ENABLED", ("false", 0))[0].lower()
    if jb in ("true", "1", "yes"):
        add("GONIC-003", "MEDIUM", "GONIC_JUKEBOX_ENABLED",
            "GONIC_JUKEBOX_ENABLED=true lets authenticated users play audio on server hardware; disable unless physically isolated.")

    # 4. Insecure or missing DB path (ephemeral /tmp, /var/tmp, /dev/shm or relative)
    db = env.get("GONIC_DB_PATH", ("", 0))[0]
    if not db:
        add("GONIC-004", "MEDIUM", "GONIC_DB_PATH",
            "GONIC_DB_PATH not set; explicitly pin SQLite DB to persistent non-world-readable volume (e.g. /data/gonic.db).")
    elif not db.startswith("/") or _is_ephemeral_path(db):
        add("GONIC-005", "HIGH", "GONIC_DB_PATH",
            f"GONIC_DB_PATH={db} uses ephemeral directory or relative path; risk of data loss or symlink attack.")

    # 5. Music path world/root exposure
    mpath = env.get("GONIC_MUSIC_PATH", ("", 0))[0]
    if mpath and posixpath.normpath(mpath) in ("/", "/etc", "/root", "/home"):
        add("GONIC-006", "CRITICAL", "GONIC_MUSIC_PATH",
            f"GONIC_MUSIC_PATH={mpath} exposes sensitive host directory to scanner.")

    # 6. Proxy prefix validation
    pp = env.get("GONIC_PROXY_PREFIX", ("", 0))[0]
    if pp and (not pp.startswith("/") or pp.endswith("/")):
        add("GONIC-007", "LOW", "GONIC_PROXY_PREFIX",
            f"GONIC_PROXY_PREFIX={pp} should start with '/' and have no trailing slash (e.g. /music).")

    # 7. Aggressive or negative scan interval
    si = env.get("GONIC_SCAN_INTERVAL", ("", 0))[0]
    if si:
        try:
            mins = int(si)
            if mins < 0:
                add("GONIC-009", "MEDIUM", "GONIC_SCAN_INTERVAL",
                    f"GONIC_SCAN_INTERVAL={mins} is negative; specify 0 (disabled) or >=5 minutes.")
            elif 0 < mins < 5:
                add("GONIC-008", "LOW", "GONIC_SCAN_INTERVAL",
                    f"GONIC_SCAN_INTERVAL={mins}m is very aggressive (<5m) and may cause I/O thrashing.")
        except ValueError:
            add("GONIC-009", "MEDIUM", "GONIC_SCAN_INTERVAL",
                f"GONIC_SCAN_INTERVAL={si} is not a valid integer (minutes).")

    # 8. Weak default Last.fm / ListenBrainz API secrets or placeholders
    for k, (v, _) in env.items():
        if any(tok in k for tok in ("SECRET", "TOKEN", "PASS", "KEY")) and v.lower() in ("changeme", "secret", "password", "admin", "123456", "test"):
            add("GONIC-010", "CRITICAL", k, f"{k} uses a weak placeholder value.")

    score = max(0, 100 - sum({"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    bad = """
export  GONIC_LISTEN_ADDR=0.0.0.0:4747 # public bind
GONIC_TLS_CERT=/etc/certs/fullchain.pem
GONIC_JUKEBOX_ENABLED=true # inline comment
GONIC_DB_PATH=/tmp/gonic.db
GONIC_MUSIC_PATH=/
GONIC_PROXY_PREFIX=music/
GONIC_SCAN_INTERVAL=2
GONIC_LASTFM_SECRET=changeme
"""
    r_bad = audit_env(bad)
    rules = {f["rule"] for f in r_bad["findings"]}
    expected = {"GONIC-001", "GONIC-002", "GONIC-003", "GONIC-005", "GONIC-006", "GONIC-007", "GONIC-008", "GONIC-010"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"

    # Verify negative interval and LAN IP without TLS
    edge = "GONIC_LISTEN_ADDR=192.168.1.20:4747\nGONIC_DB_PATH=/tmpsafe/gonic.db\nGONIC_SCAN_INTERVAL=-5\n"
    r_edge = audit_env(edge)
    edge_rules = {f["rule"] for f in r_edge["findings"]}
    assert "GONIC-001" in edge_rules and "GONIC-009" in edge_rules and "GONIC-005" not in edge_rules, f"Edge fail: {r_edge}"

    good = """
GONIC_LISTEN_ADDR=[::1]:4747 # IPv6 loopback
GONIC_DB_PATH=/data/gonic.db
GONIC_MUSIC_PATH=/music
GONIC_CACHE_PATH=/cache
GONIC_JUKEBOX_ENABLED=false
GONIC_PROXY_PREFIX=/music
GONIC_SCAN_INTERVAL=60
"""
    r_good = audit_env(good)
    assert r_good["total_findings"] == 0 and r_good["score"] == 100, f"Unexpected findings: {r_good}"
    print(f"GONIC_AUDIT_SELFTEST_PASS bad_findings={r_bad['total_findings']} bad_score={r_bad['score']} good_score={r_good['score']}")


def main():
    ap = argparse.ArgumentParser(description="Gonic .env security auditor")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Specify an .env file or --self-test")
    res = audit_env(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule']} (line {f['line']}) {f['key']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
