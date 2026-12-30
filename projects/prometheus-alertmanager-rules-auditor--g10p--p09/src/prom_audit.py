"""Offline Prometheus alerting rules & Alertmanager config auditor CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List
import yaml

DUR_RE = re.compile(r"^(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")


def _parse_seconds(dur: str) -> int:
    m = DUR_RE.match(str(dur).strip())
    if not m or not any(m.groups()):
        return -1
    d, h, mn, s = [int(x or 0) for x in m.groups()]
    return d * 86400 + h * 3600 + mn * 60 + s


def audit_prometheus_yaml(raw_yaml: str, scrape_interval_s: int = 30) -> List[Dict[str, Any]]:
    data = yaml.safe_load(raw_yaml)
    if not isinstance(data, dict):
        return [{"id": "PRM000", "severity": "ERROR", "message": "Top-level YAML must be a mapping."}]
    findings: List[Dict[str, Any]] = []

    # 1. Prometheus alerting rules (groups:)
    for grp in data.get("groups") or []:
        if not isinstance(grp, dict):
            continue
        gname = grp.get("name", "unnamed")
        for rule in grp.get("rules") or []:
            if not isinstance(rule, dict) or "alert" not in rule:
                continue
            aname = rule["alert"]
            expr = str(rule.get("expr", ""))
            # PRM001: missing or 0s `for:` clause -> alert flapping
            for_val = rule.get("for")
            if not for_val or _parse_seconds(str(for_val)) <= 0:
                findings.append({"id": "PRM001", "severity": "MEDIUM", "message": f"Alert '{gname}/{aname}' missing positive 'for:' duration (alert flapping risk)."})

            # PRM002: rate()/increase() window < 2 * scrape_interval
            for m in re.finditer(r"\b(?:rate|irate|increase)\s*\([^)]*\[(\d+[smhd])\]", expr):
                win_s = _parse_seconds(m.group(1))
                if 0 <= win_s < 2 * scrape_interval_s:
                    findings.append({"id": "PRM002", "severity": "HIGH", "message": f"Alert '{gname}/{aname}' uses rate/increase window [{m.group(1)}] < 2x scrape_interval ({scrape_interval_s}s)."})

            # PRM003: empty/match-all regex matcher =~".*"
            if re.search(r'=~\s*"\.\*"', expr):
                findings.append({"id": "PRM003", "severity": "LOW", "message": f"Alert '{gname}/{aname}' uses redundant match-all regex =~\" .* \"."})

            # PRM004: missing severity label or summary/description annotation
            labels = rule.get("labels") or {}
            ann = rule.get("annotations") or {}
            if not isinstance(labels, dict) or "severity" not in labels:
                findings.append({"id": "PRM004", "severity": "MEDIUM", "message": f"Alert '{gname}/{aname}' missing 'labels.severity'."})
            if not isinstance(ann, dict) or ("summary" not in ann and "description" not in ann):
                findings.append({"id": "PRM005", "severity": "LOW", "message": f"Alert '{gname}/{aname}' missing 'annotations.summary' or 'description'."})

    # 2. Alertmanager config (route: / receivers:)
    if "route" in data or "receivers" in data:
        route = data.get("route") or {}
        receivers = data.get("receivers") or []
        rec_names = {r.get("name") for r in receivers if isinstance(r, dict) and r.get("name")}
        if isinstance(route, dict):
            if not route.get("group_by"):
                findings.append({"id": "PRM006", "severity": "MEDIUM", "message": "Alertmanager root route missing 'group_by' (notification storm risk)."})
            default_rec = route.get("receiver")
            if default_rec and default_rec not in rec_names:
                findings.append({"id": "PRM007", "severity": "CRITICAL", "message": f"Alertmanager root route references undefined receiver '{default_rec}'."})
        for r in receivers:
            if not isinstance(r, dict):
                continue
            rname = r.get("name", "unnamed")
            for cfg_key in ("webhook_configs", "slack_configs", "pagerduty_configs", "email_configs"):
                for item in r.get(cfg_key) or []:
                    if not isinstance(item, dict):
                        continue
                    # Plaintext inline secret keys instead of *_file
                    for sk in ("api_url", "service_key", "routing_key", "auth_password", "bearer_token"):
                        val = item.get(sk)
                        if isinstance(val, str) and val and not val.startswith("$"):
                            findings.append({"id": "PRM008", "severity": "HIGH", "message": f"Receiver '{rname}' embeds plaintext '{sk}' in {cfg_key} (use *_file)."})
                    url = str(item.get("url", ""))
                    if url.startswith("http://") and "127.0.0.1" not in url and "localhost" not in url:
                        findings.append({"id": "PRM009", "severity": "HIGH", "message": f"Receiver '{rname}' sends alerts over plaintext http:// webhook ({url})."})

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
