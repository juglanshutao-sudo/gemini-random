# Vite Config & Bundle Security Auditor CLI

- **批次 / 槽位**: `20261230-g9k4` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/vite_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline vite.config.{js,ts,mjs} security auditor catching exposed dev servers, permissive fs.allow, empty envPrefix leaks, process.env dumps, inline sourcemaps, wildcard CORS, and insecure proxy TLS.

## 核心机制

Regex-literal-aware JS comment stripper, multiline envPrefix array inspection, JSON.stringify(process.env) and spread leak detection, sourcemap inline/true checks, cors origin '*', fs.allow ['/'], and proxy.secure: false checks.

## V2–V3 实测结果与验收结论

All V2 Vite config security audit tests pass with regex-literal-safe comment stripping and multiline envPrefix/CORS/proxy/fs.allow checks.

## V2 独立对抗评审整改摘要

- Built regex-literal-aware strip_js_comments and multiline envPrefix array parsing.
- Added JSON.stringify(process.env)/spread, sourcemap:'inline', cors:{origin:'*'}, fs.allow:['/'], and proxy.secure:false detection.

## 真实需求证据

- https://github.com/vitejs/vite/issues/20416
- https://github.com/vitejs/vite/issues/19345
- https://github.com/vitejs/vite/issues/16686
- https://github.com/vitejs/vite/issues/15945

## 参考项目与文献

- https://github.com/vitejs/vite
- https://github.com/vitejs/vite/blob/main/docs/config/server-options.md
- https://github.com/vitejs/vite/security/advisories/GHSA-vg6x-rcgg-rjx6
- https://safeguard.sh/resources/blog/vite-dev-server-host-and-allowedhosts-is-it-safe-to-expose
