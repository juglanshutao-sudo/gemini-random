"""Offline Portainer docker-compose.yml / .env Security Auditor V2 (SARIF 2.1.0)."""
import argparse, json, re, sys, yaml

def _parse_env_block(env) -> dict[str, str]:
    out = {}
    if isinstance(env, dict):
        for k, v in env.items():
            out[str(k)] = "" if v is None else str(v)
    elif isinstance(env, list):
        for item in env:
            s = str(item)
            if "=" in s:
                k, v = s.split("=", 1)
                out[k.strip()] = v.strip()
    return out

def _is_port_9443(p) -> bool:
    if isinstance(p, dict):
        return str(p.get("target", "")) == "9443"
    return bool(re.search(r"(^|:)9443(/|$)", str(p)))

def _is_port_9000_exposed(p) -> bool:
    if isinstance(p, dict):
        return str(p.get("target", "")) == "9000"
    s = str(p).split("/")[0]
    return bool(re.search(r"(^|:)9000$", s))

def audit_portainer_compose(text: str) -> list[dict]:
    findings = []
    data = yaml.safe_load(text) or {}
    services = data.get("services") or {}
    for svc_name, svc in services.items():
        if not isinstance(svc, dict):
            continue
        if svc.get("privileged") is True:
            findings.append({"id": "PORT-PRIV-001", "severity": "CRITICAL", "line": 1, "message": f"Service {svc_name} runs with privileged: true."})
        if svc.get("network_mode") == "host":
            findings.append({"id": "PORT-NET-001", "severity": "HIGH", "line": 1, "message": f"Service {svc_name} uses network_mode: host."})
        for vol in (svc.get("volumes") or []):
            if isinstance(vol, dict):
                if "docker.sock" in str(vol.get("source", "")) and not vol.get("read_only", False):
                    findings.append({"id": "PORT-SOCK-001", "severity": "CRITICAL", "line": 1, "message": f"Service {svc_name} mounts docker.sock writable (long syntax)."})
            else:
                parts = str(vol).split(":")
                if len(parts) >= 2 and "docker.sock" in parts[0]:
                    flags = parts[2].split(",") if len(parts) >= 3 else []
                    if "ro" not in flags:
                        findings.append({"id": "PORT-SOCK-001", "severity": "CRITICAL", "line": 1, "message": f"Service {svc_name} mounts docker.sock writable."})
        ports = svc.get("ports") or []
        for p in ports:
            if _is_port_9000_exposed(p):
                findings.append({"id": "PORT-TLS-001", "severity": "HIGH", "line": 1, "message": f"Service {svc_name} exposes legacy HTTP port 9000 ({p})."})
        if ports and not any(_is_port_9443(p) for p in ports):
            findings.append({"id": "PORT-TLS-002", "severity": "MEDIUM", "line": 1, "message": f"Service {svc_name} does not expose HTTPS port 9443."})
        env = _parse_env_block(svc.get("environment"))
        if env.get("EDGE_INSECURE_POLL", "0").lower() in ("1", "true", "yes"):
            findings.append({"id": "PORT-EDGE-001", "severity": "HIGH", "line": 1, "message": f"Service {svc_name} enables EDGE_INSECURE_POLL."})
        cmd = " ".join(svc.get("command", [])) if isinstance(svc.get("command"), list) else str(svc.get("command", ""))
        if "--no-auth" in cmd:
            findings.append({"id": "PORT-AUTH-001", "severity": "CRITICAL", "line": 1, "message": f"Service {svc_name} disables authentication via --no-auth."})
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
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "portainer-auditor", "version": "2.0.0", "rules": list(rules.values())}}, "results": results}]}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    try:
        text = open(args.path, encoding="utf-8").read()
        findings = audit_portainer_compose(text)
    except (OSError, yaml.YAMLError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(to_sarif(findings, args.path) if args.format == "sarif" else findings, indent=2))
    order = {"NONE": 99, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
    if any(order.get(f["severity"], 0) >= order[args.fail_on] for f in findings):
        sys.exit(1)

if __name__ == "__main__":
    main()
