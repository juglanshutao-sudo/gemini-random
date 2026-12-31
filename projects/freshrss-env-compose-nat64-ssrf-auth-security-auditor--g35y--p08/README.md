# FreshRSS 自托管部署离线安全审计器 (CVE-2026-151807 NAT64 SSRF)

- **批次 / 槽位**: `20261231-g35y` / `P08`
- **类别**: `Category C` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/cli.py`

## 项目简介
针对 FreshRSS 订阅聚合器（CVE-2026-151807 RFC 8215 NAT64 SSRF 绕过，受影响精确范围 >=1.30.0 且 <1.30.1），离线审计 Compose/Env 与 PHP config.php 中的认证关闭、不安全自动登录与非 TLS base_url。

## 核心机制与 V2 整改亮点
V2 精确限定 CVE-2026-151807 为 >=1.30.0,<1.30.1 避免旧版误报，新增 PHP 块注释 /* ... */ 与行注释剥离、浮动标签及 Compose 长语法端口解析。

## 关键实测指标
Vulnerable sample: 5 findings (FRSS-001..005); Hardened sample: 0 findings; PHP comment-stripping prevents false positives.

## 真实需求与漏洞证据
- https://www.ox.security/ox-radar/cve/CVE-2026-151807/
- https://github.com/FreshRSS/FreshRSS

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m src.cli samples/vulnerable --fail-on high
```

## 参照项目与差距分析
- https://www.ox.security/ox-radar/cve/CVE-2026-151807/
- https://github.com/FreshRSS/FreshRSS
- https://nvd.nist.gov/vuln/detail/CVE-2026-102927

**差距分析**：结合 FreshRSS PHP 配置文件语义（剥离注释后解析关联数组）与精确 CVE 版本区间，解决普通 grep/YAML 扫描器无法审计 PHP 部署配置的缺口。
