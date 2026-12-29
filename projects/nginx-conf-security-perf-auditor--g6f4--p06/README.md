# Nginx Config Security & Performance Static Auditor CLI

- **Batch**: `20261230-g6f4` | **Slot**: `P06` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/nginx_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
Static Nginx configuration AST auditor detecting alias path-traversal, add_header inheritance silently dropped in child blocks, SSRF proxy_pass variables, weak TLS, and unscoped server_tokens.

## Core Mechanism
Quote- and escape-aware tokenizer and nested block AST supporting inline/Allman styles, order-independent http->server->location->if add_header inheritance analysis, and scoped server_tokens checks.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies quoted alias traversal, inline/Allman block parsing, order-independent add_header drop detection inside location/if blocks, and scoped server_tokens.

## Verified Real-World Demand Evidence
- https://github.com/nextcloud/server/issues/37357
- https://github.com/shinagawa-web/twinx/issues/1930
- https://github.com/NixOS/nixpkgs/issues/86025

## Verified References
- https://github.com/yandex/gixy
- https://github.com/MegaManSec/Gixy-Next
- https://github.com/stark0de/nginxpwner
- https://github.com/nginxinc/crossplane
