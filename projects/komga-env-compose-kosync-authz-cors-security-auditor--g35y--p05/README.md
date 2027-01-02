# Komga 自托管部署离线安全审计器 (CVE-2026-151098 / CORS / Remember-Me)

- **批次 / 槽位**: `20261231-g35y` / `P05`
- **类别**: `Category C` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/cli.py`

## 项目简介
针对 Komga 漫画媒体服务器（CVE-2026-151098 KOReader Sync API 授权缺失 <= 1.30.3），离线静态审计 docker-compose.yml、.env 与 application.yml，输出文本/JSON/SARIF 2.1.0 报告与 CI 门禁退出码。

## 核心机制与 V2 整改亮点
V2 增强 KOMGA-005 弱密钥熵值与常见默认词检测、支持 YAML 列表形式 CORS 通配符解析、Docker Compose 长语法端口映射与浮动标签（:latest/无标签）识别。

## 关键实测指标
Vulnerable sample: 6 findings (CRITICAL/HIGH/MEDIUM), exit code 2 on --fail-on high; Hardened sample: 0 findings, valid SARIF 2.1.0.

## 真实需求与漏洞证据
- https://www.cve.org/CVERecord?id=CVE-2026-151098
- https://github.com/gotson/komga

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m src.cli samples/vulnerable --fail-on high
```

## 参照项目与差距分析
- https://www.cve.org/CVERecord?id=CVE-2026-151098
- https://github.com/gotson/komga
- https://github.com/dokuwiki/dokuwiki/releases/tag/release-2026-07-14c

**差距分析**：相较通用镜像扫描器仅报 OS 包漏洞，本审计器直击 Komga 业务层 CVE-2026-151098 版本阈值、application.yml CORS 策略与 remember-me 密钥熵值。
