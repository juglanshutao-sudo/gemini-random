"""Offline .gitlab-ci.yml supply-chain, secret leakage & runner security auditor."""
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
    """YAML SafeLoader supporting GitLab !reference tags without crashing (Checkov#6711)."""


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


def _flatten_scripts(script_val) -> list[str]:
    out: list[str] = []
    if isinstance(script_val, str):
        out.append(script_val)
    elif isinstance(script_val, list):
        for item in script_val:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, list):
                out.extend(_flatten_scripts(item))
    return out


def _check_image(img_val, job: str, findings: list[Finding]) -> None:
    name = img_val.get("name", "") if isinstance(img_val, dict) else (img_val if isinstance(img_val, str) else "")
    if not name or name.startswith("$"):
        return
    if "@sha256:" in name:
        return
    if name.endswith(":latest") or ":" not in name.split("/")[-1]:
        findings.append(Finding("GLC001", "HIGH", job, f"Unpinned container image '{name}'; pin to immutable @sha256 digest."))
    else:
        findings.append(Finding("GLC002", "LOW", job, f"Mutable tag on image '{name}'; prefer @sha256 digest pinning for supply-chain integrity."))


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

    # Check top-level includes
    includes = doc.get("include")
    inc_list = includes if isinstance(includes, list) else ([includes] if includes else [])
    for inc in inc_list:
        if isinstance(inc, str) and inc.startswith("http://"):
            findings.append(Finding("GLC003", "CRITICAL", "include", f"Insecure HTTP remote include '{inc}'."))
        elif isinstance(inc, dict):
            if "remote" in inc and isinstance(inc["remote"], str):
                if inc["remote"].startswith("http://"):
                    findings.append(Finding("GLC003", "CRITICAL", "include", f"Insecure HTTP remote include '{inc['remote']}'."))
                elif not inc.get("integrity"):
                    findings.append(Finding("GLC004", "MEDIUM", "include", f"Remote include '{inc['remote']}' lacks integrity verification / immutable commit ref."))
            if "project" in inc and (not inc.get("ref") or str(inc.get("ref")) in ("main", "master", "HEAD")):
                findings.append(Finding("GLC004", "HIGH", "include", f"Project include '{inc['project']}' uses mutable ref '{inc.get('ref', 'default')}'; pin to a commit SHA."))

    # Check global variables
    for k, v in (doc.get("variables") or {}).items() if isinstance(doc.get("variables"), dict) else []:
        val = str(v.get("value", "")) if isinstance(v, dict) else str(v)
        if SECRET_ENV_RE.search(str(k)) and val and not val.startswith("$") and len(val) >= 8:
            findings.append(Finding("GLC005", "CRITICAL", "variables", f"Potential hardcoded secret in global variable '{k}'."))
        elif HARDCODED_SECRET_VAL_RE.match(val):
            findings.append(Finding("GLC005", "CRITICAL", "variables", f"High-confidence hardcoded token pattern in variable '{k}'."))

    if "image" in doc:
        _check_image(doc["image"], "global", findings)

    jobs_count = 0
    for key, val in doc.items():
        if key in RESERVED_TOP_KEYS or key.startswith(".") or not isinstance(val, dict):
            continue
        jobs_count += 1
        if "image" in val:
            _check_image(val["image"], key, findings)

        # Services (e.g. docker:dind TLS disabled)
        svcs = val.get("services") or []
        if isinstance(svcs, list):
            for s in svcs:
                sname = s.get("name", "") if isinstance(s, dict) else str(s)
                if "dind" in sname.lower():
                    jvars = val.get("variables") if isinstance(val.get("variables"), dict) else {}
                    gvars = doc.get("variables") if isinstance(doc.get("variables"), dict) else {}
                    tls_dir = jvars.get("DOCKER_TLS_CERTDIR", gvars.get("DOCKER_TLS_CERTDIR"))
                    if tls_dir == "":
                        findings.append(Finding("GLC006", "HIGH", key, "docker:dind service runs with DOCKER_TLS_CERTDIR='' (TLS disabled)."))
                    findings.append(Finding("GLC007", "LOW", key, "docker:dind requires privileged runner config.toml (verify runner isolation per aws-samples#25)."))

        # Script injection & secret logging
        scripts = _flatten_scripts(val.get("before_script")) + _flatten_scripts(val.get("script")) + _flatten_scripts(val.get("after_script"))
        for cmd in scripts:
            if re.search(r"(curl|wget)[^|\n]+\|\s*(sh|bash|zsh)", cmd):
                findings.append(Finding("GLC008", "CRITICAL", key, "Piping remote download directly into shell (curl|sh)."))
            if re.search(r"\b(env|printenv)\b", cmd) or re.search(r"echo\s+.*\$([A-Z0-9_]*(TOKEN|SECRET|PASSWORD|KEY)[A-Z0-9_]*)", cmd):
                findings.append(Finding("GLC009", "HIGH", key, "Script may print secrets/environment variables to job logs."))
            if any(f"${v}" in cmd or f"${{{v}}}" in cmd for v in UNTRUSTED_CI_VARS):
                if re.search(r"\b(eval|sh\s+-c|bash\s+-c|python[3]?\s+-c)\b", cmd):
                    findings.append(Finding("GLC010", "CRITICAL", key, "Untrusted GitLab CI variable interpolated into shell/eval command (script injection)."))

        # Security job allow_failure
        if any(tok in key.lower() for tok in ("sast", "secret", "scan", "security", "audit", "trivy", "gitleaks")):
            if val.get("allow_failure") is True:
                findings.append(Finding("GLC011", "HIGH", key, "Security scanning job sets 'allow_failure: true', allowing vulnerable merges."))

        # Exposed dotenv / .env artifacts
        artifacts = val.get("artifacts")
        if isinstance(artifacts, dict):
            paths = artifacts.get("paths") or []
            if isinstance(paths, list) and any(".env" in str(p) or "id_rsa" in str(p) for p in paths):
                findings.append(Finding("GLC012", "HIGH", key, "Job artifacts expose sensitive file pattern (.env / private key)."))

    return {
        "file": filename,
        "jobs_analyzed": jobs_count,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GitLab CI Pipeline Security Auditor")
    ap.add_argument("config", help="Path to .gitlab-ci.yml")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as f:
        res = audit_gitlab_ci(f.read(), filename=args.config)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"GitLab CI Audit: {res['file']} ({res['jobs_analyzed']} jobs, {res['finding_count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']:8s}] {item['rule_id']} [{item['job']}]: {item['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
