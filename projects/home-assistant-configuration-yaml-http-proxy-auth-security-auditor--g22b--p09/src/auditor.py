"""Offline Home Assistant configuration.yaml Security Auditor V2 (custom tags SafeLoader, SARIF 2.1.0)."""
import argparse, ipaddress, json, sys, yaml

class _HALoader(yaml.SafeLoader):
    pass

for _tag in ("!secret", "!include", "!include_dir_named", "!include_dir_merge_named", "!include_dir_list", "!env_var"):
    _HALoader.add_constructor(_tag, lambda loader, node: f"<ha_tag:{node.tag}>")

def _is_wildcard_cidr(cidr: str) -> bool:
    try:
        net = ipaddress.ip_network(cidr, strict=False)
        return net.prefixlen == 0
    except ValueError:
        return False

def audit_home_assistant_yaml(text: str) -> list[dict]:
    data = yaml.load(text, Loader=_HALoader) or {}
    findings = []
    http = data.get("http") or {}
    if isinstance(http, dict):
        use_xff = http.get("use_x_forwarded_for") is True
        proxies = http.get("trusted_proxies") or []
        if use_xff and not proxies:
            findings.append({"id": "HA-PROXY-002", "severity": "HIGH", "line": 1, "message": "use_x_forwarded_for is true with empty trusted_proxies."})
        for p in proxies:
            ps = str(p)
            if _is_wildcard_cidr(ps):
                findings.append({"id": "HA-PROXY-001", "severity": "CRITICAL", "line": 1, "message": f"trusted_proxies contains wildcard CIDR ({ps})."})
        cors = http.get("cors_allowed_origins") or []
        if isinstance(cors, str):
            cors = [cors]
        if any("*" in str(c) for c in cors):
            findings.append({"id": "HA-CORS-001", "severity": "HIGH", "line": 1, "message": "cors_allowed_origins contains wildcard '*'."})
        if http.get("ip_ban_enabled") is False:
            findings.append({"id": "HA-AUTH-002", "severity": "MEDIUM", "line": 1, "message": "http.ip_ban_enabled is explicitly disabled."})
    ha = data.get("homeassistant") or {}
    auth_providers = ha.get("auth_providers") or []
    has_ha_fallback = any(isinstance(ap, dict) and ap.get("type") == "homeassistant" for ap in auth_providers)
    for ap in auth_providers:
        if isinstance(ap, dict) and ap.get("type") == "trusted_networks":
            if ap.get("allow_bypass_login") is True:
                findings.append({"id": "HA-AUTH-001", "severity": "CRITICAL", "line": 1, "message": "trusted_networks enables allow_bypass_login: true."})
            for net_s in (ap.get("trusted_networks") or []):
                if _is_wildcard_cidr(str(net_s)):
                    findings.append({"id": "HA-AUTH-003", "severity": "CRITICAL", "line": 1, "message": f"trusted_networks includes wildcard CIDR ({net_s})."})
            if not has_ha_fallback:
                findings.append({"id": "HA-AUTH-004", "severity": "MEDIUM", "line": 1, "message": "trusted_networks configured without type: homeassistant fallback."})
    return findings

def to_sarif(findings: list[dict], uri: str = "config") -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    rules = {}
    results = []
    for f in findings:
        rid = f["id"]
        if rid not in rules:
            rules[rid] = {"id": rid, "shortDescription": {"text": f["message"]}}
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": uri}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]
        })
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "home-assistant-auditor", "version": "2.0.0", "rules": list(rules.values())}}, "results": results}]}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    try:
        findings = audit_home_assistant_yaml(open(args.path, encoding="utf-8").read())
    except (OSError, yaml.YAMLError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(to_sarif(findings, args.path) if args.format == "sarif" else findings, indent=2))

if __name__ == "__main__":
    main()
