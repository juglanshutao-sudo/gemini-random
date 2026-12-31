#!/usr/bin/env python3
"""Discourse app.yml Forum Container Security Auditor (P07)."""
import argparse
import json
import re
from pathlib import Path


def _strip_yaml_scalar(val: str) -> str:
    v = val.strip()
    if v and v[0] in ("'", '"'):
        q = v[0]
        buf = []
        i = 1
        while i < len(v):
            ch = v[i]
            if q == '"' and ch == "\\" and i + 1 < len(v):
                buf.append(v[i + 1])
                i += 2
                continue
            if ch == q:
                break
            buf.append(ch)
            i += 1
        return "".join(buf)
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def parse_app_yml(text: str) -> dict:
    env: dict[str, str] = {}
    templates: list[str] = []
    expose: list[str] = []
    plugins: list[str] = []
    section = ""
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        s = raw.strip()
        if indent == 0 and s.endswith(":"):
            section = s[:-1].strip().lower()
            continue
        if section == "templates" and s.startswith("-"):
            templates.append(_strip_yaml_scalar(s[1:]))
        elif section == "expose" and s.startswith("-"):
            expose.append(_strip_yaml_scalar(s[1:]))
        elif section == "env" and ":" in s:
            k, v = s.split(":", 1)
            env[k.strip()] = _strip_yaml_scalar(v)
        elif "git clone" in s:
            plugins.append(_strip_yaml_scalar(s))
    return {"env": env, "templates": templates, "expose": expose, "plugins": plugins, "raw": text}


def audit_discourse(text: str) -> dict:
    cfg = parse_app_yml(text)
    env = cfg["env"]
    templates = [t.lower() for t in cfg["templates"]]
    findings = []

    def add(rid: str, sev: str, msg: str, fix: str):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # DSC-01: Missing SSL template
    if not any(re.search(r"(?:^|[/.])ssl\.", t) for t in templates):
        add("DSC-01", "HIGH", "No SSL/Let's Encrypt template enabled in app.yml.", "Include templates/web.ssl.template.yml and templates/web.letsencrypt.ssl.template.yml.")

    # DSC-02: Missing rate-limiting template
    if not any("ratelimited" in t for t in templates):
        add("DSC-02", "MEDIUM", "templates/web.ratelimited.template.yml is missing.", "Enable web.ratelimited.template.yml to defend against brute-force and DoS.")

    # DSC-03: SSHD template exposed
    if any("sshd" in t for t in templates):
        add("DSC-03", "HIGH", "sshd.template.yml exposes SSH inside the application container.", "Remove sshd.template.yml and use ./launcher enter on the host.")

    # DSC-04: SMTP STARTTLS disabled
    if env.get("DISCOURSE_SMTP_ENABLE_START_TLS", "true").lower() in ("false", "0", "no"):
        add("DSC-04", "HIGH", "DISCOURSE_SMTP_ENABLE_START_TLS is disabled.", "Set DISCOURSE_SMTP_ENABLE_START_TLS: true.")

    # DSC-05: Weak or placeholder SMTP / DB password
    for k in ("DISCOURSE_SMTP_PASSWORD", "DISCOURSE_DB_PASSWORD", "DISCOURSE_REDIS_PASSWORD"):
        val = env.get(k, "")
        if val and (len(val) < 12 or val.lower() in ("password", "changeme", "secret", "discourse", "your_smtp_password")):
            add("DSC-05", "CRITICAL", f"Weak or placeholder secret in {k}.", f"Rotate {k} to a >=20-char high-entropy password.")

    # DSC-06: Plaintext HTTP plugin git clone URLs
    if any("http://" in p.lower() for p in cfg["plugins"]):
        add("DSC-06", "HIGH", "Plugin installed over plaintext http:// git URL.", "Use https:// pinned to a verified commit SHA or tag.")

    # DSC-07: Forced HTTPS disabled
    if env.get("DISCOURSE_FORCE_HTTPS", "").lower() in ("false", "0", "no"):
        add("DSC-07", "HIGH", "DISCOURSE_FORCE_HTTPS is explicitly disabled.", "Remove override or set DISCOURSE_FORCE_HTTPS: true.")

    # DSC-08: Unbound or localhost hostname
    host = env.get("DISCOURSE_HOSTNAME", "").lower()
    if host in ("", "localhost", "discourse.example.com"):
        add("DSC-08", "MEDIUM", f"DISCOURSE_HOSTNAME is unset or placeholder ({host or 'empty'}).", "Configure your real production FQDN.")

    # DSC-09: Expose 80 without 443
    exp_str = " ".join(cfg["expose"])
    if "80:80" in exp_str and "443:443" not in exp_str:
        add("DSC-09", "MEDIUM", "Port 80 is exposed without port 443 TLS.", "Expose 443:443 and redirect HTTP to HTTPS.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
templates:
  - "templates/postgres.template.yml"
  - "templates/sshd.template.yml"
expose:
  - "80:80"
env:
  DISCOURSE_HOSTNAME: discourse.example.com
  DISCOURSE_SMTP_ENABLE_START_TLS: false
  DISCOURSE_SMTP_PASSWORD: changeme
  DISCOURSE_FORCE_HTTPS: false
hooks:
  after_code:
    - exec:
        cmd:
          - git clone http://github.com/example/plugin.git
"""
    r_bad = audit_discourse(bad)
    assert r_bad["finding_count"] == 9 and r_bad["score"] == 0, f"Expected 9 findings, got {r_bad}"

    good = """
templates:
  - "templates/postgres.template.yml"
  - "templates/web.ssl.template.yml"
  - "templates/web.letsencrypt.ssl.template.yml"
  - "templates/web.ratelimited.template.yml"
expose:
  - "80:80"
  - "443:443"
env:
  DISCOURSE_HOSTNAME: forum.acme-corp.org
  DISCOURSE_SMTP_ENABLE_START_TLS: true
  DISCOURSE_SMTP_PASSWORD: "T8#vK2mP9qR4wZ7nL1xY6bC3"
  DISCOURSE_FORCE_HTTPS: true
hooks:
  after_code:
    - exec:
        cmd:
          - git clone https://github.com/discourse/discourse-solved.git
"""
    r_ok = audit_discourse(good)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, f"Expected clean audit, got {r_ok}"
    print(f"DISCOURSE SELF-TEST PASS: bad_findings={r_bad['finding_count']} (score={r_bad['score']}), ok_findings={r_ok['finding_count']} (score={r_ok['score']})")


def main():
    ap = argparse.ArgumentParser(description="Discourse app.yml security auditor")
    ap.add_argument("path", nargs="?", help="Path to app.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    txt = Path(args.path).read_text(encoding="utf-8") if args.path else ""
    print(json.dumps(audit_discourse(txt), indent=2))


if __name__ == "__main__":
    main()
