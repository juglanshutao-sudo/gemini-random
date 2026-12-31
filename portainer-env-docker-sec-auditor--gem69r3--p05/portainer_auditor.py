#!/usr/bin/env python3
"""Portainer .env & docker-compose.yml Security Auditor (P05)."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


def parse_dotenv(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if v and v[0] in ("'", '"'):
            quote = v[0]
            buf = []
            i = 1
            while i < len(v):
                ch = v[i]
                if quote == '"' and ch == "\\" and i + 1 < len(v):
                    buf.append(v[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    break
                buf.append(ch)
                i += 1
            v = "".join(buf)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out[k] = v
    return out


def strip_yaml_comments(text: str) -> str:
    lines = []
    for raw in text.splitlines():
        in_q = None
        out = []
        i = 0
        while i < len(raw):
            ch = raw[i]
            if in_q:
                out.append(ch)
                if in_q == '"' and ch == "\\" and i + 1 < len(raw):
                    out.append(raw[i + 1])
                    i += 2
                    continue
                if ch == in_q:
                    in_q = None
                i += 1
            else:
                if ch in ("'", '"'):
                    in_q = ch
                    out.append(ch)
                    i += 1
                elif ch == "#" and (i == 0 or raw[i - 1].isspace()):
                    break
                else:
                    out.append(ch)
                    i += 1
        lines.append("".join(out))
    return "\n".join(lines)


def safe_urlparse(url: str):
    try:
        return urlparse(url)
    except ValueError:
        return None


def audit_portainer(env_text: str = "", compose_text: str = "") -> dict:
    findings = []
    env = parse_dotenv(env_text)
    comp_clean = strip_yaml_comments(compose_text)
    comp_low = comp_clean.lower()

    def add(rid: str, sev: str, msg: str, fix: str):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # PTN-01: Plaintext HTTP port 9000 exposed on non-loopback interface
    p9000_exposed = False
    for line in comp_clean.splitlines():
        if re.search(r":9000\b", line):
            if not re.search(r"(?:127\.0\.0\.1|::1|localhost):\d+:9000", line, re.I):
                p9000_exposed = True
                break
    if p9000_exposed or env.get("PORTAINER_HTTP_ENABLED", "").lower() in ("1", "true", "yes"):
        add("PTN-01", "HIGH", "Legacy plaintext HTTP port 9000 is exposed.", "Bind only HTTPS port 9443 and disable plaintext HTTP 9000.")

    # PTN-02: Docker socket mounted read-write without :ro
    if "/var/run/docker.sock:/var/run/docker.sock" in comp_clean:
        after = comp_clean.split("/var/run/docker.sock:/var/run/docker.sock", 1)[1].splitlines()[0]
        if not re.match(r"""^:ro(?:\b|$|['"])""", after):
            add("PTN-02", "HIGH", "Host Docker socket mounted directly read-write.", "Route via a restricted docker-socket-proxy or use Portainer Agent over mTLS.")

    # PTN-03: Privileged container mode
    if re.search(r"^\s*privileged\s*:\s*true\b", comp_low, re.M):
        add("PTN-03", "CRITICAL", "Container runs with privileged: true.", "Remove privileged: true and drop unnecessary Linux capabilities.")

    # PTN-04: Weak or default admin password / bcrypt hash missing
    pwd = env.get("PORTAINER_ADMIN_PASSWORD", "")
    if pwd and (len(pwd) < 12 or pwd.lower() in ("admin", "password", "portainer", "12345678", "changeme")):
        add("PTN-04", "CRITICAL", "Weak or default PORTAINER_ADMIN_PASSWORD detected.", "Use a >=16-char random password or pass a bcrypt hash via --admin-password-file.")

    # PTN-05: Unpinned :latest image tag (supports optional registry prefix)
    if re.search(r"""image\s*:\s*['"]?(?:[\w.-]+/)?portainer/portainer-(ce|ee)(?::latest)?['"]?\s*$""", comp_low, re.M):
        add("PTN-05", "MEDIUM", "Portainer image tag is unpinned (:latest or omitted).", "Pin an explicit immutable version tag and digest (e.g. portainer/portainer-ce:2.21.4).")

    # PTN-06: Agent secret missing or weak
    agent_sec = env.get("AGENT_SECRET", "")
    if "AGENT_SECRET" in env and len(agent_sec) < 24:
        add("PTN-06", "HIGH", "AGENT_SECRET is shorter than 24 characters.", "Generate a >=32-byte cryptographically random AGENT_SECRET.")

    # PTN-07: Edge insecure poll enabled
    if env.get("EDGE_INSECURE_POLL", "").lower() in ("1", "true", "yes"):
        add("PTN-07", "HIGH", "EDGE_INSECURE_POLL=1 disables TLS verification for Edge agents.", "Set EDGE_INSECURE_POLL=0 and provision valid TLS certificates.")

    # PTN-08: TLS disabled via --http-enabled or --ssl=false
    if "--http-enabled" in comp_low or "--ssl=false" in comp_low or "--tlsskipverify" in comp_low:
        add("PTN-08", "HIGH", "Insecure TLS/HTTP CLI flag detected in compose command.", "Remove --http-enabled / --tlsskipverify and enforce TLS 1.3.")

    # PTN-09: Public Edge tunnel port 8000 bound to 0.0.0.0 or [::]
    if re.search(r"""['"]?(?:0\.0\.0\.0|\[::\]):8000:8000['"]?""", comp_clean):
        add("PTN-09", "MEDIUM", "Edge tunnel port 8000 is bound to wildcard interface (0.0.0.0 / [::]).", "Restrict port 8000 to private management CIDR or VPN interface.")

    # PTN-10: External OAuth/LDAP URL over plaintext or non-TLS scheme
    for k in ("OAUTH_AUTH_URI", "OAUTH_TOKEN_URI", "LDAP_URL", "PORTAINER_BASE_URL"):
        val = env.get(k, "")
        if val:
            u = safe_urlparse(val)
            if u is None or u.scheme.lower() not in ("https", "ldaps"):
                add("PTN-10", "HIGH", f"{k} uses plaintext or non-TLS URL ({val}).", "Use https:// or ldaps:// for all identity and base URLs.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    insecure_env = """
    export PORTAINER_ADMIN_PASSWORD="admin" # inline comment
    PORTAINER_HTTP_ENABLED=true
    AGENT_SECRET=short123
    EDGE_INSECURE_POLL=1
    OAUTH_AUTH_URI="http://idp.local/auth" # comment
    LDAP_URL=ldap://dir.local:389
    """
    insecure_compose = """
    services:
      portainer:
        image: docker.io/portainer/portainer-ce:latest # unpinned
        privileged: true
        command: --http-enabled --tlsskipverify
        ports:
          - "0.0.0.0:9000:9000"
          - "[::]:8000:8000"
        volumes:
          - /var/run/docker.sock:/var/run/docker.sock
    """
    res_bad = audit_portainer(insecure_env, insecure_compose)
    ids = {f["id"] for f in res_bad["findings"]}
    assert len(ids) == 10 and res_bad["score"] == 0, f"Expected all 10 findings, got {ids}"

    secure_env = """
    AGENT_SECRET="9f8e7d6c5b4a39281716151413121110abcd" # ok
    EDGE_INSECURE_POLL=0
    OAUTH_AUTH_URI="https://idp.example.com/oauth2/authorize" # inline comment
    LDAP_URL="ldaps://dir.example.com:636"
    """
    secure_compose = """
    services:
      portainer:
        image: portainer/portainer-ce:2.21.4
        # privileged: true
        # command: --http-enabled
        ports:
          - "127.0.0.1:9443:9443"
          - "127.0.0.1:9000:9000"
        volumes:
          - portainer_data:/data
    """
    res_ok = audit_portainer(secure_env, secure_compose)
    assert res_ok["finding_count"] == 0 and res_ok["score"] == 100, f"Expected clean audit, got {res_ok}"
    print(f"PORTAINER SELF-TEST PASS: bad_findings={res_bad['finding_count']} (score={res_bad['score']}), ok_findings={res_ok['finding_count']} (score={res_ok['score']})")


def main():
    ap = argparse.ArgumentParser(description="Portainer .env & docker-compose.yml security auditor")
    ap.add_argument("--env", help="Path to .env file")
    ap.add_argument("--compose", help="Path to docker-compose.yml file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    env_t = Path(args.env).read_text(encoding="utf-8") if args.env else ""
    comp_t = Path(args.compose).read_text(encoding="utf-8") if args.compose else ""
    print(json.dumps(audit_portainer(env_t, comp_t), indent=2))


if __name__ == "__main__":
    main()
