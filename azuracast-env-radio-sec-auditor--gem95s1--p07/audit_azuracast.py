#!/usr/bin/env python3
"""Offline AzuraCast azuracast.env Self-Hosted Radio Security Auditor (V3)."""
import json
import re
import sys


def _strip_inline_comment(val: str) -> str:
    in_quote = None
    for i, ch in enumerate(val):
        if in_quote:
            if ch == in_quote:
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                return val[:i].strip()
    return val.strip()


def parse_env(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        s = re.sub(r'^export\s+', '', s)
        k, v = s.split("=", 1)
        v = _strip_inline_comment(v.strip())
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        out[k.strip()] = v
    return out


def audit_azuracast(env: dict) -> dict:
    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    # AZ-001: Application environment not production
    if env.get("APPLICATION_ENV", "production").lower() != "production":
        add("AZ-001", "HIGH", "Non-Production APPLICATION_ENV",
            f"APPLICATION_ENV={env.get('APPLICATION_ENV')!r} enables verbose Symfony/PHP debug errors.",
            "Set APPLICATION_ENV=production.")
    # AZ-002: Default or weak MariaDB password
    for key in ("MYSQL_ROOT_PASSWORD", "MYSQL_PASSWORD", "MARIADB_ROOT_PASSWORD"):
        val = env.get(key, "")
        if val and (len(val) < 12 or val.lower() in ("azuracast", "azur4c457", "root", "password", "123456")):
            add("AZ-002", "CRITICAL", f"Weak or Default DB Secret ({key})",
                f"{key} uses a default/short credential.",
                "Rotate to a random >=20-char secret and remove default azur4c457 password.")
    # AZ-003: Automatic Let's Encrypt HTTPS disabled without external TLS
    if env.get("LETSENCRYPT_DOMAIN", "") == "" and env.get("AZURACAST_HTTP_PORT", "80") == "80" and env.get("ENABLE_REVERSE_PROXY", "false").lower() != "true":
        add("AZ-003", "MEDIUM", "No Automatic HTTPS / Let's Encrypt Domain Configured",
            "LETSENCRYPT_DOMAIN is blank while serving on port 80 without reverse proxy flag.",
            "Set LETSENCRYPT_DOMAIN and LETSENCRYPT_EMAIL or terminate TLS at an upstream proxy.")
    # AZ-004: SFTP bound to host SSH port 22
    if env.get("AZURACAST_SFTP_PORT", "2022") == "22":
        add("AZ-004", "MEDIUM", "SFTP Bound to Host SSH Port 22",
            "Binding container SFTP to port 22 risks conflict with host SSH and increased brute-force scans.",
            "Use non-default port 2022 for AzuraCast SFTP.")
    # AZ-005: Unauthenticated external Redis (skip if both strong REDIS_PASSWORD and REDIS_TLS=true are configured)
    if env.get("ENABLE_REDIS", "true").lower() == "true" and env.get("REDIS_HOST", "localhost") not in ("localhost", "127.0.0.1", "redis"):
        redis_pw = env.get("REDIS_PASSWORD", "")
        redis_tls = env.get("REDIS_TLS", "false").lower() == "true"
        if not (len(redis_pw) >= 12 and redis_tls):
            add("AZ-005", "HIGH", "External Redis Host Without Verified TLS/Auth",
                f"REDIS_HOST={env.get('REDIS_HOST')!r} points off-host without both REDIS_TLS=true and a strong REDIS_PASSWORD.",
                "Keep Redis on internal Docker network or enforce REDIS_PASSWORD (>=12 chars) + REDIS_TLS=true.")
    # AZ-006: Profiling / Xdebug enabled
    if env.get("ENABLE_PROFILING", "false").lower() == "true" or env.get("PHP_XDEBUG_MODE", "") not in ("", "off"):
        add("AZ-006", "HIGH", "PHP Profiling or Xdebug Enabled",
            "Profiling/Xdebug in production leaks internals and risks remote code execution.",
            "Disable ENABLE_PROFILING and set PHP_XDEBUG_MODE=off.")
    # AZ-007: Unpinned / rolling bleeding-edge tag without release builds
    if env.get("AZURACAST_VERSION", "stable") == "latest" and env.get("PREFER_RELEASE_BUILDS", "true").lower() == "false":
        add("AZ-007", "LOW", "Rolling Unstable Release Channel",
            "PREFER_RELEASE_BUILDS=false tracks rolling builds rather than audited stable releases.",
            "Set PREFER_RELEASE_BUILDS=true for production radio stations.")
    # AZ-008: Overly wide or invalid auto-assigned port range
    if env.get("AUTO_ASSIGN_PORT_MIN") and env.get("AUTO_ASSIGN_PORT_MAX"):
        try:
            lo, hi = int(env["AUTO_ASSIGN_PORT_MIN"]), int(env["AUTO_ASSIGN_PORT_MAX"])
            if lo < 1 or hi > 65535 or lo > hi:
                add("AZ-008", "MEDIUM", "Invalid Auto-Assigned Port Range",
                    f"Port range {lo}-{hi} has invalid or inverted bounds (expected 1 <= min <= max <= 65535).",
                    "Configure valid ascending TCP port bounds within 1024-65535.")
            elif hi - lo > 1000:
                add("AZ-008", "MEDIUM", "Excessively Wide Auto-Assigned Port Range",
                    f"Port range {lo}-{hi} ({hi-lo} ports) enlarges firewall attack surface.",
                    "Restrict AUTO_ASSIGN_PORT_MIN/MAX to only the ports needed by active stations.")
        except ValueError:
            add("AZ-008", "MEDIUM", "Non-Numeric Auto-Assigned Port Range",
                "AUTO_ASSIGN_PORT_MIN/MAX must be valid integer TCP port numbers.",
                "Set integer port bounds for AUTO_ASSIGN_PORT_MIN and AUTO_ASSIGN_PORT_MAX.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
    export APPLICATION_ENV=development # debug mode
    MYSQL_ROOT_PASSWORD=azur4c457
    LETSENCRYPT_DOMAIN=
    AZURACAST_HTTP_PORT=80
    AZURACAST_SFTP_PORT=22
    ENABLE_REDIS=true
    REDIS_HOST=10.0.0.55
    ENABLE_PROFILING=true
    AZURACAST_VERSION=latest
    PREFER_RELEASE_BUILDS=false
    AUTO_ASSIGN_PORT_MIN=8000
    AUTO_ASSIGN_PORT_MAX=9500
    """
    rb = audit_azuracast(parse_env(bad))
    ids = {f["id"] for f in rb["findings"]}
    assert {"AZ-001", "AZ-002", "AZ-003", "AZ-004", "AZ-005", "AZ-006", "AZ-007", "AZ-008"}.issubset(ids), ids

    good = """
    export APPLICATION_ENV=production # prod
    MYSQL_ROOT_PASSWORD="V9#kL2!pQ8@mR4$zT7^wN1"
    LETSENCRYPT_DOMAIN=radio.example.org
    LETSENCRYPT_EMAIL=ops@example.org
    AZURACAST_SFTP_PORT=2022
    ENABLE_REDIS=true
    REDIS_HOST=10.0.0.55
    REDIS_TLS=true
    REDIS_PASSWORD="R8$mK3!pL9@nQ2#vW5"
    ENABLE_PROFILING=false
    PREFER_RELEASE_BUILDS=true
    AUTO_ASSIGN_PORT_MIN=8000
    AUTO_ASSIGN_PORT_MAX=8050
    """
    rg = audit_azuracast(parse_env(good))
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg

    # Verify inverted port range triggers AZ-008
    inv = audit_azuracast(parse_env("AUTO_ASSIGN_PORT_MIN=9000\nAUTO_ASSIGN_PORT_MAX=8000\nLETSENCRYPT_DOMAIN=a.org"))
    assert any(f["id"] == "AZ-008" for f in inv["findings"]), inv
    print(f"AZURACAST AUDITOR SELF-TEST PASS (V3): insecure_findings={rb['finding_count']} (score={rb['score']}), hardened_score={rg['score']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            print(json.dumps(audit_azuracast(parse_env(fh.read())), indent=2))
    else:
        self_test()
