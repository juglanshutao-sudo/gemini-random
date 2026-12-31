# Trilium Notes config.ini / .env 零依赖安全配置审计器

- **项目编号**: `trilium-notes-env-sec-auditor--gem68q2--p06`（批次 `20261231-gem-68q2` · 槽位 `P06`）
- **类别**: C · 真实需求安全审计、协议调试与工程工具
- **入口文件**: `audit_trilium.py`
- **探索研发**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

面向 Trilium Notes 的零依赖 Python 安全审计 CLI，同时支持 INI（config.ini）与环境变量（.env）解析，覆盖无认证（TR-01）、全网卡明文监听（TR-02）、HTTPS 缺证书路径（TR-03）、通配反向代理信任（TR-04）、禁用备份（TR-05）、独立校验 ETAPI Token 与 Sync 密码强度（TR-06）及异常会话超时（TR-07）。

## 真实需求证据

个人知识库 Trilium Notes（含 TriliumNext）内置后端脚本执行与 ETAPI 接口，自托管部署中常见 noAuthentication=true、0.0.0.0 明文 HTTP 暴露、trustedReverseProxy=0.0.0.0/0 信任任意代理头、关闭自动备份及弱 ETAPI/Sync 密钥等高危配置，需要可集成进 CI 的离线审计工具。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 B 评 PASS WITH ISSUES：指出引号+行尾注释解析瑕疵；TR-06 通过 get_any 合并读取导致强 ETAPI Token 会掩盖弱 TRILIUM_SYNC_PASSWORD；self_test 未覆盖 TR-03 与 TR-06。
- **V3**: 修复引号感知解析器；TR-06 改为分别独立校验 TRILIUM_ETAPI_TOKEN 与 TRILIUM_SYNC_PASSWORD；在 self_test 中补齐 TR-03 与 TR-06 边缘用例并全部通过。

## 权威参考资料

- [Trilium Notes / TriliumNext Official Configuration & Server Installation Docs](https://github.com/TriliumNext/Notes)
- [Trilium Notes ETAPI Security & Authentication Documentation](https://triliumnext.github.io/Docs/Wiki/etapi.html)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
