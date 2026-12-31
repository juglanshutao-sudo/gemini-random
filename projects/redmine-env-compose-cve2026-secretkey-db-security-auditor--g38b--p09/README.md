# Redmine 部署配置离线安全审计器 (2026-12 安全通告 / CVE-2026-143972 / Secret Key Base)

- **批次 / 槽位**: `20261231-g38b` / `P09`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 简介
面向自托管 Redmine Docker Compose 与 .env 的离线安全审计器，核验 2026 年 12 月 14 项安全修复基线（7.0.4 / 6.1.7 / 6.0.13，含 CVE-2026-143972 与高危 #44732/#44737）、REDMINE_SECRET_KEY_BASE、数据库口令与端口暴露，支持 SARIF 2.1.0。

## 核心机制与 V2 整改实测
V2 消除 prom/redmine-exporter 等监控旁路容器误报与 SQLite 部署下的 REDM-004 误报，扩展 -snapshot 预发布版本识别，并支持 REDMINE_SECRET_KEY_BASE_FILE / REDMINE_DB_PASSWORD_FILE。

## 参照项目与差距分析
- https://github.com/redmine/redmine
- https://www.issoh.co.jp/tech/details/21079/
- https://nvd.nist.gov/vuln/detail/CVE-2026-12805

**差距分析**: Redmine 官方安全通告涵盖多分支版本线但无自动化 Compose/.env 核验工具；本审计器统一校验 7.0/6.1/6.0 三条维护线与密钥配置。

## 真实需求证据
- https://www.issoh.co.jp/tech/details/21079/
- https://nvd.nist.gov/vuln/detail/CVE-2026-12805

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **视觉检查**: `not_applicable_cli_tool`
- **结论**: R4 发现 prom/redmine-exporter 触发误报、SQLite 模式误报 REDM-004、-snapshot 预发布版本漏报及 *_FILE 未支持。V2 全部修复并通过红队单测与 SARIF 复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
