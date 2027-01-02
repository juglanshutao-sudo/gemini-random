#!/usr/bin/env python3
"""Offline security auditor for vLLM OpenAI-compatible inference server CLI, YAML, and .env configs."""
from __future__ import annotations
import argparse, json, re, shlex
from pathlib import Path, PurePosixPath
from typing import Any
import yaml

WEAK_KEYS = {"token-abc123", "changeme", "secret", "test", "password", "123456", "dummy", "vllm", "none", "null"}
BROAD_MEDIA_ROOTS = ("/etc", "/home", "/root", "/var", "/tmp", "/usr", "/proc", "/sys")
BOOL_CLI_FLAGS = {
    "trust_remote_code",
    "disable_log_requests",
    "disable_log_stats",
    "enable_auto_tool_choice",
    "enable_lora",
    "enable_prefix_caching",
    "enforce_eager",
    "disable_custom_all_reduce",
    "allow_credentials",
}

def parse_env(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        m_dq = re.match(r'^"((?:\\.|[^"\\])*)"(?:\s+#.*)?$', v)
        m_sq = re.match(r"^'([^']*)'(?:\s+#.*)?$", v)
        if m_dq:
            v = m_dq.group(1)
        elif m_sq:
            v = m_sq.group(1)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out[k] = v
    return out

def parse_cli(cmd: str) -> dict[str, Any]:
    try:
        tokens = shlex.split(cmd)
    except ValueError:
        tokens = cmd.split()
    cfg: dict[str, Any] = {}
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.startswith("--"):
            key_raw = tok[2:]
            if "=" in key_raw:
                k, v = key_raw.split("=", 1)
                cfg[k.replace("-", "_")] = v
            else:
                k = key_raw.replace("-", "_")
                if k in BOOL_CLI_FLAGS:
                    if i + 1 < len(tokens) and tokens[i + 1].lower() in {"true", "false", "1", "0", "yes", "no"}:
                        cfg[k] = tokens[i + 1]
                        i += 1
                    else:
                        cfg[k] = True
                elif i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                    cfg[k] = tokens[i + 1]
                    i += 1
                else:
                    cfg[k] = True
        i += 1
    return cfg

def normalize_cfg(cli_text: str = "", yaml_text: str = "", env_text: str = "") -> tuple[dict[str, Any], dict[str, str]]:
    cfg: dict[str, Any] = {}
    if yaml_text.strip():
        loaded = yaml.safe_load(yaml_text)
        if isinstance(loaded, dict):
            for k, v in loaded.items():
                cfg[str(k).replace("-", "_")] = v
    if cli_text.strip():
        cfg.update(parse_cli(cli_text))
    env = parse_env(env_text) if env_text.strip() else {}
    return cfg, env

def _truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "on"}

def _is_broad_media_path(media_path: str) -> bool:
    if ".." in media_path.split("/"):
        return True
    p = PurePosixPath(media_path)
    p_str = str(p)
    if p_str == "/":
        return True
    for root in BROAD_MEDIA_ROOTS:
        if p_str == root or p_str.startswith(root + "/"):
            return True
    return False

def _has_wildcard_origin(origins: Any) -> bool:
    if origins is None:
        return False
    if isinstance(origins, list):
        return any(str(x).strip() == "*" for x in origins)
    s = str(origins).strip()
    if not s:
        return False
    try:
        parsed = json.loads(s)
        if isinstance(parsed, list):
            return any(str(x).strip() == "*" for x in parsed)
    except Exception:
        pass
    parts = [p.strip().strip("'\"") for p in re.split(r"[,\s]+", s) if p.strip()]
    return "*" in parts

