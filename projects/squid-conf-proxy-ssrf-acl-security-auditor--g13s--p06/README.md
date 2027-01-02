# Squid 出口代理 SSRF 与 ACL 安全审计器

- **批次 / 槽位**: `20261230-g13s` / `P06`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

静态审计 Squid 代理配置（squid.conf）的 SSRF 防护与访问控制风险，精准检测宽松 `http_access allow all` 别名绕过、被注释或顺序错位的 `Safe_ports`/`SSL_ports` 规则、内网/IPv6 元数据段放行以及 `forwarded_for`/`via` 隐私头泄露。

## 核心机制

执行按行顺序（first-match-wins）的 `http_access` 规则流模拟，解析自定义 ACL 别名（如 `acl src_all src all`）、端口区间展开（`1-65535`）以及 IPv4/IPv6 私有与链路本地网段（如 `fe80::/10`、`fc00::/7`、`169.254.169.254`）拦截完整性。

## V2–V3 实测结果与验收结论

全部 V2 红队用例测试 PASS：成功捕获 `acl src_all src all` + `http_access allow src_all` 别名 SSRF、规则顺序倒置导致的 `deny !Safe_ports` 失效、端口区间包含高危端口（如 22/6379/3306）以及 IPv6 内网 SSRF 缺口，SARIF 2.1.0 与 `--fail-on` 校验通过。

## V2 独立对抗评审整改摘要

- 重构 `http_access` 审计为顺序感知（order-aware）规则求值，并追踪自定义 `src all` 别名，封堵 `src_all` 绕过。
- 实现 `Safe_ports`/`SSL_ports` 端口区间展开与高危端口检测，并加入 IPv6 私有/链路本地网段 SSRF 校验。
- 补齐 SARIF 2.1.0 输出、`--fail-on` 严重度门禁与命令行异常规范退出码（2）。

## 真实需求证据

- https://github.com/langgenius/dify/issues/25801
- https://github.com/github/gh-aw/issues/78
- https://github.com/langgenius/dify/issues/23264
- https://github.com/langgenius/dify/issues/19615
- https://github.com/opnsense/plugins/issues/3827

## 参考项目与文献

- https://www.squid-cache.org/Doc/config/http_access/
- https://www.squid-cache.org/Doc/config/forwarded_for/
- https://www.squid-cache.org/Doc/config/http_port/
- https://www.squid-cache.org/Doc/config/access_log/
