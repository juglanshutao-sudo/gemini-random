"""Offline Prometheus alerting rules & Alertmanager config auditor CLI (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Set
from urllib.parse import urlparse
import yaml

DUR_RE = re.compile(r"^(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")


def _parse_seconds(dur: str) -> int:
    m = DUR_RE.match(str(dur).strip())
    if not m or not any(m.groups()):
        return -1
    w_, d, h, mn, s = [int(x or 0) for x in m.groups()]
    return w_ * 604800 + d * 86400 + h * 3600 + mn * 60 + s


def _extract_rate_windows(expr: str) -> List[str]:
    """Balanced-paren scanner for rate/irate/increase/delta range vectors."""
    out: List[str] = []
    for m in re.finditer(r"\b(?:rate|irate|increase|delta|idelta)\s*\(", expr):
        depth = 1
        i = m.end()
        start = i
        while i < len(expr) and depth > 0:
            if expr[i] == "(":
                depth += 1
            elif expr[i] == ")":
                depth -= 1
            i += 1
        inner = expr[start : i - 1]
        for bm in re.finditer(r"\[\s*([0-9wdhms]+)\s*\]", inner):
            out.append(bm.group(1))
    return out


def _check_routes_recursive(route: Any, rec_names: Set[str], findings: List[Dict[str, Any]], is_root: bool = False) -> None:
    if not isinstance(route, dict):
        return
    if is_root and not route.get("group_by"):
        findings.append({"id": "PRM006", "severity": "MEDIUM", "message": "Alertmanager root route missing 'group_by'."})
    rec = route.get("receiver")
    if rec and rec not in rec_names:
        findings.append({"id": "PRM007", "severity": "CRITICAL", "message": f"Alertmanager route references undefined receiver '{rec}'."})
    sub_routes = route.get("routes")
    if isinstance(sub_routes, list):
        for sr in sub_routes:
            _check_routes_recursive(sr, rec_names, findings, is_root=False)


def _is_insecure_http_url(url: str) -> bool:
    try:
        p = urlparse(url.strip())
        if p.scheme.lower() != "http":
            return False
        host = (p.hostname or "").lower()
        return host not in ("127.0.0.1", "localhost", "::1")
    except Exception:
        return False


def audit_prometheus_yaml(raw_yaml: str, scrape_interval_s: int = 30) -> List[Dict[str, Any]]:
    try:
        data = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        return [{"id": "PRM000", "severity": "ERROR", "message": f"Invalid YAML syntax: {exc}"}]
    if not isinstance(data, dict):
        return [{"id": "PRM000", "severity": "ERROR", "message": "Top-level YAML must be a mapping."}]
    findings: List[Dict[str, Any]] = []

    groups = data.get("groups")
    if isinstance(groups, list):
        for grp in groups:
            if not isinstance(grp, dict):
                continue
            gname = str(grp.get("name", "unnamed"))
            rules = grp.get("rules")
            if not isinstance(rules, list):
                continue
            for rule in rules:
                if not isinstance(rule, dict) or "alert" not in rule:
                    continue
                aname = str(rule["alert"])
                expr = str(rule.get("expr", ""))
                for_val = rule.get("for")
                if not for_val or _parse_seconds(str(for_val)) <= 0:
                    findings.append({"id": "PRM001", "severity": "MEDIUM", "message": f"Alert '{gname}/{aname}' missing positive 'for:' duration."})

                for win in _extract_rate_windows(expr):
                    win_s = _parse_seconds(win)
                    if 0 <= win_s < 2 * scrape_interval_s:
                        findings.append({"id": "PRM002", "severity": "HIGH", "message": f"Alert '{gname}/{aname}' uses range window [{win}] < 2x scrape_interval ({scrape_interval_s}s)."})

                if re.search(r"""=~\s*['"](?:\^)?\.\*(?:\$)?['"]""", expr):
                    findings.append({"id": "PRM003", "severity": "LOW", "message": f"Alert '{gname}/{aname}' uses redundant match-all regex =~'.*'."})

                labels = rule.get("labels") if isinstance(rule.get("labels"), dict) else {}
                ann = rule.get("annotations") if isinstance(rule.get("annotations"), dict) else {}
                if "severity" not in labels:
                    findings.append({"id": "PRM004", "severity": "MEDIUM", "message": f"Alert '{gname}/{aname}' missing 'labels.severity'."})
                if "summary" not in ann and "description" not in ann:
                    findings.append({"id": "PRM005", "severity": "LOW", "message": f"Alert '{gname}/{aname}' missing 'annotations.summary' or 'description'."})

    if "route" in data or "receivers" in data:
        receivers = data.get("receivers") if isinstance(data.get("receivers"), list) else []
        rec_names = {r.get("name") for r in receivers if isinstance(r, dict) and r.get("name")}
        _check_routes_recursive(data.get("route"), rec_names, findings, is_root=True)
        for r in receivers:
            if not isinstance(r, dict):
                continue
            rname = str(r.get("name", "unnamed"))
            for cfg_key, items in r.items():
                if not str(cfg_key).endswith("_configs") or not isinstance(items, list):
                    continue
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    for sk in ("api_url", "service_key", "routing_key", "auth_password", "bearer_token", "webhook_url"):
                        val = item.get(sk)
                        if isinstance(val, str) and val and not val.startswith("$"):
                            findings.append({"id": "PRM008", "severity": "HIGH", "message": f"Receiver '{rname}' embeds plaintext '{sk}' in {cfg_key}."})
                    hcfg = item.get("http_config") if isinstance(item.get("http_config"), dict) else {}
                    if isinstance(hcfg.get("bearer_token"), str) and hcfg["bearer_token"]:
                        findings.append({"id": "PRM008", "severity": "HIGH", "message": f"Receiver '{rname}' embeds plaintext http_config.bearer_token."})
                    for uk in ("url", "api_url", "webhook_url"):
                        uval = item.get(uk)
                        if isinstance(uval, str) and _is_insecure_http_url(uval):
                            findings.append({"id": "PRM009", "severity": "HIGH", "message": f"Receiver '{rname}' uses plaintext http:// endpoint ({uval})."})

    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline Prometheus & Alertmanager auditor")
    ap.add_argument("config", type=pathlib.Path)
    ap.add_argument("--scrape-interval", type=int, default=30)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_prometheus_yaml(args.config.read_text(encoding="utf-8"), scrape_interval_s=args.scrape_interval)
    if args.json:
        print(json.dumps({"file": str(args.config), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