def audit_vllm(cli_text: str = "", yaml_text: str = "", env_text: str = "") -> dict[str, Any]:
    cfg, env = normalize_cfg(cli_text, yaml_text, env_text)
    findings: list[dict[str, str]] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({
            "rule_id": rule_id, "severity": severity,
            "title": title, "detail": detail, "remediation": remediation,
        })

    api_key = str(cfg.get("api_key") or env.get("VLLM_API_KEY") or "").strip()
    host = str(cfg.get("host") or "0.0.0.0").strip()
    public_bind = host in {"0.0.0.0", "::", "*", ""}
    has_tls = bool(cfg.get("ssl_keyfile") and cfg.get("ssl_certfile"))

    if not api_key:
        add("VLLM-001", "HIGH", "Missing API key authentication",
            "Neither --api-key nor VLLM_API_KEY is configured; inference endpoints are unauthenticated.",
            "Set a high-entropy VLLM_API_KEY (>= 32 chars) via secret manager and avoid CLI exposure.")
    elif len(api_key) < 24 or api_key.lower() in WEAK_KEYS:
        add("VLLM-001", "HIGH", "Weak or placeholder API key",
            f"Configured API key length={len(api_key)} is too short or matches a known placeholder.",
            "Rotate to a random >= 32-char secret injected via environment/secret store.")

    if public_bind and not has_tls:
        add("VLLM-002", "HIGH", "Public bind without TLS encryption",
            f"Server binds to {host!r} without --ssl-keyfile and --ssl-certfile.",
            "Bind to 127.0.0.1 behind a TLS-terminating reverse proxy or configure both SSL key and cert.")

    if _truthy(cfg.get("trust_remote_code", False)):
        add("VLLM-003", "CRITICAL", "trust_remote_code enabled (arbitrary code execution risk)",
            "--trust-remote-code executes unverified Python modules from model repositories.",
            "Disable --trust-remote-code or pin audited commits in an isolated air-gapped registry.")

    media_path = str(cfg.get("allowed_local_media_path") or "").strip()
    if media_path and _is_broad_media_path(media_path):
        add("VLLM-004", "HIGH", "Overly broad allowed_local_media_path",
            f"allowed_local_media_path={media_path!r} exposes sensitive host filesystem paths.",
            "Restrict allowed_local_media_path to a dedicated read-only staging directory.")

    origins = cfg.get("allowed_origins")
    if _has_wildcard_origin(origins):
        add("VLLM-005", "HIGH", "Wildcard CORS allowed_origins",
            f"allowed_origins={origins!r} permits cross-origin requests from any website.",
            "Specify explicit trusted origin URLs instead of '*'.")

    if _truthy(env.get("VLLM_ALLOW_RUNTIME_LORA_UPDATING", False)):
        add("VLLM-006", "HIGH", "Runtime LoRA updating enabled",
            "VLLM_ALLOW_RUNTIME_LORA_UPDATING=true lets callers dynamically load filesystem weights.",
            "Disable VLLM_ALLOW_RUNTIME_LORA_UPDATING in production environments.")

    if cfg.get("max_model_len") is None and cfg.get("max_num_seqs") is None:
        add("VLLM-007", "MEDIUM", "Unbounded sequence/context resource limits",
            "Neither --max-model-len nor --max-num-seqs is explicitly bounded (KV-cache DoS risk).",
            "Configure explicit --max-model-len and --max-num-seqs matching GPU VRAM budget.")

    hf_token = env.get("HF_TOKEN") or env.get("HUGGING_FACE_HUB_TOKEN") or ""
    if hf_token.startswith("hf_") and len(hf_token) >= 16:
        add("VLLM-008", "HIGH", "Hardcoded HuggingFace token in config/.env",
            "Plaintext hf_*** token detected in environment file.",
            "Inject HF_TOKEN at runtime via Kubernetes Secrets / Vault rather than committing to files.")

    sev_weight = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}
    score = max(0, 100 - sum(sev_weight.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def _self_test() -> None:
    insecure_cli = (
        "vllm serve --trust-remote-code meta-llama/Llama-3-8B --host 0.0.0.0 --port 8000 "
        "--api-key token-abc123 "
        "--allowed-local-media-path /etc/secret --allowed-origins https://a.com,*"
    )
    insecure_env = 'export VLLM_ALLOW_RUNTIME_LORA_UPDATING=true # bad\nHF_TOKEN="hf_1234567890abcdef#123456" # trailing\n'
    res_bad = audit_vllm(cli_text=insecure_cli, env_text=insecure_env)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"VLLM-001", "VLLM-002", "VLLM-003", "VLLM-004", "VLLM-005", "VLLM-006", "VLLM-007", "VLLM-008"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["score"] == 0

    parsed_env = parse_env('VLLM_API_KEY="abc#123_super_long_secret_key_0001" # inline comment\n')
    assert parsed_env["VLLM_API_KEY"] == "abc#123_super_long_secret_key_0001"

    secure_yaml = """
host: 127.0.0.1
port: 8000
ssl-keyfile: /run/secrets/tls.key
ssl-certfile: /run/secrets/tls.crt
trust-remote-code: false
allowed-local-media-path: /srv/vllm/media
allowed-origins:
  - https://app.internal.example
max-model-len: 8192
max-num-seqs: 64
"""
    secure_env = 'VLLM_API_KEY="s3cur3_r4nd0m_k3y_9f8e7d6c5b4a3210abcdef" # comment\nVLLM_ALLOW_RUNTIME_LORA_UPDATING=false\n'
    res_ok = audit_vllm(yaml_text=secure_yaml, env_text=secure_env)
    assert res_ok["findings_count"] == 0 and res_ok["score"] == 100, f"Unexpected findings: {res_ok}"
    print(f"P05 VLLM AUDITOR SELF-TEST PASS (insecure={len(ids_bad)} rules, secure_score={res_ok['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="vLLM Security Config Auditor")
    ap.add_argument("--cli", default="", help="vLLM CLI command string")
    ap.add_argument("--yaml", dest="yaml_path", help="Path to vLLM YAML config")
    ap.add_argument("--env", dest="env_path", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or (not args.cli and not args.yaml_path and not args.env_path):
        _self_test()
    else:
        yt = Path(args.yaml_path).read_text(encoding="utf-8") if args.yaml_path else ""
        et = Path(args.env_path).read_text(encoding="utf-8") if args.env_path else ""
        print(json.dumps(audit_vllm(args.cli, yt, et), indent=2, ensure_ascii=False))
