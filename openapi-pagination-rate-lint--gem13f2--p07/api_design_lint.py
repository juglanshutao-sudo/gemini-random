#!/usr/bin/env python3
"""Zero-dependency OpenAPI REST Pagination, Rate-Limit & Resilience Linter (P07).

Audits OpenAPI 3.x JSON specifications against production API governance rules:
collection pagination, 429 Too Many Requests + Retry-After, Idempotency-Key on POST,
RFC 9457 Problem Details error media types, and kebab-case URL paths.
V3: Resolves local #/components/... $ref pointers for parameters/responses/headers,
excludes common singleton GET endpoints (/health, /metrics, /me, /status, etc.) from
collection pagination false positives, enforces in=="header" on Idempotency-Key, and
reports all non-RFC-9457 error response codes without breaking after the first one.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PAGINATION_PARAMS = {"limit", "offset", "cursor", "page", "page_size", "page_token", "per_page", "next_token"}
SINGLETON_SEGMENTS = {
    "health", "healthz", "ready", "readyz", "live", "livez",
    "metrics", "status", "me", "profile", "version", "config", "info",
}


def resolve_ref(spec: dict, obj):
    """Resolve local JSON Pointer #/... references safely with cycle guard."""
    seen: set[str] = set()
    cur = obj
    while isinstance(cur, dict) and isinstance(cur.get("$ref"), str):
        ref = cur["$ref"]
        if not ref.startswith("#/") or ref in seen:
            break
        seen.add(ref)
        target = spec
        ok = True
        for part in ref[2:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(target, dict) and part in target:
                target = target[part]
            else:
                ok = False
                break
        if not ok:
            break
        cur = target
    return cur


def audit_openapi(spec: dict) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, path: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "path": path, "message": msg})

    paths = spec.get("paths") or {}
    for route, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        segs = [s for s in route.strip("/").split("/") if s]
        # API-001: Path segment naming (kebab-case outside {param})
        for seg in segs:
            if seg.startswith("{") and seg.endswith("}"):
                continue
            if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", seg):
                add("API-001", "LOW", route, f"Path segment '{seg}' violates lowercase kebab-case convention.")

        path_params = [resolve_ref(spec, p) for p in (methods.get("parameters") or [])]
        last_seg = segs[-1].lower() if segs else ""
        is_item = route.rstrip("/").endswith("}") or last_seg in SINGLETON_SEGMENTS

        for method, op in methods.items():
            ml = method.lower()
            if ml not in ("get", "post", "put", "patch", "delete") or not isinstance(op, dict):
                continue
            params = path_params + [resolve_ref(spec, p) for p in (op.get("parameters") or [])]
            valid_params = [p for p in params if isinstance(p, dict)]
            param_names = {str(p.get("name", "")).lower() for p in valid_params}
            header_param_names = {
                str(p.get("name", "")).lower()
                for p in valid_params
                if str(p.get("in", "")).lower() == "header"
            }
            responses = op.get("responses") or {}

            # API-002: Collection GET (non-item, non-singleton) must define pagination
            if ml == "get" and not is_item:
                if not (param_names & PAGINATION_PARAMS):
                    add("API-002", "HIGH", f"GET {route}", "Collection GET endpoint lacks pagination parameters (limit/cursor/page_token).")

            # API-003: Rate-limiting contract (429 Too Many Requests + Retry-After header)
            raw_r429 = responses.get("429") or responses.get(429)
            r429 = resolve_ref(spec, raw_r429) if raw_r429 is not None else None
            if not r429:
                add("API-003", "MEDIUM", f"{ml.upper()} {route}", "Missing 429 Too Many Requests response contract.")
            elif isinstance(r429, dict):
                hdrs = {k.lower() for k in (r429.get("headers") or {}).keys()}
                if "retry-after" not in hdrs:
                    add("API-003", "LOW", f"{ml.upper()} {route}", "429 response should declare a Retry-After header.")

            # API-004: POST mutation should support Idempotency-Key in header
            if ml == "post":
                if "idempotency-key" not in header_param_names:
                    add("API-004", "MEDIUM", f"POST {route}", "POST endpoint lacks Idempotency-Key header parameter (in: header) for safe retries.")

            # API-005: Report ALL error responses (4xx/5xx) missing RFC 9457 application/problem+json
            for code, raw_rdef in responses.items():
                rdef = resolve_ref(spec, raw_rdef)
                if str(code).startswith(("4", "5")) and isinstance(rdef, dict):
                    content = rdef.get("content") or {}
                    if content and "application/problem+json" not in content:
                        add("API-005", "LOW", f"{ml.upper()} {route} ({code})", "Error response does not use RFC 9457 application/problem+json.")

    return findings


def self_test() -> int:
    bad = {
        "openapi": "3.1.0",
        "paths": {
            "/userOrders": {
                "get": {
                    "responses": {
                        "200": {"description": "ok"},
                        "400": {"content": {"application/json": {}}},
                        "500": {"content": {"application/json": {}}},
                    }
                },
                "post": {
                    "parameters": [{"name": "Idempotency-Key", "in": "query"}],  # wrong 'in'
                    "responses": {"201": {"description": "created"}},
                },
            }
        },
    }
    f_bad = audit_openapi(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"API-001", "API-002", "API-003", "API-004", "API-005"}.issubset(rules), f"Missing rules: {rules}"
    api005_hits = [x for x in f_bad if x["rule"] == "API-005"]
    assert len(api005_hits) == 2, f"Expected 2 API-005 hits (400 & 500), got {api005_hits}"

    good = {
        "openapi": "3.1.0",
        "components": {
            "parameters": {
                "CursorParam": {"name": "cursor", "in": "query"},
                "IdemKey": {"name": "Idempotency-Key", "in": "header"},
            },
            "responses": {
                "TooMany": {
                    "description": "rate limited",
                    "headers": {"Retry-After": {}},
                    "content": {"application/problem+json": {}},
                }
            },
        },
        "paths": {
            "/health": {
                "get": {
                    "responses": {
                        "200": {"description": "ok"},
                        "429": {"$ref": "#/components/responses/TooMany"},
                    }
                }
            },
            "/user-orders": {
                "get": {
                    "parameters": [{"$ref": "#/components/parameters/CursorParam"}],
                    "responses": {
                        "200": {"description": "ok"},
                        "429": {"$ref": "#/components/responses/TooMany"},
                    },
                },
                "post": {
                    "parameters": [{"$ref": "#/components/parameters/IdemKey"}],
                    "responses": {
                        "201": {"description": "created"},
                        "429": {"$ref": "#/components/responses/TooMany"},
                    },
                },
            },
        },
    }
    f_good = audit_openapi(good)
    assert len(f_good) == 0, f"Expected 0 findings on $ref + /health spec, got {f_good}"
    print("api_design_lint self-test: 3/3 PASS ($ref resolution, singleton /health, header Idempotency-Key & multi-code API-005 verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenAPI REST Pagination, Rate-Limit & Resilience Linter")
    ap.add_argument("file", nargs="?", help="Path to OpenAPI JSON file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide an OpenAPI JSON path or --self-test")
    spec = json.loads(Path(args.file).read_text(encoding="utf-8"))
    res = audit_openapi(spec)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
