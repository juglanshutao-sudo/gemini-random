# Kavita 自托管部署离线安全审计器 (CVE-2026-110223 / CVE-2026-150222 / JWT)

- **批次 / 槽位**: `20261231-g35y` / `P07`
- **类别**: `Category C` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/cli.py`

## 项目简介
针对 Kavita 数字阅读服务器（CVE-2026-110223 SSRF 与 CVE-2026-150222 授权缺失 <= 0.9.1.4），离线审计 docker-compose.yml、.env 与 appsettings.json 中的版本缺陷、弱 JWT TokenKey 与公网端口暴露。

## 核心机制与 V2 整改亮点
V2 实现 appsettings.json 大小写不敏感 TokenKey 匹配与真实行号定位、消除强环境变量覆盖时的误报，并补全浮动标签与 Compose 长语法端口检查。

## 关键实测指标
Vulnerable sample: 4 findings (CVE-2026-110223, CVE-2026-150222, public 5000:5000, weak TokenKey); Hardened sample: 0 findings.

## 真实需求与漏洞证据
- https://github.com/advisories/ghsa-r6xw-vr9q-6g8x
- https://euvd.enisa.europa.eu/vulnerability/EUVD-2026-155523

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m src.cli samples/vulnerable --fail-on high
```

## 参照项目与差距分析
- https://github.com/advisories/ghsa-r6xw-vr9q-6g8x
- https://euvd.enisa.europa.eu/vulnerability/EUVD-2026-155523
- https://github.com/Kareadita/Kavita

**差距分析**：针对 Kavita 四段版本号（0.9.1.4）与 ASP.NET Core 大小写不敏感 JSON 配置特性做专项解析，避免通用正则工具漏报小写 tokenKey。
