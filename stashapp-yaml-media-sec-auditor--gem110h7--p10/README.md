# StashApp 自托管媒体库 config.yml 安全配置审计器

- **项目 ID**: `stashapp-yaml-media-sec-auditor--gem110h7--p10`
- **批次**: `20270102-gem-110h7`（槽位 `P10`，类别 `C · 真实需求安全审计与工程排障`）
- **入口文件**: `audit_stashapp.py`
- **探索研发项目**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

面向 StashApp 自托管媒体库服务的零依赖离线 config.yml 安全审计 CLI（9 条规则 ST-001~ST-009），检测非回环监听无鉴权、明文非 bcrypt 密码、jwt_secret_key/session_store_key/api_key 熵值、公网裸奔无 TLS、明文远端 CDP 端点及 Trace 日志泄露；自测 9/0 全绿。

## 真实需求证据

真实需求证据：StashApp 默认监听 0.0.0.0:9999 且初期不设登录凭据，社区及安全通告中屡次出现自托管实例暴露公网无鉴权、手改 config.yml 写入明文密码或暴露远端无鉴权 Chrome DevTools Protocol (CDP) 的运维事故。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：YAML 子集解析器支持引号感知行尾注释剥离并消除列表项链式去引号缺陷；ST-008 改用 urllib.parse.urlparse().hostname 准确识别 IPv6 回环 [::1]，自测 9/0 PASS。

## 权威参照（≥3）

- [StashApp Official Documentation: Configuration & Security](https://docs.stashapp.cc/)
- [StashApp GitHub Repository (stashapp/stash)](https://github.com/stashapp/stash)
- [OWASP: Password Storage Cheat Sheet (bcrypt)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
