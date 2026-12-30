# Next.js Config, Security Headers & Image CSP Auditor CLI

- **批次 / 槽位**: `20261230-g10p` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/nextjs_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline next.config.{js,mjs,ts} security auditor detecting missing enforcing CSP/HSTS headers, permissive image remotePatterns, dangerouslyAllowSVG without scoped CSP, and NEXT_PUBLIC_ secret leaks.

## 核心机制

Regex-literal-aware strip_js_comments, scoped images.contentSecurityPolicy block parsing, rejection of Content-Security-Policy-Report-Only and HSTS max-age=0, quoted keys/backtick hostname support, and case-insensitive NEXT_PUBLIC_ secret scanning.

## V2–V3 实测结果与验收结论

All V2 Next.js config security audit tests pass with zero false negatives on Report-Only CSP, HSTS max-age=0, backtick hostnames, and case-insensitive NEXT_PUBLIC_ secrets.

## V2 独立对抗评审整改摘要

- Built regex-literal-aware strip_js_comments and scoped images.contentSecurityPolicy block inspection.
- Rejected Report-Only CSP and HSTS max-age=0, supported quoted keys and backtick hostnames, and made NEXT_PUBLIC_ secret scans case-insensitive.

## 真实需求证据

- https://github.com/vercel/next.js/issues/100299
- https://github.com/vercel/next.js/issues/89894
- https://github.com/vercel/next.js/issues/83089
- https://github.com/vercel/next.js/issues/78815

## 参考项目与文献

- https://nextjs.org/docs/app/guides/content-security-policy
- https://nextjs.org/docs/pages/api-reference/config/next-config-js/headers
- https://nextjs.org/docs/app/api-reference/components/image
- https://nextjs.org/docs/app/guides/environment-variables
