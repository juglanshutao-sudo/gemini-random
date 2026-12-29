"""Offline .gitlab-ci.yml supply-chain, secret leakage & runner security auditor (V2)."""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str
    job: str
    message: str


class _GitLabSafeLoader(yaml.SafeLoader):
    pass


def _reference_constructor(loader: yaml.Loader, node: yaml.Node):
    if isinstance(node, yaml.SequenceNode):
        return {"!reference": loader.construct_sequence(node)}
    return {"!reference": loader.construct_scalar(node)}


_GitLabSafeLoader.add_constructor("!reference", _reference_constructor)

RESERVED_TOP_KEYS = {
    "stages", "variables", "default", "include", "workflow", "image",
    "services", "before_script", "after_script", "cache", "pages", "spec",
}
UNTRUSTED_CI_VARS = (
    "CI_COMMIT_BRANCH", "CI_COMMIT_TITLE", "CI_COMMIT_MESSAGE",
    "CI_MERGE_REQUEST_TITLE", "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME",
    "CI_COMMIT_TAG", "CI_COMMIT_REF_NAME",
)
SECRET_ENV_RE = re.compile(r"(TOKEN|SECRET|PASSWORD|API_KEY|PRIVATE_KEY|AWS_SECRET)", re.IGNORECASE)
HARDCODED_SECRET_VAL_RE = re.compile(r"^(glpat-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,})$")
SHA_REF_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)


def _resolve_reference(doc: dict, ref_val, depth: int = 0) -> list[str]:
    if depth > 6 or not isinstance(ref_val, list) or len(ref_val) < 2:
        return []
    cur = doc
    for key in ref_val:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return []
    return _flatten_scripts(cur, doc, depth + 1)


def _flatten_scripts(script_val, doc: dict | None = None, depth: int = 0) -> list[str]:
    if depth > 6:
        return []
    out: list[str] = []
    if isinstance(script_val, str):
        out.append(script_val)
    elif isinstance(script_val, dict) and "!reference" in script_val and doc is not None:
        out.extend(_resolve_reference(doc, script_val["!reference"], depth + 1))
    elif isinstance(script_val, list):
        for item in script_val:
            out.extend(_flatten_scripts(item, doc, depth + 1))
    return out


def _resolve_extends(doc: dict, job_cfg: dict, visited: set[str] | None = None) -> dict:
    visited = set() if visited is None else set(visited)
    ext = job_cfg.get("extends")
    if not ext:
        return dict(job_cfg)
    parents = [ext] if isinstance(ext, str) else (ext if isinstance(ext, list) else [])
    merged: dict = {}
    for p in parents:
        if isinstance(p, str) and p not in visited and isinstance(doc.get(p), dict):
            visited.add(p)
            p_resolved = _resolve_extends(doc, doc[p], visited)
            merged.update(p_resolved)
    merged.update(job_cfg)
    return merged


def _check_image(img_val, job: str, findings: list[Finding]) -> None:
    raw = img_val.get("name", "") if isinstance(img_val, dict) else img_val
    if not isinstance(raw, str) or not raw or raw.startswith("$"):
        return
    if "@sha256:" in raw:
        return
    if raw.endswith(":latest") or ":" not in raw.split("/")[-1]:
        findings.append(Finding("GLC001", "HIGH", job, f"Unpinned container image '{raw}'."))
    else:
        findings.append(Finding("GLC002", "LOW", job, f"Mutable tag on image '{raw}'; prefer @sha256 digest."))


def _scan_variables(vars_dict, scope: str, findings: list[Finding]) -> None:
    if not isinstance(vars_dict, dict):
        return
    for k, v in vars_dict.items():
        val = str(v.get("value", "")) if isinstance(v, dict) else ("" if v is None else str(v))
        if SECRET_ENV_RE.search(str(k)) and val and not val.startswith("$") and len(val) >= 8:
            findings.append(Finding("GLC005", "CRITICAL", scope, f"Potential hardcoded secret in variable '{k}'."))
        elif HARDCODED_SECRET_VAL_RE.match(val):
            findings.append(Finding("GLC005", "CRITICAL", scope, f"Hardcoded token pattern in variable '{k}'."))


def _scan_scripts(scripts: list[str], scope: str, findings: list[Finding]) -> None:
    for cmd in scripts:
        if re.search(r"(curl|wget)[^|\n]+\|\s*(?:sudo\s+)?(?:/usr/bin/|/bin/)?(sh|bash|zsh)\b", cmd):
            findings.append(Finding("GLC008", "CRITICAL", scope, "Piping remote download directly into shell (curl|sh)."))
        # Standalone env/printenv invocation (avoids /usr/bin/env python3 and .env file FPs)
        if re.search(r"(?:^|[;&|]\s*)(?:env|printenv)\s*(?:$|[;&|])", cmd) or re.search(r"echo\s+.*\$([A-Z0-9_]*(TOKEN|SECRET|PASSWORD|KEY)[A-Z0-9_]*)", cmd):
            findings.append(Finding("GLC009", "HIGH", scope, "Script may print secrets/environment variables to job logs."))
        if any(f"${v}" in cmd or f"${{{v}}}" in cmd for v in UNTRUSTED_CI_VARS):
            if re.search(r"\b(eval|sh\s+-c|bash\s+-c|python[3]?\s+-c)\b", cmd):
                findings.append(Finding("GLC010", "CRITICAL", scope, "Untrusted GitLab CI variable interpolated into shell/eval command."))


