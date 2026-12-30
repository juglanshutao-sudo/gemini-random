# HAProxy 配置安全基线审计器 (`haproxy-cfg-sec-auditor--gem16c1--p05`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P05` · **类别**：`C（工程效率与开发者工具）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`haproxy_sec_audit.py`

## 简介

零依赖 Python CLI，面向 haproxy.cfg 检测 7 项安全加固规则（弱 TLS、无鉴权 stats、缺失 chroot/user、明文 HTTP、缺失超时、verify none、宽松 socket 权限）。

## 真实需求证据

云原生网关与负载均衡运维中 HAProxy 配置常因缺少 ssl-min-ver、未鉴权 stats 页面或 verify none 导致安全审计不通过（参考 OWASP TLS Cheat Sheet 与 CIS 基准），需要零依赖离线 CLI 在 CI 阶段快速拦截 7 类高危配置。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #2 指出 `#` 截断会破坏含 `#` 的 stats auth 密码、缺少 defaults 继承、漏报 default-server verify none 与 644/755 socket 权限（MAJOR）。
- **V3 修复与复验**：实现引号/转义感知注释剥离、defaults 段继承、default-server 与宽松权限掩码检测，2/2 自测含回归用例通过。

## 权威参照

- [HAProxy 3.0 Configuration Manual](https://docs.haproxy.org/3.0/configuration.html)
- [Mozilla SSL Configuration Generator (HAProxy)](https://ssl-config.mozilla.org/)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
