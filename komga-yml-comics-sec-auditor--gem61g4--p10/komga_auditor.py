#!/usr/bin/env python3
"""Komga (application.yml / .env) Self-Hosted Comics Server Security Auditor (offline)."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

WEAK_SECRETS = {"change-me", "changeme", "secret", "password", "komga", "remember-me", "default"}


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_dotenv(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] in ('"', "'"):
            q = v[0]
            out, i, esc = [], 1, False
            while i < len(v):
                c = v[i]
                if esc:
                    out.append(c)
                    esc = False
                elif c == "\\" and q == '"':
                    esc = True
                elif c == q:
                    break
                else:
                    out.append(c)
                i += 1
            env[k] = "".join(out)
        else:
            env[k] = re.split(r"\s+#", v, maxsplit=1)[0].strip()
    return env


def parse_yaml_flat(text: str) -> dict[str, object]:
    """Flatten Spring Boot application.yml hierarchy to dot-separated keys."""
    flat: dict[str, object] = {}
    stack: list[tuple[int, str]] = []
    current_list_path: tuple[str, int] | None = None

    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if stripped.startswith("- "):
            val = stripped[2:].strip().strip('"').strip("'")
            if current_list_path and indent >= current_list_path[1]:
                flat.setdefault(current_list_path[0], [])
                if isinstance(flat[current_list_path[0]], list):
                    flat[current_list_path[0]].append(val)
            continue
        current_list_path = None
        if ":" not in stripped:
            continue
        k, v = stripped.split(":", 1)
        k = k.strip().strip('"').strip("'")
        v = v.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        path = ".".join([s[1] for s in stack] + [k])
        if not v or v.startswith("#"):
            stack.append((indent, k))
            current_list_path = (path, indent)
        else:
            if not (len(v) >= 2 and v[0] in ('"', "'")):
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
            if v.startswith("[") and v.endswith("]"):
                items = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
                flat[path] = items
            else:
                flat[path] = v.strip('"').strip("'")
    return flat


def _looks_like_dotenv(text: str) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=", line):
            return True
        if ":" in line:
            return False
    return False


def _parse_duration_days(val: str) -> float | None:
    s = val.strip().upper()
    if not s:
        return None
    m = re.match(r"^(\d+(?:\.\d+)?)([DHW])$", s)
    if m:
        num, unit = float(m.group(1)), m.group(2)
        return num if unit == "D" else (num / 24.0 if unit == "H" else num * 7.0)
    m_iso = re.match(r"^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?)?$", s)
    if m_iso and any(m_iso.groups()):
        w = int(m_iso.group(1) or 0)
        d = int(m_iso.group(2) or 0)
        h = int(m_iso.group(3) or 0)
        return w * 7.0 + d + h / 24.0
    return None


def load_komga_config(text: str, is_env: bool = False) -> dict[str, object]:
    if is_env or _looks_like_dotenv(text):
        env = parse_dotenv(text)
        flat: dict[str, object] = {}
        mapping = {
            "SERVER_ADDRESS": "server.address",
            "KOMGA_REMEMBER_ME_KEY": "komga.remember-me.key",
            "KOMGA_CORS_ALLOWED_ORIGINS": "komga.cors.allowed-origins",
            "KOMGA_OAUTH2_ACCOUNT_CREATION": "komga.oauth2-account-creation",
            "MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE": "management.endpoints.web.exposure.include",
            "SERVER_ERROR_INCLUDE_STACKTRACE": "server.error.include-stacktrace",
            "SERVER_ERROR_INCLUDE_MESSAGE": "server.error.include-message",
            "KOMGA_SESSION_TIMEOUT": "komga.session-timeout",
            "SPRING_DATASOURCE_PASSWORD": "spring.datasource.password",
            "KOMGA_KOBO_SYNC_ENABLED": "komga.kobo.sync-enabled",
        }
        for ek, dk in mapping.items():
            if ek in env:
                flat[dk] = env[ek]
        return flat
    return parse_yaml_flat(text)


def audit_komga(flat: dict[str, object]) -> list[dict]:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, msg: str, fix: str):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": msg, "remediation": fix})

    # 1. Spring Boot Actuator exposure
    act = flat.get("management.endpoints.web.exposure.include", "")
    act_items = [x.strip().lower() for x in (act if isinstance(act, list) else str(act).split(",")) if x.strip()]
    dangerous_act = {"*", "env", "heapdump", "beans", "configprops", "mappings", "shutdown"}
    exposed = sorted(set(act_items) & dangerous_act)
    if exposed:
        add("KOMGA-001", "CRITICAL", "management.endpoints.web.exposure.include",
            f"Sensitive Spring Boot Actuator endpoints exposed: {', '.join(exposed)}.",
            "Restrict exposure to 'health' only or bind management port to 127.0.0.1.")

    # 2. Remember-me key strength
    rm_key = str(flat.get("komga.remember-me.key", "")).strip()
    if rm_key and (rm_key.lower() in WEAK_SECRETS or len(rm_key) < 32 or shannon_entropy(rm_key) < 3.0):
        add("KOMGA-002", "HIGH", "komga.remember-me.key",
            "komga.remember-me.key is weak, default, or shorter than 32 characters (persistent cookie forgery risk).",
            "Generate a random >=32-char secret for komga.remember-me.key.")

    # 3. CORS wildcard
    cors = flat.get("komga.cors.allowed-origins", "")
    cors_items = [x.strip() for x in (cors if isinstance(cors, list) else str(cors).split(",")) if x.strip()]
    if "*" in cors_items:
        add("KOMGA-003", "HIGH", "komga.cors.allowed-origins",
            "CORS allowed-origins includes '*', allowing arbitrary web origins to query Komga APIs.",
            "Specify exact trusted origin URLs instead of '*'.")

    # 4. OAuth2 open account creation
    if str(flat.get("komga.oauth2-account-creation", "false")).strip().lower() in {"true", "1", "yes"}:
        add("KOMGA-004", "MEDIUM", "komga.oauth2-account-creation",
            "komga.oauth2-account-creation=true allows any authenticated OAuth2 user to auto-provision an account.",
            "Set komga.oauth2-account-creation=false unless your IdP strictly restricts group access.")

    # 5. Server bind address 0.0.0.0
    addr = str(flat.get("server.address", "")).strip()
    if addr in {"0.0.0.0", "::"}:
        add("KOMGA-005", "MEDIUM", "server.address",
            f"server.address is bound to '{addr}' (all interfaces).",
            "Bind to 127.0.0.1 when running behind a TLS reverse proxy.")

    # 6. Error stacktrace/message disclosure
    st = str(flat.get("server.error.include-stacktrace", "never")).strip().lower()
    em = str(flat.get("server.error.include-message", "never")).strip().lower()
    if st in {"always", "on_param"} or em in {"always", "on_param"}:
        add("KOMGA-006", "MEDIUM", "server.error.include-stacktrace",
            "Verbose server error messages or stacktraces are enabled in HTTP responses.",
            "Set server.error.include-stacktrace=never and include-message=never.")

    # 7. Weak datasource password
    dsp = str(flat.get("spring.datasource.password", "")).strip()
    if dsp and (dsp.lower() in WEAK_SECRETS or len(dsp) < 12):
        add("KOMGA-007", "HIGH", "spring.datasource.password",
            "spring.datasource.password is weak or default (<12 chars).",
            "Use a strong unique >=16-char password.")

    # 8. Excessively long session timeout (>30d, supports d/h/w and ISO-8601 durations)
    st_out = str(flat.get("komga.session-timeout", "")).strip()
    days = _parse_duration_days(st_out)
    if days is not None and days > 30.0:
        add("KOMGA-008", "LOW", "komga.session-timeout",
            f"komga.session-timeout={st_out} ({days:.1f}d) exceeds 30 days, extending stolen-session window.",
            "Limit komga.session-timeout to <=30d.")

    return findings


def summarize(findings: list[dict]) -> dict:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] += 1
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {"score": score, "counts": counts, "total_findings": len(findings), "findings": findings}


def run_self_test() -> None:
    bad_yml = """
