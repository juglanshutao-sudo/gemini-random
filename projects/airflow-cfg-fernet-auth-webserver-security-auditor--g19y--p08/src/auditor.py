"""Apache Airflow airflow.cfg Security Auditor (fernet_key, secret_key, expose_config, auth_backends, load_examples)."""
from __future__ import annotations

import argparse
import configparser
import json
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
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


def audit_airflow_cfg(text: str) -> list[dict]:
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text)
    findings: list[dict] = []

    fernet = cp.get("core", "fernet_key", fallback="").strip().strip('"\'')
    if fernet.lower() in WEAK_KEYS or len(fernet) < 32:
        findings.append({"rule_id": "AIRFLOW-CRYPTO-001", "severity": "CRITICAL", "line": 1,
                          "message": "core.fernet_key is missing, placeholder, or too short (<32 chars); DB secrets stored unencrypted."})

    secret_key = cp.get("webserver", "secret_key", fallback="").strip().strip('"\'')
    if secret_key.lower() in WEAK_KEYS or len(secret_key) < 24:
        findings.append({"rule_id": "AIRFLOW-CRYPTO-002", "severity": "CRITICAL", "line": 1,
                          "message": "webserver.secret_key is missing or weak (session forgery risk)."})

    expose = cp.get("webserver", "expose_config", fallback="false").strip().lower()
    if expose in ("true", "1", "yes"):
        findings.append({"rule_id": "AIRFLOW-WEB-001", "severity": "HIGH", "line": 1,
                          "message": "webserver.expose_config is True; exposes sensitive Airflow configuration via UI/API."})

    auth_b = cp.get("api", "auth_backends", fallback="").strip().lower()
    if "default" in auth_b or not auth_b:
        findings.append({"rule_id": "AIRFLOW-API-001", "severity": "CRITICAL", "line": 1,
                          "message": "api.auth_backends allows unauthenticated default backend or is unset."})

    load_ex = cp.get("core", "load_examples", fallback="true").strip().lower()
    if load_ex in ("true", "1", "yes"):
        findings.append({"rule_id": "AIRFLOW-DAG-001", "severity": "MEDIUM", "line": 1,
                          "message": "core.load_examples is True; example DAGs increase attack surface in production."})

    sql_conn = cp.get("database", "sql_alchemy_conn", fallback=cp.get("core", "sql_alchemy_conn", fallback="")).strip()
    if "://" in sql_conn and "@" in sql_conn and not sql_conn.startswith("sqlite"):
        findings.append({"rule_id": "AIRFLOW-DB-001", "severity": "HIGH", "line": 1,
                          "message": "Plaintext credentials embedded in sql_alchemy_conn; prefer sql_alchemy_conn_cmd or secret backend."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Apache Airflow airflow.cfg Security Auditor")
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
