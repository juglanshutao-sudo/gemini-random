# P05 · Snipe-IT .env 资产管理系统安全配置审计器

- **项目 ID**：`snipe-it-env-asset-sec-auditor--gem70s4--p05`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_snipeit.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目概述

面向真实自托管 IT 资产管理系统 Snipe-IT 的零外部依赖 Python .env 静态安全审计器，覆盖 10 条高危规则（APP_DEBUG、弱/短 APP_KEY、HTTP APP_URL、SECURE_COOKIES、远程 DB 明文/弱口令、APP_TRUSTED_PROXIES=*、PUBLIC 私有盘、暴力破解阈值），支持 JSON 输出与 CI 退出码。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 parse_dotenv 对带引号行尾注释（如 APP_DEBUG="true" # "comment"）存在误判、_is_local_host 将空串视作本地、base64: 前缀大小写敏感及 main() 缺少文件读取异常捕获。
- **V3**：移除短路切片统一走引号状态机解析、剔除空串本地放行、支持大小写不敏感 base64: 前缀检测并捕获 OSError/UnicodeDecodeError；--self-test（9 漏洞 / 0 误报）及边界用例全通过。

## 权威参考参照

- [Snipe-IT Official Documentation — Configuration (.env)](https://snipe-it.readme.io/docs/configuration)
- [Snipe-IT GitHub Repository (grokability/snipe-it)](https://github.com/grokability/snipe-it)
- [OWASP Cheat Sheet Series — DotEnv & Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
