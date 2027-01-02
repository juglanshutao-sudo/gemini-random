# Memcached 启动参数与 Systemd 配置安全审计器

- **批次 / 槽位**: `20261230-g13s` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

审计 Memcached 启动命令行、`/etc/memcached.conf` 与 Systemd Service 单元文件的安全配置，精准捕获公网明文监听（含 `notls:` 前缀与 IPv6 `[::]`）、UDP 反射放大风险（`-U` 非零）、缺失 SASL/TLS、root 运行权限及 `ssl_verify_mode=0`。

## 核心机制

支持粘连短参数（`-U11211`、`--listen=...`）、IPv6 方括号地址解析、混合 `notls:` 监听器拆分以及 Systemd `User=` / `ExecStart=` 联合解析，输出文本、JSON 与 SARIF 2.1.0。

## V2–V3 实测结果与验收结论

全部 V2 红队用例测试 PASS：精准识别 `-l notls:0.0.0.0:11211` 与 IPv6 `[::]:11211` 暴露、放行安全回环 `[::1]:11211`、解析粘连/等号参数、捕获 Systemd `User=root` 及 `-o ssl_verify_mode=0`，SARIF 2.1.0 与 `--fail-on` 全部通过。

## V2 独立对抗评审整改摘要

- 增强 `-l` 监听器解析器，支持 `notls:` 前缀、IPv6 `[::]` 与 `[::1]` 区分，以及粘连短参数（如 `-U11211`）和 `--flag=val` 语法。
- 新增 Systemd `User=` 权限检查与 `-o ssl_verify_mode=0` 禁用客户端证书校验检测。
- 补齐 SARIF 2.1.0 报告、`--fail-on` 门禁与命令行异常退出码 2 处理。

## 真实需求证据

- https://github.com/memcached/memcached/issues/1384
- https://github.com/memcached/memcached/issues/1181
- https://github.com/bitnami/containers/issues/47418
- https://github.com/bitnami/containers/issues/24488

## 参考项目与文献

- https://github.com/memcached/memcached/wiki/ConfiguringServer
- https://github.com/memcached/memcached/wiki/SASLHowto
- https://github.com/memcached/memcached/wiki/ReleaseNotes1642