server:
  address: 0.0.0.0
  error:
    include-stacktrace: always
    include-message: always
management:
  endpoints:
    web:
      exposure:
        include:
          - health
          - env
          - heapdump
komga:
  remember-me:
    key: change-me
  cors:
    allowed-origins: ["*"]
  oauth2-account-creation: true
  session-timeout: 90d
spring:
  datasource:
    password: komga
"""
    r_bad = summarize(audit_komga(load_komga_config(bad_yml)))
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"KOMGA-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Expected {expected}, got {ids}"

    good_yml = """
server:
  address: 127.0.0.1
  error:
    include-stacktrace: never
    include-message: never
management:
  endpoints:
    web:
      exposure:
        include: health
komga:
  remember-me:
    key: "a9X!kP2mQ7#vL4nR8zT1wB6yC3dF5gH0"
  cors:
    allowed-origins: ["https://comics.internal.example"]
  oauth2-account-creation: false
  session-timeout: 14d
"""
    r_good = summarize(audit_komga(load_komga_config(good_yml)))
    assert r_good["total_findings"] == 0 and r_good["score"] == 100
    print(f"KOMGA SELF-TEST PASS: bad_findings={r_bad['total_findings']} (score={r_bad['score']}), good_findings={r_good['total_findings']} (score={r_good['score']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Komga YAML/.env Security Auditor")
    parser.add_argument("config_file", nargs="?", help="Path to application.yml or .env")
    parser.add_argument("--env", action="store_true", help="Force .env parsing mode")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        parser.error("Provide a config file path or --self-test")

    p = Path(args.config_file)
    is_env = args.env or p.name.endswith(".env") or p.name == ".env"
    try:
        raw = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.config_file}: {exc}", file=sys.stderr)
        return 1
    report = summarize(audit_komga(load_komga_config(raw, is_env=is_env)))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Komga Security Score: {report['score']}/100 ({report['total_findings']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 2 if report["counts"]["CRITICAL"] or report["counts"]["HIGH"] else 0


if __name__ == "__main__":
    sys.exit(main())
