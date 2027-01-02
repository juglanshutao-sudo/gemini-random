# DokuWiki 自托管部署离线安全审计器 (CVE-2026-113356 / CVE-2026-150202)

- **批次 / 槽位**: `20261231-g35y` / `P09`
- **类别**: `Category C` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/cli.py`

## 项目简介
针对 DokuWiki（CVE-2026-113356 PHP 反序列化对象注入 < 2026-07-14c 与 CVE-2026-150202 反射型 XSS < 2026-07-14d），离线审计 Compose/Env 与 conf/local.php 中的日期版号、useacl、phpok 与 securecookie 危险配置。

## 核心机制与 V2 整改亮点
V2 支持 PHP 布尔字面量（false/true 与 0/1 等价识别）、剥离块注释与行尾注释防误报、检测浮动标签与 Compose 长语法端口，并精确比较日期+字母补丁版号。

## 关键实测指标
Vulnerable sample: 6 findings (DOKU-001..006); Hardened sample: 0 findings; supports date+letter tags (2026-07-14b/c/d).

## 真实需求与漏洞证据
- https://github.com/advisories/GHSA-9xhj-2fcr-x9j8
- https://feedly.com/cve/CVE-2026-150202

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
python3 -m src.cli samples/vulnerable --fail-on high
```

## 参照项目与差距分析
- https://github.com/advisories/GHSA-9xhj-2fcr-x9j8
- https://feedly.com/cve/CVE-2026-150202
- https://github.com/dokuwiki/dokuwiki/releases/tag/release-2026-07-14c

**差距分析**：专为 DokuWiki 非标准 YYYY-MM-DD[a-z] 发行版本号及 PHP $conf 布尔/整型混写定制解析器，填补传统 semver 扫描器失效盲区。
