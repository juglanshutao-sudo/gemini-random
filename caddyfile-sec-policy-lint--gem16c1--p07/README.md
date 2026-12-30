# Caddyfile 安全与 TLS 策略检查器 (`caddyfile-sec-policy-lint--gem16c1--p07`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P07` · **类别**：`C（工程效率与开发者工具）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`caddyfile_sec_lint.py`

## 简介

支持花括号块级作用域的 Caddyfile 离线安全检查器，覆盖 auto_https、admin 暴露、tls_insecure_skip_verify、明文 http:// 重定向、file_server browse、有效 HSTS 与 debug 模式。

## 真实需求证据

Caddy 以自动 HTTPS 著称，但在自托管与反向代理配置中误关 auto_https、暴露 2019 管理接口或开启 tls_insecure_skip_verify 频发，需要面向 Caddyfile 块语法的离线策略检查工具。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #2 指出多行 http:// 站点块内含 redir 仍被误报 CAD-004、HSTS max-age=0 被放行、单行块内 tls_insecure_skip_verify 漏报（MAJOR）。
- **V3 修复与复验**：新增引号感知注释剥离与花括号深度栈，正确识别多行 redir、要求 HSTS max-age > 0 并放宽行内 tls_insecure_skip_verify 检测，2/2 自测通过。

## 权威参照

- [Caddy Documentation — Caddyfile Concepts & Global Options](https://caddyserver.com/docs/caddyfile/concepts)
- [Caddy Documentation — Automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [MDN Web Docs — Strict-Transport-Security (HSTS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security)
