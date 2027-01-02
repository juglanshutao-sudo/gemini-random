#!/usr/bin/env python3
"""Offline Vite vite.config.* dev-server exposure, env leak & bundle security auditor (V2)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def strip_js_comments(text: str) -> str:
    """Strip // and /* */ comments while preserving strings and simple regex literals."""
    out = []
    i, n = 0, len(text)
    in_str = None
    prev_sig = ""
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1]); i += 2; continue
            if ch == in_str:
                in_str = None; prev_sig = "str"
            i += 1
        elif ch in ("'", '"', "`"):
            in_str = ch; out.append(ch); i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif ch == "/" and prev_sig in ("", "=", "(", "[", "{", ",", ":", ";", "!", "?", "&", "|", "\n"):
            # Regex literal
            out.append(ch); i += 1
            in_cc = False
            while i < n and text[i] != "\n":
                c2 = text[i]; out.append(c2)
                if c2 == "\\" and i + 1 < n:
                    out.append(text[i + 1]); i += 2; continue
                if c2 == "[": in_cc = True
                elif c2 == "]": in_cc = False
                elif c2 == "/" and not in_cc:
                    i += 1; break
                i += 1
            prev_sig = "re"
        else:
            out.append(ch)
            if not ch.isspace():
                prev_sig = ch
            i += 1
    return "".join(out)


def audit_vite_config(text: str) -> list[Finding]:
    cleaned = strip_js_comments(text)
    findings: list[Finding] = []
    lines = cleaned.splitlines()
    exposed_host_line = 0
    has_allowed_hosts = bool(re.search(r"\ballowedHosts\s*:", cleaned))

    # Multiline checks on cleaned text
    m_envp = re.search(r"\benvPrefix\s*:\s*(\[[^\]]*\]|['\"`]['\"`])", cleaned, re.DOTALL)
    if m_envp:
        val = m_envp.group(1)
        if re.search(r"''|\"\"|``", val):
            ln = cleaned[:m_envp.start()].count("\n") + 1
            findings.append(Finding("VIT005", "CRITICAL", ln, "Empty string in 'envPrefix' exposes all process environment secrets to client bundle"))

    m_def = re.search(r"['\"]process\.env['\"]\s*:\s*(JSON\.stringify\s*\(\s*(process\.env|env|loadEnv)|\{\s*\.\.\.\s*process\.env|process\.env|env\b|loadEnv\b)", cleaned, re.DOTALL)
    if m_def or re.search(r"loadEnv\s*\([^)]*,\s*(\[\s*['\"`]['\"`]\s*\]|['\"`]['\"`])\s*\)", cleaned, re.DOTALL):
        ln = cleaned[:(m_def.start() if m_def else 0)].count("\n") + 1
        findings.append(Finding("VIT006", "CRITICAL", ln, "Exposing full process.env / loadEnv(..., '') via define leaks server secrets into frontend JS"))

    for idx, line in enumerate(lines, start=1):
        if re.search(r"\bhost\s*:\s*(true|['\"]0\.0\.0\.0['\"]|['\"]::['\"])", line):
            exposed_host_line = idx
            findings.append(Finding("VIT001", "HIGH", idx, "Dev server bound to all interfaces (host: true / 0.0.0.0)"))
        if re.search(r"\ballowedHosts\s*:\s*true\b", line):
            findings.append(Finding("VIT002", "CRITICAL", idx, "'allowedHosts: true' disables DNS-rebinding protection (GHSA-vg6x-rcgg-rjx6)"))
        if re.search(r"\bcors\s*:\s*(true|\{\s*origin\s*:\s*(true|['\"]\*['\"]))", line):
            findings.append(Finding("VIT003", "HIGH", idx, "Permissive 'server.cors' allows any origin to read dev-server modules"))
        if re.search(r"\bstrict\s*:\s*false\b", line) or re.search(r"\ballow\s*:\s*\[[^\]]*['\"](/|\.\.)['\"]", line):
            findings.append(Finding("VIT004", "CRITICAL", idx, "Permissive 'server.fs.strict: false' or broad 'fs.allow' exposes host filesystem"))
        if re.search(r"\bsourcemap\s*:\s*(true|['\"]inline['\"])", line):
            findings.append(Finding("VIT007", "MEDIUM", idx, "'build.sourcemap: true/inline' ships full original source in production bundles"))
        if re.search(r"\bVITE_[A-Z0-9_]*(SECRET|TOKEN|PRIVATE_KEY|PASSWORD|API_KEY|ACCESS_KEY|DATABASE_URL)\b", line):
            findings.append(Finding("VIT008", "HIGH", idx, "Secret-like variable prefixed with VITE_ will be embedded publicly into client bundles"))
        if re.search(r"\bsecure\s*:\s*false\b", line):
            findings.append(Finding("VIT010", "HIGH", idx, "Proxy 'secure: false' disables upstream TLS certificate verification"))

    if exposed_host_line and not has_allowed_hosts:
        findings.append(Finding("VIT009", "MEDIUM", exposed_host_line, "Network-exposed dev server without explicit 'allowedHosts' allowlist"))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Vite config security")
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_vite_config(args.path.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
