#!/usr/bin/env python3
"""Apache Airflow airflow.cfg security auditor (V3 hardened)."""
import argparse, json, re, sys
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")
SAFE_AUTH_BACKENDS = {
    "airflow.api.auth.backend.basic_auth",
    "airflow.api.auth.backend.kerberos_auth",
    "airflow.api.auth.backend.session",
    "airflow.providers.fab.auth_manager.api.auth.backend.basic_auth",
    "airflow.providers.fab.auth_manager.api.auth.backend.session",
}

def strip_inline_comment(val: str) -> str:
    in_quote = None
    out = []
    i = 0
    while i < len(val):
        ch = val[i]
        if in_quote:
            out.append(ch)
            if ch == in_quote and (i == 0 or val[i - 1] != "\\"):
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
            elif ch in ("#", ";") and (i == 0 or val[i - 1].isspace()):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).strip()

def unq(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val

def parse_ini(text: str):
    sections = {}
    cur = "default"
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1].strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().lower()
            v = unq(strip_inline_comment(v))
            sections.setdefault(cur, {})[k] = (v, idx)
    return sections

def audit_airflow(text: str):
    cfg = parse_ini(text)
    findings = []
    def add(rule, sev, msg, line=0):
        findings.append({"rule": rule, "severity": sev, "message": msg, "line": line})

    core = cfg.get("core", {})
    web = cfg.get("webserver", {})
    api = cfg.get("api", {})
    db = cfg.get("database", {})

    # AF-SEC-01: Ferney key hardcoded or empty (unless fernet_key_cmd is set)
    fk, fk_ln = core.get("fernet_key", ("", 0))
    fk_cmd, _ = core.get("fernet_key_cmd", ("", 0))
    if not fk_cmd:
        if not fk or (not ENV_REF_RE.match(fk)):
            add("AF-SEC-01", "CRITICAL", "core.fernet_key is missing or hardcoded instead of ${ENV_VAR} or fernet_key_cmd", fk_ln)

    # AF-SEC-02: Webserver secret_key hardcoded or empty
    sk, sk_ln = web.get("secret_key", ("", 0))
    sk_cmd, _ = web.get("secret_key_cmd", ("", 0))
    if not sk_cmd:
        if not sk or (not ENV_REF_RE.match(sk)):
            add("AF-SEC-02", "CRITICAL", "webserver.secret_key is missing or hardcoded instead of ${ENV_VAR} or secret_key_cmd", sk_ln)

    # AF-SEC-03: SQL Alchemy conn hardcoded credentials
    conn, conn_ln = db.get("sql_alchemy_conn", core.get("sql_alchemy_conn", ("", 0)))
    conn_cmd, _ = db.get("sql_alchemy_conn_cmd", core.get("sql_alchemy_conn_cmd", ("", 0)))
    if not conn_cmd and conn and not ENV_REF_RE.match(conn):
        if "://" in conn and "@" in conn:
            add("AF-SEC-03", "HIGH", "sql_alchemy_conn contains inline credentials; use ${ENV_VAR} or sql_alchemy_conn_cmd", conn_ln)

    # AF-AUTH-01: API auth_backends exact membership check
    ab, ab_ln = api.get("auth_backends", ("airflow.api.auth.backend.deny_all", 0))
    backends = [b.strip() for b in ab.split(",") if b.strip()]
    if not backends or any(b == "airflow.api.auth.backend.default" or (b != "airflow.api.auth.backend.deny_all" and b not in SAFE_AUTH_BACKENDS) for b in backends):
        add("AF-AUTH-01", "CRITICAL", f"api.auth_backends uses unapproved or default open backend: {ab}", ab_ln)

    # AF-WEB-01: expose_config enabled
    ec, ec_ln = web.get("expose_config", ("false", 0))
    if ec.lower() in ("true", "1", "yes"):
        add("AF-WEB-01", "HIGH", "webserver.expose_config is enabled (leaks secrets/config in UI)", ec_ln)

    # AF-WEB-02: expose_stacktrace enabled
    es, es_ln = web.get("expose_stacktrace", ("false", 0))
    if es.lower() in ("true", "1", "yes"):
        add("AF-WEB-02", "MEDIUM", "webserver.expose_stacktrace is enabled", es_ln)

    # AF-WEB-03: cookie_secure disabled
    cs, cs_ln = web.get("cookie_secure", ("false", 0))
    if cs.lower() not in ("true", "1", "yes"):
        add("AF-WEB-03", "HIGH", "webserver.cookie_secure is not enabled", cs_ln)

    # AF-CORE-01: load_examples enabled
    le, le_ln = core.get("load_examples", ("true", 0))
    if le.lower() in ("true", "1", "yes"):
        add("AF-CORE-01", "LOW", "core.load_examples is enabled in production", le_ln)

    return findings

def self_test():
    insecure = """
[core]
fernet_key = plain_fernet_secret
load_examples = True
[database]
sql_alchemy_conn = postgresql+psycopg2://airflow:pass123@db:5432/airflow
[webserver]
secret_key = hardcoded_secret
expose_config = True
expose_stacktrace = True
cookie_secure = False
[api]
auth_backends = airflow.api.auth.backend.default
"""
    hardened = """
[core]
fernet_key = ${AIRFLOW_FERNET_KEY}
load_examples = False
[database]
sql_alchemy_conn = ${airflow_db_conn}
[webserver]
secret_key_cmd = /usr/local/bin/get-secret # quoted "#ok"
expose_config = False
expose_stacktrace = False
cookie_secure = True
[api]
auth_backends = airflow.api.auth.backend.basic_auth, airflow.api.auth.backend.session
"""
    bypass = """
[core]
fernet_key = ${AIRFLOW_FERNET_KEY}
load_examples = False
[webserver]
secret_key = ${AIRFLOW_SECRET}
expose_config = False
expose_stacktrace = False
cookie_secure = True
[api]
auth_backends = airflow.api.auth.backend.session_disabled_bypass
"""
    f_in = audit_airflow(insecure)
    f_ok = audit_airflow(hardened)
    f_bp = audit_airflow(bypass)
    assert len(f_in) == 8, f"Expected 8 insecure findings, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0 hardened findings, got {len(f_ok)}: {f_ok}"
    assert any(x["rule"] == "AF-AUTH-01" for x in f_bp), "Bypass backend should trigger AF-AUTH-01"
    print(f"[PASS] Airflow auditor self-test passed (insecure={len(f_in)}, hardened={len(f_ok)}, bypass_caught=True)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        print(json.dumps(audit_airflow(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else:
        ap.print_help()
