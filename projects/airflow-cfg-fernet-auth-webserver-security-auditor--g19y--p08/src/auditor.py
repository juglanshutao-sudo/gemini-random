"""Apache Airflow airflow.cfg Security Auditor (V2 — inline comment stripping, quote/case norm, entropy, cookie_secure)."""
from __future__ import annotations

import argparse
import configparser
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
                "results": [
                    {
                        "ruleId": f["rule_id"],
                        "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                        "message": {"text": f["message"]},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": target_path},
                                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                                }
                            }
                        ],
                    }
                    for f in findings
                ],
            }
        ],
    }


WEAK_KEYS = {"", "temporary_key", "changeme", "default", "secret", "fernet_key_placeholder"}
ENV_PLACEHOLDER_RE = re.compile(r"^\$\{[A-Z][A-Z0-9_]*\}$")


def _clean_val(val: str) -> str:
    return val.strip().strip('"\'').strip()


def _is_truthy(val: str) -> bool:
    return _clean_val(val).lower() in ("true", "1", "yes", "on", "t", "y")


def _low_entropy(s: str) -> bool:
    return len(set(s)) < 6


def audit_airflow_cfg(text: str) -> list[dict]:
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"), strict=False)
    cp.read_string(text)
    sections = {s.lower(): cp[s] for s in cp.sections()}
    findings: list[dict] = []

    core = sections.get("core", {})
    web = sections.get("webserver", {})
    api = sections.get("api", {})
    db = sections.get("database", {})

    fernet = _clean_val(core.get("fernet_key", ""))
    fernet_cmd = _clean_val(core.get("fernet_key_cmd", ""))
    if not fernet_cmd and not ENV_PLACEHOLDER_RE.match(fernet):
        if fernet.lower() in WEAK_KEYS or len(fernet) < 32 or _low_entropy(fernet):
            findings.append({"rule_id": "AIRFLOW-CRYPTO-001", "severity": "CRITICAL", "line": 1,
                              "message": "core.fernet_key is missing, weak, or low-entropy (<32 chars)."})

    secret_key = _clean_val(web.get("secret_key", ""))
    if not ENV_PLACEHOLDER_RE.match(secret_key):
        if secret_key.lower() in WEAK_KEYS or len(secret_key) < 24 or _low_entropy(secret_key):
            findings.append({"rule_id": "AIRFLOW-CRYPTO-002", "severity": "CRITICAL", "line": 1,
                              "message": "webserver.secret_key is missing, weak, or low-entropy."})

    if _is_truthy(web.get("expose_config", "false")):
        findings.append({"rule_id": "AIRFLOW-WEB-001", "severity": "HIGH", "line": 1,
                          "message": "webserver.expose_config is enabled; exposes Airflow configuration via UI/API."})

    if not _is_truthy(web.get("cookie_secure", "true")):
        findings.append({"rule_id": "AIRFLOW-WEB-002", "severity": "HIGH", "line": 1,
                          "message": "webserver.cookie_secure is False; session cookies may leak over HTTP."})

    raw_auth = _clean_val(api.get("auth_backends", ""))
    tokens = [t.strip().lower() for t in raw_auth.split(",") if t.strip()]
    if not tokens or "airflow.api.auth.backend.default" in tokens or "none" in tokens:
        findings.append({"rule_id": "AIRFLOW-API-001", "severity": "CRITICAL", "line": 1,
                          "message": "api.auth_backends uses unauthenticated default/none backend or is unset."})

    if _clean_val(api.get("access_control_allow_origins", "")) == "*":
        findings.append({"rule_id": "AIRFLOW-API-002", "severity": "HIGH", "line": 1,
                          "message": "api.access_control_allow_origins is wildcard '*'."})

    if _is_truthy(core.get("load_examples", "true")):
        findings.append({"rule_id": "AIRFLOW-DAG-001", "severity": "MEDIUM", "line": 1,
                          "message": "core.load_examples is enabled; example DAGs increase attack surface."})

    sql_conn = _clean_val(db.get("sql_alchemy_conn", core.get("sql_alchemy_conn", "")))
    if "://" in sql_conn and "@" in sql_conn and not sql_conn.lower().startswith("sqlite"):
        findings.append({"rule_id": "AIRFLOW-DB-001", "severity": "HIGH", "line": 1,
                          "message": "Plaintext credentials embedded in sql_alchemy_conn."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Apache Airflow airflow.cfg Security Auditor V2")
    ap.add_argument("file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args()
    findings = audit_airflow_cfg(Path(args.file).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("airflow-security-auditor", findings, args.file), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
