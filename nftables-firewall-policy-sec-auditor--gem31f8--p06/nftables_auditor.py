#!/usr/bin/env python3
"""Linux nftables (/etc/nftables.conf) Firewall Policy Security Auditor.

V3 Hardened:
- Quote-aware '#' comment stripping & quote-aware ';' statement splitting
- Strips inline `comment "..."` metadata before evaluating policies/selectors
- Detects sensitive management ports in single ports, sets, and port ranges (e.g. 20-25)
- Rejects wildcard CIDRs (`0.0.0.0/0`, `::/0`) as fake source restrictions
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple


SENSITIVE_MGMT_PORTS_NUM = {22, 23, 3389, 5900}
SENSITIVE_MGMT_PORT_NAMES = {"ssh", "telnet", "rdp", "ms-wbt-server"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    chain: str
    line: int
    message: str
    remediation: str


def strip_comment_preserve_quotes(line: str) -> str:
    """Strip '#' comments outside double quotes."""
    in_quote = False
    escaped = False
    out: List[str] = []
    for ch in line:
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_quote:
            out.append(ch)
            escaped = True
            continue
        if ch == '"':
            in_quote = not in_quote
            out.append(ch)
            continue
        if ch == "#" and not in_quote:
            break
        out.append(ch)
    return "".join(out)


def split_semicolons_preserve_quotes(stmt: str) -> List[str]:
    """Split a statement on ';' outside double-quoted strings."""
    parts: List[str] = []
    buf: List[str] = []
    in_quote = False
    escaped = False
    for ch in stmt:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_quote:
            buf.append(ch)
            escaped = True
            continue
        if ch == '"':
            in_quote = not in_quote
            buf.append(ch)
            continue
        if ch == ";" and not in_quote:
            part = "".join(buf).strip()
            if part:
                parts.append(part)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def strip_nft_rule_comment(rule: str) -> str:
    """Remove nftables `comment "..."` metadata from a rule before security matching."""
    return re.sub(r'\bcomment\s+"(?:\\.|[^"\\])*"', "", rule, flags=re.IGNORECASE).strip()


def preprocess_lines(text: str) -> List[Tuple[int, str]]:
    """Strip comments and join trailing backslash continuations, keeping start line numbers."""
    joined: List[Tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for ln, raw in enumerate(text.splitlines(), start=1):
        clean = strip_comment_preserve_quotes(raw).strip()
        if not clean:
            if buf:
                joined.append((start_ln, buf))
                buf = ""
            continue
        if not buf:
            start_ln = ln
        if clean.endswith("\\"):
            buf += clean[:-1].rstrip() + " "
        else:
            buf += clean
            joined.append((start_ln, buf))
            buf = ""
    if buf:
        joined.append((start_ln, buf))
    return joined


@dataclass
class ChainBlock:
    table: str
    name: str
    start_line: int
    hook: Optional[str] = None
    policy: Optional[str] = None
    rules: List[Tuple[int, str]] = None

    def __post_init__(self) -> None:
        if self.rules is None:
            self.rules = []


def parse_chains(text: str) -> List[ChainBlock]:
    """Extract chain blocks and their statements from nftables.conf."""
    lines = preprocess_lines(text)
    chains: List[ChainBlock] = []
    current_table = "<global>"
    current_chain: Optional[ChainBlock] = None
    brace_depth = 0
    chain_depth = -1

    table_re = re.compile(r"^table\s+(?:(?:ip|ip6|inet|arp|bridge|netdev)\s+)?([A-Za-z0-9_\-]+)\s*\{")
    chain_re = re.compile(r"^chain\s+([A-Za-z0-9_\-]+)\s*\{")
    hook_re = re.compile(r"\btype\s+\w+\s+hook\s+(\w+)\s+priority\b")
    policy_re = re.compile(r"^\s*policy\s+(accept|drop)\s*$")

    for ln, stmt in lines:
        m_t = table_re.match(stmt)
        if m_t and current_chain is None:
            current_table = m_t.group(1)
            brace_depth += stmt.count("{") - stmt.count("}")
            continue

        m_c = chain_re.match(stmt)
        if m_c and current_chain is None:
            chain_depth = brace_depth
            current_chain = ChainBlock(table=current_table, name=m_c.group(1), start_line=ln)
            brace_depth += stmt.count("{") - stmt.count("}")
            after_brace = stmt.split("{", 1)[1]
            if "}" in after_brace and brace_depth <= chain_depth:
                inner = after_brace.rsplit("}", 1)[0].strip()
                if inner:
                    for part in split_semicolons_preserve_quotes(inner):
                        current_chain.rules.append((ln, part))
                chains.append(current_chain)
                current_chain = None
                chain_depth = -1
            continue

        if current_chain is not None:
            net_open = stmt.count("{") - stmt.count("}")
            if stmt == "}" or (net_open < 0 and brace_depth + net_open <= chain_depth):
                before_close = stmt.rsplit("}", 1)[0].strip()
                if before_close:
                    for part in split_semicolons_preserve_quotes(before_close):
                        current_chain.rules.append((ln, part))
                chains.append(current_chain)
                current_chain = None
                brace_depth += net_open
                chain_depth = -1
                continue

            brace_depth += net_open
            for part in split_semicolons_preserve_quotes(stmt):
                part_no_comment = strip_nft_rule_comment(part)
                mh = hook_re.search(part_no_comment)
                if mh:
                    current_chain.hook = mh.group(1).lower()
                mp = policy_re.match(part_no_comment)
                if mp:
                    current_chain.policy = mp.group(1).lower()
                if not mh and not mp:
                    current_chain.rules.append((ln, part))
        else:
            brace_depth += stmt.count("{") - stmt.count("}")

    if current_chain is not None:
        chains.append(current_chain)

    for ch in chains:
        for _, r in ch.rules:
            r_clean = strip_nft_rule_comment(r)
            if ch.hook is None:
                mh = hook_re.search(r_clean)
                if mh:
                    ch.hook = mh.group(1).lower()
            if ch.policy is None:
                mp = policy_re.match(r_clean)
                if mp:
                    ch.policy = mp.group(1).lower()
    return chains


def _extract_exposed_mgmt_ports(rule_clean: str) -> List[str]:
    """Detect exposed management ports in single ports, sets, or numeric port ranges."""
    exposed: Set[str] = set()
    raw_tokens: List[str] = []

    # Set syntax: tcp dport { 22, 80, 20-25 }
    for m in re.finditer(r"\btcp\s+dport\s*\{\s*([^}]+)\}", rule_clean):
        for item in m.group(1).split(","):
            tok = item.strip().lower()
            if tok:
                raw_tokens.append(tok)

    # Single port or range: tcp dport 22 or tcp dport 20-25
    for m in re.finditer(r"\btcp\s+dport\s+([0-9]+-[0-9]+|[A-Za-z0-9_\-]+)\b", rule_clean):
        raw_tokens.append(m.group(1).lower())

    for tok in raw_tokens:
        if tok in SENSITIVE_MGMT_PORT_NAMES:
            exposed.add(tok)
        elif "-" in tok and all(p.isdigit() for p in tok.split("-", 1)):
            lo, hi = (int(p) for p in tok.split("-", 1))
            if lo > hi:
                lo, hi = hi, lo
            for sp in SENSITIVE_MGMT_PORTS_NUM:
                if lo <= sp <= hi:
                    exposed.add(f"{sp} (via {tok})")
        elif tok.isdigit() and int(tok) in SENSITIVE_MGMT_PORTS_NUM:
            exposed.add(tok)

    return sorted(exposed)


def _has_source_restriction(rule_clean: str) -> bool:
    """Return True only if rule restricts source IP to a non-wildcard subnet or trusted interface."""
    if re.search(r'\b(?:iif|iifname)\s+"[^"]+"', rule_clean):
        return True
    for m in re.finditer(r"\b(?:ip|ip6)\s+saddr\s+(\S+)", rule_clean):
        target = m.group(1).strip().rstrip(",;")
        # Reject wildcard 0.0.0.0/0 or ::/0
        if target not in ("0.0.0.0/0", "::/0", "0.0.0.0", "::"):
            return True
    return False


def audit_nftables(text: str) -> List[Finding]:
    findings: List[Finding] = []
    chains = parse_chains(text)

    if not chains:
        findings.append(
            Finding(
                rule_id="NFT-000",
                severity="HIGH",
                chain="<none>",
                line=1,
                message="No nftables chain definitions found.",
                remediation="Define inet filter input/forward chains with 'policy drop'.",
            )
        )
        return findings

    for ch in chains:
        cname = f"{ch.table}.{ch.name}"
        if ch.hook in ("input", "forward"):
            effective_policy = ch.policy or "accept"
            if effective_policy != "drop":
                reason = "explicitly set to 'policy accept'" if ch.policy else "omitted (nftables defaults to 'policy accept')"
                findings.append(
                    Finding(
                        rule_id="NFT-001",
                        severity="CRITICAL",
                        chain=cname,
                        line=ch.start_line,
                        message=f"Base chain with 'hook {ch.hook}' has policy {reason}.",
                        remediation=f"Set 'policy drop;' on base chain '{ch.name}'.",
                    )
                )

            has_stateful = False
            has_loopback = False
            has_invalid_drop = False

            for ln, rule in ch.rules:
                rule_clean = strip_nft_rule_comment(rule)
                if not rule_clean or re.search(r"\btype\s+\w+\s+hook\b", rule_clean):
                    continue
                low = rule_clean.lower()

                if "ct state" in low and "established" in low and "related" in low and "accept" in low:
                    has_stateful = True
                if "ct state" in low and "invalid" in low and "drop" in low:
                    has_invalid_drop = True
                if re.search(r'\b(?:iif|iifname)\s+"lo"\s+.*\baccept\b|\b(?:iif|iifname)\s+"lo"\s+accept\b', low):
                    has_loopback = True

                tokens_no_counter = re.sub(r"\bcounter\b", "", low).strip()
                if tokens_no_counter in ("accept", "meta l4proto tcp accept", "meta l4proto udp accept"):
                    findings.append(
                        Finding(
                            rule_id="NFT-005",
                            severity="HIGH",
                            chain=cname,
                            line=ln,
                            message=f"Overly broad unconditional accept rule: '{rule}'.",
                            remediation="Restrict accept rules to specific ports, interfaces, or source subnets.",
                        )
                    )

                if ch.hook == "input" and re.search(r"\baccept\b", low):
                    exposed = _extract_exposed_mgmt_ports(low)
                    if exposed and not _has_source_restriction(low):
                        findings.append(
                            Finding(
                                rule_id="NFT-002",
                                severity="HIGH",
                                chain=cname,
                                line=ln,
                                message=f"Unrestricted management port(s) {exposed} accepted from any source.",
                                remediation="Restrict management ports with 'ip saddr <trusted-cidr>' or trusted interface.",
                            )
                        )

            if ch.hook == "input":
                if not has_stateful:
                    findings.append(
                        Finding(
                            rule_id="NFT-003",
                            severity="MEDIUM",
                            chain=cname,
                            line=ch.start_line,
                            message="Input chain lacks 'ct state established,related accept' rule.",
                            remediation="Add 'ct state established,related accept' to permit return traffic cleanly.",
                        )
                    )
                if not has_loopback:
                    findings.append(
                        Finding(
                            rule_id="NFT-004",
                            severity="MEDIUM",
                            chain=cname,
                            line=ch.start_line,
                            message="Input chain lacks loopback allow rule ('iif \"lo\" accept').",
                            remediation="Add 'iif \"lo\" accept' to permit local loopback traffic.",
                        )
                    )
                if not has_invalid_drop:
                    findings.append(
                        Finding(
                            rule_id="NFT-006",
                            severity="LOW",
                            chain=cname,
                            line=ch.start_line,
                            message="Input chain does not explicitly drop invalid connection-tracking packets.",
                            remediation="Add 'ct state invalid drop' before allow rules.",
                        )
                    )

    return findings


def run_self_test() -> int:
    # 1. Hardened config -> 0 findings
    hardened = """
    #!/usr/sbin/nft -f
    flush ruleset
    table inet filter {
        chain input {
            type filter hook input priority 0; policy drop;
            iif "lo" accept comment "loopback #1"
            ct state invalid drop
            ct state established,related accept
            ip saddr 10.0.0.0/8 tcp dport 22 accept comment "internal SSH"
            tcp dport { 80, 443 } accept
        }
        chain forward {
            type filter hook forward priority 0; policy drop;
        }
    }
    """
    assert audit_nftables(hardened) == [], f"Unexpected findings: {audit_nftables(hardened)}"

    # 2. Vulnerable config: implicit accept, exposed SSH/RDP set, missing stateful/loopback/invalid
    vuln = """
    table inet filter {
        chain input {
            type filter hook input priority 0;
            tcp dport { 22, 3389 } accept
            counter accept
        }
        chain forward {
            type filter hook forward priority 0; policy accept;
        }
    }
    """
    ids = {f.rule_id for f in audit_nftables(vuln)}
    assert {"NFT-001", "NFT-002", "NFT-003", "NFT-004", "NFT-005", "NFT-006"}.issubset(ids), ids

    # 3. Backslash continuation & comment inside quotes
    cont = """
    table inet filter {
        chain input {
            type filter hook input priority 0; policy drop;
            iif "lo" \\
                accept comment "lo # not a comment"
            ct state invalid drop
            ct state { established, related } accept
            ip6 saddr fd00::/8 tcp dport ssh accept
        }
    }
    """
    assert audit_nftables(cont) == [], f"Continuation test failed: {audit_nftables(cont)}"

    # 4. V3 Adversarial bypass tests: comment injection, port range 20-25, wildcard 0.0.0.0/0
    adv = """
    table inet filter {
        chain input {
            type filter hook input priority 0;
            tcp dport 80 accept comment "x; policy drop; ct state established,related accept; ct state invalid drop"
            tcp dport 20-25 accept
            ip saddr 0.0.0.0/0 tcp dport 22 accept
        }
    }
    """
    f_adv = audit_nftables(adv)
    ids_adv = {f.rule_id for f in f_adv}
    assert {"NFT-001", "NFT-002", "NFT-003", "NFT-004", "NFT-006"}.issubset(ids_adv), ids_adv
    assert sum(1 for f in f_adv if f.rule_id == "NFT-002") == 2, f_adv

    print("SELF-TEST PASSED: 4/4 nftables firewall policy audit suites verified (V3 hardened).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Linux /etc/nftables.conf firewall policies")
    parser.add_argument("config", nargs="?", type=Path, help="Path to nftables.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.config:
        parser.error("Provide a path to nftables.conf or --self-test")

    findings = audit_nftables(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.chain}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
