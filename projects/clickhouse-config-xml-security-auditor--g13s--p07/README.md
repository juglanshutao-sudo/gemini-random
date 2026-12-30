# ClickHouse config.xml / users.xml 安全配置审计器

- **批次 / 槽位**: `20261230-g13s` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

针对 ClickHouse 服务端 `config.xml` 与 `users.xml` 的安全合规审计 CLI，识别公网通配监听（`0.0.0.0`/`::`）、明文端口与 TLS 混用、`default` 用户无密码或空哈希、`access_management` 提权以及高危读写配置，同时防御恶意 XML 实体注入。

## 核心机制

解析 XML 配置前强制拦截 `<!DOCTYPE`/`<!ENTITY` 防范 XXE/Billion-Laughs 攻击；联合核查 `http_port`/`https_port`、`tcp_port`/`tcp_port_secure`、`<password_sha256_hex/>` 空标签与 `<readonly>0</readonly>` 权限暴露，输出文本、JSON 与 SARIF 2.1.0。

## V2–V3 实测结果与验收结论

全部 V2 红队用例测试 PASS：正确捕获 `http_port` 与 `https_port` 同时开启时的明文暴露、拒绝含 DTD/XXE 载荷的恶意 XML、识别空 `<password_sha256_hex/>` 与 `<readonly>0</readonly>` 风险，SARIF 2.1.0 与 `--fail-on` 验证通过。

## V2 独立对抗评审整改摘要

- 新增解析前 XXE/DTD 拒绝保护，避免审计器自身在扫描恶意配置文件时受实体扩展攻击。
- 修复同时配置 `http_port` 与 `https_port` 时的漏报，并增加空 `<password_sha256_hex/>` 标签与 `readonly=0` 审计规则。
- 补齐 SARIF 2.1.0 输出、`--fail-on` 门禁以及缺失/非法 XML 文件的退出码 2 错误处理。

## 真实需求证据

- https://github.com/ClickHouse/ClickHouse/issues/84208
- https://github.com/ClickHouse/ClickHouse/issues/69836
- https://github.com/ClickHouse/ClickHouse/issues/56482
- https://github.com/ClickHouse/ClickHouse/issues/54111

## 参考项目与文献

- https://clickhouse.com/docs/concepts/features/security/access-rights
- https://clickhouse.com/docs/concepts/features/security/tls/configuring-tls
- https://clickhouse.com/docs/concepts/features/configuration/settings/settings-users
- https://clickhouse.com/docs/concepts/features/configuration/server-config/configuration-files
