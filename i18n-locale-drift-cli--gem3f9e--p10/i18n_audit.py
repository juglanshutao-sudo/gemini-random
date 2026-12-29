#!/usr/bin/env python3
"""JSON i18n / Translation Locale Drift & Placeholder Consistency Auditor CLI."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

SIMPLE_PH_RE = re.compile(
    r"""
    \{\{\s*[A-Za-z0-9_.-]+\s*\}\}                                             # Mustache {{name}}
    |\{[A-Za-z0-9_.-]+\}                                                      # Simple {count}
    |%(?:\d+\$|\([A-Za-z0-9_]+\))?[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?[diouxXeEfFgGcrsb]  # printf
    """,
    re.VERBOSE,
)
ICU_HEAD_RE = re.compile(r"\{\s*([A-Za-z0-9_.-]+)\s*,\s*(plural|select|selectordinal|number|date|time)\b")


def flatten_locale(obj: Any, prefix: str = "") -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)):
                out.update(flatten_locale(v, key))
            else:
                out[key] = v
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            key = f"{prefix}[{idx}]"
            if isinstance(item, (dict, list)):
                out.update(flatten_locale(item, key))
            else:
                out[key] = item
    return out


def extract_placeholders(val: str) -> Counter:
    """Extract Mustache, simple brace, extended printf (ignoring %%), and ICU MessageFormat placeholders with multiplicity."""
    cleaned = val.replace("%%", "")
    counts: Counter = Counter()
    for m in SIMPLE_PH_RE.finditer(cleaned):
        counts[re.sub(r"\s+", "", m.group(0))] += 1
    for m in ICU_HEAD_RE.finditer(cleaned):
        counts[f"icu:{m.group(1)}:{m.group(2)}"] += 1
    return counts


def audit_locales(base_obj: Dict[str, Any], target_obj: Dict[str, Any], locale_name: str = "target") -> List[Dict]:
    base_flat = flatten_locale(base_obj)
    tgt_flat = flatten_locale(target_obj)
    findings: List[Dict] = []

    for k, bval in base_flat.items():
        if k not in tgt_flat:
            findings.append({"rule": "I18N001", "severity": "HIGH", "locale": locale_name, "key": k, "message": f"Missing translation key '{k}'."})
            continue
        tval = tgt_flat[k]
        if type(bval) is not type(tval):
            findings.append({"rule": "I18N002", "severity": "HIGH", "locale": locale_name, "key": k, "message": f"Type mismatch for '{k}': base={type(bval).__name__}, target={type(tval).__name__}."})
            continue
        if isinstance(tval, str):
            if isinstance(bval, str) and bval.strip() and not tval.strip():
                findings.append({"rule": "I18N003", "severity": "MEDIUM", "locale": locale_name, "key": k, "message": f"Empty translation string for '{k}'."})
            b_ph = extract_placeholders(bval)
            t_ph = extract_placeholders(tval)
            if b_ph != t_ph:
                findings.append({"rule": "I18N004", "severity": "CRITICAL", "locale": locale_name, "key": k, "message": f"Placeholder mismatch for '{k}': expected {dict(sorted(b_ph.items()))}, got {dict(sorted(t_ph.items()))}."})

    for k in tgt_flat:
        if k not in base_flat:
            findings.append({"rule": "I18N005", "severity": "LOW", "locale": locale_name, "key": k, "message": f"Orphan extra key '{k}' not present in base locale."})

    return findings


def run_self_tests() -> int:
    en = {
        "nav": {"home": "Home", "greeting": "Hello, {{name}}! You have {count} alerts."},
        "err": {"timeout": "Timed out after %1$.2f%% (%ld ms)"},
        "icu": {"items": "{count, plural, one {# item} other {# items}}"},
        "dup": {"pair": "{x} and {x}"},
        "tips": ["Press {key} to save"],
    }
    ja_bad = {
        "nav": {"home": "", "greeting": "こんにちは、{{user}}！"},
        "err": {"timeout": "タイムアウトしました"},
        "icu": {"items": "アイテム"},
        "dup": {"pair": "{x} のみ"},
        "tips": ["保存します"],
        "extra": {"unused": "余分"},
    }
    f1 = audit_locales(en, ja_bad, "ja")
    rules = {x["rule"] for x in f1}
    ph_keys = {x["key"] for x in f1 if x["rule"] == "I18N004"}
    assert {"I18N003", "I18N004", "I18N005"}.issubset(rules), f"Missing: {rules}"
    assert {"nav.greeting", "err.timeout", "icu.items", "dup.pair", "tips[0]"}.issubset(ph_keys), f"Missed placeholders: {ph_keys}"

    ja_good = {
        "nav": {"home": "ホーム", "greeting": "こんにちは、{{ name }}！通知が {count} 件あります。"},
        "err": {"timeout": "%1$.2f%% (%ld ms) でタイムアウト"},
        "icu": {"items": "{count, plural, other {# 件のアイテム}}"},
        "dup": {"pair": "{x} と {x}"},
        "tips": ["{key} を押して保存"],
    }
    assert audit_locales(en, ja_good, "ja") == []
    print("i18n_audit self-test: 3/3 PASS (incl. V3 ICU, extended printf, arrays & duplicate placeholder regression)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit JSON i18n locale files against a base locale.")
    ap.add_argument("--base", help="Base locale JSON file (e.g. en.json)")
    ap.add_argument("targets", nargs="*", help="Target locale JSON files")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.base or not args.targets:
        ap.print_usage(sys.stderr)
        return 2
    base_obj = json.loads(Path(args.base).read_text(encoding="utf-8"))
    out = []
    for t in args.targets:
        tgt_obj = json.loads(Path(t).read_text(encoding="utf-8"))
        out.extend(audit_locales(base_obj, tgt_obj, Path(t).stem))
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        for x in out:
            print(f"[{x['severity']}] {x['rule']} ({x['locale']}) {x['key']}: {x['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
