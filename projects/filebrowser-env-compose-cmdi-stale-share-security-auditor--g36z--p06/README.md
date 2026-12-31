# FileBrowser 自托管部署离线安全审计器 (CVE-2026-54090 CMDi / CVE-2026-82237 Stale Share)

- **批次与槽位**：`20261231-g36z` / `P06`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/cli.py`

## 项目简介

针对 FileBrowser 自托管文件管理器（CVE-2026-54090 <2.33.8 shell allowlist 命令注入与 CVE-2026-82237 <=2.63.23 过期分享泄露），离线审计 docker-compose.yml、.env 与 settings.json，输出文本/JSON/SARIF 2.1.0 报告。

## 核心机制与 V2 整改亮点

V2 修复 YAML 块列表/流列表形式 `command:`/`entrypoint:` 绕过 `--noauth` 检测（FB-004）、支持 @sha256 摘要标签与预发布版本判定、过滤长语法环回端口误报并补充红队单测。

## 快速运行与复验

```bash
python3 src/cli.py --help
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://nvd.nist.gov/vuln/detail/CVE-2026-54090
- https://www.sentinelone.com/vulnerability-database/cve-2026-82237/
- https://github.com/filebrowser/filebrowser/issues/5199

**差距分析**：FileBrowser 社区 Issue #5199 反映部署配置与命令执行风险长期缺乏自动化上线前静态检查；本工具将两项 2026 CVE 与 `--noauth`/危险 shell 钩子/暴露端口收敛为离线 CI 门禁。

## 真实需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2026-54090
- https://www.sentinelone.com/vulnerability-database/cve-2026-82237/
- https://github.com/filebrowser/filebrowser/issues/5199

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉检查**：`not_applicable_cli_auditor`
- **整改结论**：R4 指出 YAML 列表形式 command/entrypoint 绕过 FB-004 `--noauth` 检查及 @sha256 摘要标签绕过双 CVE 判定。V2 全部修复并补充红队回归测试通过。
