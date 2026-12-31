# changedetection.io Docker / .env 零依赖安全配置审计器

- **项目编号**: `changedetection-env-sec-auditor--gem68q2--p05`（批次 `20261231-gem-68q2` · 槽位 `P05`）
- **类别**: C · 真实需求安全审计、协议调试与工程工具
- **入口文件**: `audit_changedetection.py`
- **探索研发**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

面向开源网页监控服务 changedetection.io 的零依赖 Python .env/Docker 安全审计 CLI，支持引号与行尾注释感知解析，检测 ALLOW_FILE_URI、DISABLE_AUTH/弱 SALTED_PASS、明文 BASE_URL、未加密或空 token 的 Playwright/WebDriver URL、全网卡绑定、弱 API_KEY、异常 FETCH_WORKERS 与 HIDE_REFERER 等 8 类规则（CD-01~CD-08）。

## 真实需求证据

自托管网页变更监控服务 changedetection.io 在 Docker 部署中常因误开 ALLOW_FILE_URI=true（本地文件读取 LFI/SSRF）、DISABLE_AUTH=true、暴露无鉴权或明文 Playwright/WebDriver 远端驱动、弱 API_KEY 及未隐藏 Referer 导致内网凭证与监控目标泄露，亟需上线前静态审计工具。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 B 评 PASS WITH ISSUES：指出引号值后跟行尾注释（KEY="val" # comment）会保留引号；CD-04 仅做 'token=' 子串匹配未拒绝空 token 且未对带 token 的明文 ws:///http:// 告警；缺少显式空/弱 SALTED_PASS 检查。
- **V3**: 升级 parse_env_text 为引号感知解析；CD-04 改用 parse_qs 校验非空 token 并对非回环明文 ws:///http:// 报 HIGH；补充 SALTED_PASS 显式弱值检查及边缘回归用例，--self-test 全绿通过。

## 权威参考资料

- [changedetection.io Official GitHub Repository & Docker Environment Docs](https://github.com/dgtlmoon/changedetection.io)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [CIS Docker Benchmark — Container Runtime & Environment Security](https://www.cisecurity.org/benchmark/docker)
