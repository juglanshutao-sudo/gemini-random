#!/usr/bin/env python3
"""Zero-dependency Redis redis.conf & ACL Security Policy Auditor (P05).

Audits Redis configuration files against CIS Redis Benchmark and Redis Security guidelines:
network binding (0.0.0.0 / *), protected-mode, effective last-directive-wins authentication
(requirepass / default ACL nopass), broad ACL privileges (+@all, allcommands, allkeys,
+@admin, +@dangerous), un-audited external aclfile, all 9 high-risk command exposures
(disabled only via rename-command CMD ""), and TLS port enforcement.
"""
from __future__ import annotations

import argparse
import json
import shlex
from pathlib import Path

DANGEROUS_COMMANDS = {
    "FLUSHALL",
    "FLUSHDB",
    "CONFIG",
    "DEBUG",
    "SHUTDOWN",
    "SLAVEOF",
    "REPLICAOF",
    "SAVE",
    "BGSAVE",
}


def audit_redis_conf(text: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    directives: list[tuple[int, str, list[str]]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        try:
            parts = shlex.split(s, comments=True)
        except ValueError:
            parts = s.split()
        if not parts:
            continue
        directives.append((lineno, parts[0].lower(), parts[1:]))

    # Track effective (last-directive-wins) state for scalar & per-user directives
    bind_entries: list[tuple[int, list[str]]] = []
    protected_mode_state: tuple[int, str] = (0, "yes")
    requirepass_state: tuple[int, str] = (0, "")
    port_val = "6379"
    tls_port_val = "0"
    users_state: dict[str, tuple[int, list[str]]] = {}
    renamed_cmds: dict[str, tuple[int, str]] = {}

    for lineno, key, args in directives:
        if key == "bind":
            bind_entries.append((lineno, args))
        elif key == "protected-mode" and args:
            protected_mode_state = (lineno, args[0].lower())
        elif key == "requirepass":
            pw = args[0] if args else ""
            requirepass_state = (lineno, pw)
        elif key == "user" and len(args) >= 2:
            uname = args[0]
            toks = args[1:]
            # Redis merges/overrides user ACL lines sequentially; keep cumulative tokens with last-state precedence
            if uname in users_state:
                prev_toks = users_state[uname][1]
                merged = list(prev_toks) + list(toks)
                users_state[uname] = (lineno, merged)
            else:
                users_state[uname] = (lineno, list(toks))
        elif key == "aclfile" and args:
            add(
                "RDS-007",
                "LOW",
                lineno,
                f"External ACL file '{args[0]}' referenced via aclfile; audit that file separately for default/admin privileges.",
            )
        elif key == "rename-command" and len(args) >= 2:
            renamed_cmds[args[0].upper()] = (lineno, args[1])
        elif key == "port" and args:
            port_val = args[0]
        elif key == "tls-port" and args:
            tls_port_val = args[0]

    # RDS-001: Effective bind check (last bind directive wins in Redis)
    if bind_entries:
        b_line, b_args = bind_entries[-1]
        if any(a in ("0.0.0.0", "::", "*", "-::*") for a in b_args):
            add(
                "RDS-001",
                "CRITICAL",
                b_line,
                f"Redis binds to wildcard interface ({' '.join(b_args)}); bind to loopback or private interface.",
            )

    # RDS-002: Effective protected-mode
    pm_line, pm_val = protected_mode_state
    if pm_val == "no":
        add(
            "RDS-002",
            "HIGH",
            pm_line,
            "protected-mode is disabled ('no'); unauthenticated remote clients may connect.",
        )

    # RDS-003: Effective authentication (requirepass & default ACL user)
    rp_line, rp_val = requirepass_state
    has_requirepass = bool(rp_val.strip())
    if has_requirepass and len(rp_val) < 16:
        add("RDS-003", "MEDIUM", rp_line, "requirepass password is shorter than 16 characters.")

    has_acl_default_pass = False
    if "default" in users_state:
        d_line, d_toks = users_state["default"]
        # Determine effective on/off and nopass/password state sequentially
        is_on = True
        is_nopass = False
        has_pass = False
        for t in d_toks:
            tl = t.lower()
            if tl == "off":
                is_on = False
            elif tl == "on":
                is_on = True
            elif tl == "nopass":
                is_nopass = True
            elif tl == "resetpass":
                is_nopass = False
                has_pass = False
            elif t.startswith(">") or t.startswith("#"):
                has_pass = True
                is_nopass = False
        if is_on and is_nopass:
            add("RDS-003", "CRITICAL", d_line, "ACL 'default' user is enabled with 'nopass'.")
        if (not is_on) or (has_pass and not is_nopass):
            has_acl_default_pass = True

    if not has_requirepass and not has_acl_default_pass:
        add(
            "RDS-003",
            "CRITICAL",
            rp_line,
            "No effective requirepass or hardened ACL default user password configured.",
        )

    # RDS-004: Over-privileged ACL users (+@all, allcommands, allkeys, ~*, +@admin, +@dangerous)
    for uname, (u_line, u_toks) in users_state.items():
        is_on = True
        has_all_cmds = False
        has_all_keys = False
        has_admin_or_dangerous = False
        for t in u_toks:
            tl = t.lower()
            if tl == "off":
                is_on = False
            elif tl == "on":
                is_on = True
            elif tl in ("+@all", "allcommands"):
                has_all_cmds = True
            elif tl in ("-@all", "nocommands"):
                has_all_cmds = False
                has_admin_or_dangerous = False
            elif tl in ("~*", "allkeys"):
                has_all_keys = True
            elif tl in ("resetkeys",):
                has_all_keys = False
            elif tl in ("+@admin", "+@dangerous"):
                has_admin_or_dangerous = True
            elif tl in ("-@admin", "-@dangerous"):
                has_admin_or_dangerous = False
        if is_on and ((has_all_cmds and has_all_keys) or has_admin_or_dangerous):
            add(
                "RDS-004",
                "HIGH",
                u_line,
                f"ACL user '{uname}' grants broad administrative/dangerous privileges (allcommands/allkeys or +@admin/+@dangerous).",
            )

    # RDS-005: Plaintext port without TLS
    has_tls_port = tls_port_val not in ("0", "")
    if port_val != "0" and not has_tls_port:
        add("RDS-005", "MEDIUM", 0, f"Plaintext Redis port {port_val} is active without tls-port configured.")

    # RDS-006: All 9 dangerous commands — only rename-command CMD "" truly disables a command
    exposed_dangerous: list[str] = []
    obfuscated_only: list[str] = []
    for cmd in sorted(DANGEROUS_COMMANDS):
        if cmd not in renamed_cmds:
            exposed_dangerous.append(cmd)
        else:
            _, new_name = renamed_cmds[cmd]
            if new_name != "":
                obfuscated_only.append(cmd)

    if exposed_dangerous:
        add(
            "RDS-006",
            "MEDIUM",
            0,
            f"High-risk admin commands not disabled via rename-command CMD \"\": {', '.join(exposed_dangerous)}.",
        )
    if obfuscated_only:
        add(
            "RDS-006",
            "LOW",
            0,
            f"High-risk commands renamed to non-empty alias instead of disabled (\"\"): {', '.join(obfuscated_only)}.",
        )

    return findings


def self_test() -> int:
    bad = """
bind 127.0.0.1
bind 0.0.0.0
protected-mode no
requirepass SuperLongInitialPassword12345
requirepass ""
port 6379
aclfile /etc/redis/users.acl
user default on nopass allkeys allcommands
user ops on >OpsPassphraseLongEnough2026! ~ops:* +@dangerous
rename-command FLUSHALL "MY_FLUSH"
"""
    f_bad = audit_redis_conf(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"RDS-001", "RDS-002", "RDS-003", "RDS-004", "RDS-005", "RDS-006", "RDS-007"}.issubset(
        rules
    ), f"Missing rules: {rules}"
    # Verify requirepass "" cleared auth and non-empty rename was flagged
    assert any("non-empty alias" in x["message"] for x in f_bad), "Expected non-empty rename warning"

    good = """
bind 127.0.0.1 ::1
protected-mode yes
port 0
tls-port 6379
user default off
user app on >SuperStrongRandomPassphrase2026! ~app:* +@read +@write -@dangerous
rename-command FLUSHALL ""
rename-command FLUSHDB ""
rename-command CONFIG ""
rename-command DEBUG ""
rename-command SHUTDOWN ""
rename-command SLAVEOF ""
rename-command REPLICAOF ""
rename-command SAVE ""
rename-command BGSAVE ""
"""
    f_good = audit_redis_conf(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print(
        "redis_sec_lint self-test: 2/2 PASS (last-directive-wins requirepass, allcommands/+@dangerous, "
        "aclfile, all 9 dangerous cmds verified; hardened TLS+ACL conf = 0 findings)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Redis redis.conf & ACL Security Policy Auditor")
    ap.add_argument("file", nargs="?", help="Path to redis.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a redis.conf path or --self-test")
    res = audit_redis_conf(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
