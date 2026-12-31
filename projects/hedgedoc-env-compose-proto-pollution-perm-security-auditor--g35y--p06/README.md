# HedgeDoc 自托管部署离线安全审计器 (CVE-2026-102927 / CVE-2026-134794)

- **批次 / 槽位**: `20261231-g35y` / `P06`
- **类别**: `Category C` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/cli.py`

## 项目简介
针对 HedgeDoc 协作笔记服务（CVE-2026-102927 WebSocket 权限校验 < 1.11.1 与 CVE-2026-134794 原型链污染 < 1.12.1），离线审计 Compose/Env 配置中的版本漏洞、弱会话密钥、匿名写作与非 HTTPS 暴露。

## 核心机制与 V2 整改亮点
V2 补全浮动镜像标签（:latest/:edge/无标签）告警、Compose 长语法端口解析、修复 semver 预发布后缀误判并扩展红队测试用例。

## 关键实测指标
Vulnerable sample: 6 findings (CVE-2026-102927, CVE-2026-134794, weak CMD_SESSION_SECRET, anonymous write, HTTP); Hardened sample: 0 findings.

## 真实需求与漏洞证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-102927
- https://github.com/advisories/GHSA-3fw4-j296-8xff

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m src.cli samples/vulnerable --fail-on high
```

## 参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-102927
- https://github.com/advisories/GHSA-3fw4-j296-8xff
- https://github.com/hedgedoc/hedgedoc

**差距分析**：将 HedgeDoc 双 2026 高危 CVE 版本基线与 CMD_SESSION_SECRET、CMD_ALLOW_ANONYMOUS、CMD_PROTOCOL_USESSL 等专属安全开关统一纳入离线 SARIF 流水线。
