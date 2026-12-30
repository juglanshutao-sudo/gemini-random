"""Offline Ollama .env / systemd override Security Auditor V2 (shlex multi-var, bare :port, wildcard CORS)."""
import argparse, json, re, shlex, sys

def _strip_comment(val: str) -> str:
    val = val.strip()
    if val.startswith('"') and '"' in val[1:]:
        return val[1:val.index('"', 1)]
    if val.startswith("'") and "'" in val[1:]:
        return val[1:val.index("'", 1)]
    return val.split("#", 1)[0].strip()

def _parse_ollama_env(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("Environment="):
            rest = line[len("Environment="):].strip()
            try:
                toks = shlex.split(rest)
            except ValueError:
                toks = [rest.strip("\"'")]
            for tok in toks:
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    out[k.strip()] = (v.strip(), idx)
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = (_strip_comment(v), idx)
    return out

def audit_ollama_config(text: str) -> list[dict]:
    env = _parse_ollama_env(text)
    findings = []
    host, ln = env.get("OLLAMA_HOST", ("", 1))
    if any(w in host for w in ("0.0.0.0", "[::]", "::")) or re.match(r"^:\d+$", host):
        findings.append({"id": "OL-NET-001", "severity": "CRITICAL", "line": ln, "message": f"OLLAMA_HOST ({host}) exposes unauthenticated Ollama API to all interfaces."})
    orig, ln = env.get("OLLAMA_ORIGINS", ("", 1))
    if orig:
        tokens = [t.strip().lower() for t in orig.split(",") if t.strip()]
        if any("*" in t for t in tokens):
            findings.append({"id": "OL-CORS-001", "severity": "HIGH", "line": ln, "message": f"OLLAMA_ORIGINS contains wildcard pattern ({orig})."})
    dbg, ln = env.get("OLLAMA_DEBUG", ("0", 1))
    if dbg.lower() in ("1", "true", "yes"):
        findings.append({"id": "OL-DEBUG-001", "severity": "LOW", "line": ln, "message": "OLLAMA_DEBUG is enabled (verbose prompt/model logging)."})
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
    return {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "ollama-auditor", "version": "2.0.0", "rules": list(rules.values())}}, "results": results}]}

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--format", choices=["json", "sarif"], default="json")
    args = ap.parse_args()
    try:
        findings = audit_ollama_config(open(args.path, encoding="utf-8").read())
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(to_sarif(findings, args.path) if args.format == "sarif" else findings, indent=2))

if __name__ == "__main__":
    main()
