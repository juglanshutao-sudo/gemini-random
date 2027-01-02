"""HashiCorp Vault server.hcl & JSON Config Security Auditor (V2 multi-block + JSON parser)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def strip_hcl_comments(text: str) -> str:
    """Single-pass quote-aware stripper for /*...*/, //, and # comments."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            i = n if nl == -1 else nl
        elif ch == "#":
            nl = text.find("\n", i + 1)
            i = n if nl == -1 else nl
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _extract_hcl_blocks(clean: str, block_type: str) -> list[tuple[str, str]]:
    """Extract all `block_type "label" { ... }` bodies using quote-aware brace counting."""
    blocks: list[tuple[str, str]] = []
    pat = re.compile(rf'\b{block_type}\s+"([^"]+)"\s*\{{')
    pos = 0
    while True:
        m = pat.search(clean, pos)
        if not m:
            break
        label = m.group(1)
        start = m.end()
        depth = 1
        i = start
        in_str = False
        while i < len(clean) and depth > 0:
            ch = clean[i]
            if in_str:
                if ch == "\\" and i + 1 < len(clean):
                    i += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            i += 1
        blocks.append((label, clean[start : i - 1]))
        pos = i
    return blocks


def _is_truthy(val: object) -> bool:
    return val is True or val == 1 or str(val).strip().strip('"').lower() in ("true", "1")


def _audit_listener_dict(idx: int, cfg: dict[str, object], ui_enabled: bool, add) -> None:
    label = f"listener[{idx}]"
    tls_off = _is_truthy(cfg.get("tls_disable", False))
    if tls_off:
        add("VLT001", "CRITICAL", f"{label}: tls_disable is enabled; Vault listener serves plaintext HTTP", label)
    else:
        min_ver = str(cfg.get("tls_min_version", "")).strip().strip('"').lower()
        if min_ver in ("tls10", "tls11", "ssl30"):
            add("VLT002", "HIGH", f"{label}: weak tls_min_version '{min_ver}'; require tls12 or tls13", label)
        if not str(cfg.get("tls_cert_file", "")).strip().strip('"'):
            add("VLT006", "HIGH", f"{label}: TLS enabled without tls_cert_file", label)
        if not str(cfg.get("tls_key_file", "")).strip().strip('"'):
            add("VLT006", "HIGH", f"{label}: TLS enabled without tls_key_file", label)

    addr = str(cfg.get("address", "")).strip().strip('"')
    if ui_enabled and (addr.startswith("0.0.0.0:") or addr.startswith("[::]:")):
        add("VLT007", "MEDIUM", f"{label}: ui=true exposed on wildcard listener address '{addr}'", label)

    caddr = str(cfg.get("cluster_address", "")).strip().strip('"')
    if caddr.startswith("0.0.0.0:") or caddr.startswith("[::]:"):
        add("VLT008", "MEDIUM", f"{label}: cluster_address '{caddr}' binds wildcard interface", label)


def _audit_json_vault(data: dict, add) -> None:
    ui_on = _is_truthy(data.get("ui", False))
    if _is_truthy(data.get("disable_mlock", False)):
        add("VLT003", "HIGH", "disable_mlock=true allows secret memory pages to swap to disk", "disable_mlock")
    if _is_truthy(data.get("raw_storage_endpoint", False)):
        add("VLT004", "CRITICAL", "raw_storage_endpoint=true exposes direct sys/raw encrypted storage API", "raw_storage_endpoint")

    storage = data.get("storage", {})
    if isinstance(storage, dict):
        for st in storage:
            if st.lower() in ("inmem", "file"):
                add("VLT005", "HIGH", f'Non-HA storage backend "{st}" unsuitable for production', "storage")
    elif isinstance(storage, list):
        for item in storage:
            if isinstance(item, dict):
                for st in item:
                    if st.lower() in ("inmem", "file"):
                        add("VLT005", "HIGH", f'Non-HA storage backend "{st}" unsuitable for production', "storage")

    listeners = data.get("listener", [])
    if isinstance(listeners, dict):
        listeners = [listeners]
    idx = 0
    for entry in listeners:
        if isinstance(entry, dict):
            for _, lcfg in entry.items():
                if isinstance(lcfg, dict):
                    _audit_listener_dict(idx, lcfg, ui_on, add)
                    idx += 1


def audit_vault_hcl(text: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str, key: str = "") -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
            if isinstance(data, dict):
                _audit_json_vault(data, add)
                return findings
        except json.JSONDecodeError:
            pass

    clean = strip_hcl_comments(text)
    ui_on = bool(re.search(r'\bui\s*=\s*(true|"true"|1)\b', clean, re.I))

    if re.search(r'\bdisable_mlock\s*=\s*(true|"true"|1)\b', clean, re.I):
        add("VLT003", "HIGH", "disable_mlock = true allows secret memory pages to swap to disk", "disable_mlock")
    if re.search(r'\braw_storage_endpoint\s*=\s*(true|"true"|1)\b', clean, re.I):
        add("VLT004", "CRITICAL", "raw_storage_endpoint = true exposes direct sys/raw encrypted storage API", "raw_storage_endpoint")

    for st_type, _ in _extract_hcl_blocks(clean, "storage") + _extract_hcl_blocks(clean, "ha_storage"):
        if st_type.lower() in ("inmem", "file"):
            add("VLT005", "HIGH", f'Non-HA storage backend "{st_type}" unsuitable for production; use raft/consul', "storage")

    for idx, (_, body) in enumerate(_extract_hcl_blocks(clean, "listener")):
        kv: dict[str, object] = {}
        for m in re.finditer(r'\b([a-zA-Z0-9_]+)\s*=\s*("[^"]*"|\S+)', body):
            kv[m.group(1)] = m.group(2).strip('"')
        _audit_listener_dict(idx, kv, ui_on, add)

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit HashiCorp Vault server.hcl or JSON config.")
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_vault_hcl(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
