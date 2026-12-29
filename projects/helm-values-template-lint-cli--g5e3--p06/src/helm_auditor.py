"""Helm Chart.yaml, values.yaml, and template drift/deprecation auditor (V2)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Set
import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str  # ERROR | WARN
    location: str
    message: str


DEPRECATED_APIS = {
    "extensions/v1beta1": "apps/v1 or networking.k8s.io/v1",
    "apps/v1beta1": "apps/v1",
    "apps/v1beta2": "apps/v1",
    "networking.k8s.io/v1beta1": "networking.k8s.io/v1",
    "policy/v1beta1": "policy/v1",
    "batch/v1beta1": "batch/v1",
    "rbac.authorization.k8s.io/v1beta1": "rbac.authorization.k8s.io/v1",
    "apiextensions.k8s.io/v1beta1": "apiextensions.k8s.io/v1",
    "autoscaling/v2beta1": "autoscaling/v2",
    "autoscaling/v2beta2": "autoscaling/v2",
    "storage.k8s.io/v1beta1": "storage.k8s.io/v1",
}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Helm-compatible recursive dict merge (None deletes key)."""
    out = dict(base)
    for k, v in override.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _strip_tpl_comments(text: str) -> str:
    text = re.sub(r"\{\{-?\s*/\*[\s\S]*?\*/\s*-?\}\}", "", text)
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


def _flatten_keys(obj: Any, prefix: str = "") -> Set[str]:
    keys: Set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else str(k)
            keys.add(full)
            keys |= _flatten_keys(v, full)
    return keys


def audit_chart(chart_dir: pathlib.Path, env_values: Optional[pathlib.Path] = None) -> List[Finding]:
    findings: List[Finding] = []
    chart_yaml = chart_dir / "Chart.yaml"
    values_yaml = chart_dir / "values.yaml"
    schema_json = chart_dir / "values.schema.json"

    if not chart_yaml.exists():
        findings.append(Finding("HLM001", "ERROR", "Chart.yaml", "Missing Chart.yaml."))
    else:
        meta = yaml.safe_load(chart_yaml.read_text(encoding="utf-8")) or {}
        for req in ("apiVersion", "name", "version"):
            if not meta.get(req):
                findings.append(Finding("HLM002", "ERROR", "Chart.yaml", f"Missing required field '{req}'."))
        if meta.get("apiVersion") == "v1":
            findings.append(Finding("HLM003", "WARN", "Chart.yaml", "Chart uses legacy apiVersion: v1; upgrade to v2."))

    values: Dict[str, Any] = {}
    if values_yaml.exists():
        values = yaml.safe_load(values_yaml.read_text(encoding="utf-8")) or {}
    if env_values and env_values.exists():
        override = yaml.safe_load(env_values.read_text(encoding="utf-8")) or {}
        if isinstance(override, dict):
            values = _deep_merge(values, override)

    if schema_json.exists():
        schema = json.loads(schema_json.read_text(encoding="utf-8"))
        for req_key in schema.get("required", []):
            if req_key not in values or values[req_key] is None:
                sev = "ERROR" if env_values else "WARN"
                findings.append(Finding("HLM004", sev, "values.schema.json", f"Required schema key '{req_key}' missing from {'merged' if env_values else 'default'} values."))

    templates_dir = chart_dir / "templates"
    referenced_keys: Set[str] = set()
    if templates_dir.exists():
        for tpl in sorted(templates_dir.rglob("*")):
            if not tpl.is_file() or tpl.suffix.lower() not in {".yaml", ".yml", ".tpl"}:
                continue
            rel_name = tpl.relative_to(templates_dir).as_posix()
            clean = _strip_tpl_comments(tpl.read_text(encoding="utf-8"))
            for m in re.finditer(r"\.Values\.([A-Za-z0-9_.-]+)", clean):
                referenced_keys.add(m.group(1))
            if tpl.suffix.lower() == ".tpl":
                continue
            for doc in re.split(r"(?m)^---\s*$", clean):
                for api, repl in DEPRECATED_APIS.items():
                    if re.search(rf"apiVersion:\s*{re.escape(api)}\b", doc):
                        findings.append(Finding("HLM005", "ERROR", rel_name, f"Deprecated apiVersion '{api}'; migrate to '{repl}'."))
                if re.search(r"kind:\s*(Deployment|StatefulSet|DaemonSet)\b", doc) and "resources:" not in doc:
                    findings.append(Finding("HLM006", "WARN", rel_name, "Workload template does not define container 'resources:' limits/requests."))

    flat_vals = _flatten_keys(values)
    for ref in sorted(referenced_keys):
        if ref not in flat_vals:
            findings.append(Finding("HLM007", "ERROR", "templates", f"Template references '.Values.{ref}' which is absent from values.yaml."))
    top_refs = {r.split(".")[0] for r in referenced_keys}
    for top_k in sorted(values.keys()):
        if top_k not in top_refs:
            findings.append(Finding("HLM008", "WARN", "values.yaml", f"Top-level key '{top_k}' in values.yaml is unreferenced by any template."))

    return findings


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Helm Chart & values drift auditor")
    ap.add_argument("chart_dir")
    ap.add_argument("-f", "--values", dest="env_values", default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_chart(pathlib.Path(args.chart_dir), pathlib.Path(args.env_values) if args.env_values else None)
    if args.json:
        print(json.dumps([asdict(x) for x in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} {f.location}: {f.message}")
    return 1 if any(f.severity == "ERROR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