def _extract_var(vars_dict, key: str):
    if not isinstance(vars_dict, dict) or key not in vars_dict:
        return None
    v = vars_dict[key]
    return v.get("value") if isinstance(v, dict) else v


def audit_gitlab_ci(text: str, filename: str = ".gitlab-ci.yml") -> dict:
    findings: list[Finding] = []
    try:
        doc = yaml.load(text, Loader=_GitLabSafeLoader)
    except yaml.YAMLError as exc:
        findings.append(Finding("GLC000", "CRITICAL", "file", f"Invalid YAML syntax: {exc}"))
        return {"file": filename, "jobs_analyzed": 0, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}
    if not isinstance(doc, dict):
        findings.append(Finding("GLC000", "CRITICAL", "file", "Top-level .gitlab-ci.yml must be a YAML mapping."))
        return {"file": filename, "jobs_analyzed": 0, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}

    # Includes
    includes = doc.get("include")
    for inc in (includes if isinstance(includes, list) else ([includes] if includes else [])):
        if isinstance(inc, str) and inc.lower().startswith("http://"):
            findings.append(Finding("GLC003", "CRITICAL", "include", f"Insecure HTTP remote include '{inc}'."))
        elif isinstance(inc, dict):
            rem = inc.get("remote")
            if isinstance(rem, str):
                if rem.lower().startswith("http://"):
                    findings.append(Finding("GLC003", "CRITICAL", "include", f"Insecure HTTP remote include '{rem}'."))
                elif not inc.get("integrity"):
                    findings.append(Finding("GLC004", "MEDIUM", "include", f"Remote include '{rem}' lacks integrity verification."))
            if "project" in inc:
                ref = str(inc.get("ref") or "")
                if not SHA_REF_RE.match(ref):
                    findings.append(Finding("GLC004", "HIGH", "include", f"Project include '{inc['project']}' uses mutable/non-SHA ref '{ref or 'default'}'."))

    _scan_variables(doc.get("variables"), "variables", findings)
    if "image" in doc:
        _check_image(doc["image"], "global", findings)
    _scan_scripts(_flatten_scripts(doc.get("before_script"), doc) + _flatten_scripts(doc.get("after_script"), doc), "global", findings)
    if isinstance(doc.get("default"), dict):
        d = doc["default"]
        if "image" in d:
            _check_image(d["image"], "default", findings)
        _scan_scripts(_flatten_scripts(d.get("before_script"), doc) + _flatten_scripts(d.get("after_script"), doc), "default", findings)

    jobs_count = 0
    for key, raw_val in doc.items():
        if key in RESERVED_TOP_KEYS or key.startswith(".") or not isinstance(raw_val, dict):
            continue
        jobs_count += 1
        val = _resolve_extends(doc, raw_val)
        if "image" in val:
            _check_image(val["image"], key, findings)
        _scan_variables(val.get("variables"), key, findings)

        svcs = val.get("services") or []
        if isinstance(svcs, list):
            for s in svcs:
                sname = s.get("name", "") if isinstance(s, dict) else s
                if isinstance(sname, str) and "dind" in sname.lower():
                    tls_dir = _extract_var(val.get("variables"), "DOCKER_TLS_CERTDIR")
                    if tls_dir is None:
                        tls_dir = _extract_var(doc.get("variables"), "DOCKER_TLS_CERTDIR")
                    if tls_dir == "":
                        findings.append(Finding("GLC006", "HIGH", key, "docker:dind runs with DOCKER_TLS_CERTDIR='' (TLS disabled)."))
                    findings.append(Finding("GLC007", "LOW", key, "docker:dind requires privileged runner config.toml."))

        scripts = (
            _flatten_scripts(val.get("before_script"), doc)
            + _flatten_scripts(val.get("script"), doc)
            + _flatten_scripts(val.get("after_script"), doc)
        )
        _scan_scripts(scripts, key, findings)

        if any(tok in key.lower() for tok in ("sast", "secret", "scan", "security", "audit", "trivy", "gitleaks")):
            if val.get("allow_failure") is True:
                findings.append(Finding("GLC011", "HIGH", key, "Security scanning job sets 'allow_failure: true'."))

        artifacts = val.get("artifacts")
        if isinstance(artifacts, dict):
            paths = artifacts.get("paths") or []
            if isinstance(paths, list) and any(".env" in str(p) or "id_rsa" in str(p) for p in paths):
                findings.append(Finding("GLC012", "HIGH", key, "Job artifacts expose sensitive file pattern."))

    return {"file": filename, "jobs_analyzed": jobs_count, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GitLab CI Pipeline Security Auditor")
    ap.add_argument("config")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as f:
        res = audit_gitlab_ci(f.read(), filename=args.config)
    print(json.dumps(res, indent=2) if args.json else f"GitLab CI Audit: {res['finding_count']} findings")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
