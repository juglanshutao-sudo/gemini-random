# Excalidraw 自托管白板 (.env) 离线安全配置审计器 CLI

- **项目编号**：`excalidraw-env-whiteboard-sec-auditor--gem112j9--p05`
- **所属批次**：`20270102-gem-112j9`（槽位 `P05`）
- **分类**：`C` — 离线安全审计与配置调试工具
- **入口文件**：`audit_excalidraw.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

零依赖纯 Python 离线审计工具，针对自托管 Excalidraw 与 excalidraw-room 的 .env 配置文件执行 8 项安全规则核查（CORS_ORIGIN 通配符、非回环明文 ws:///http:// 传输、前端 VITE_APP_FIREBASE_CONFIG 私钥泄露与明文 databaseURL、遥测开关、NODE_ENV 与 DEBUG 日志泄露），输出结构化 JSON 评分与修复建议。

## 真实需求证据

Excalidraw 为 GitHub 85k+ Stars 的开源协作白板项目，企业内网与自托管部署（excalidraw + excalidraw-room）中频繁出现 CORS_ORIGIN=*、明文 ws:// 协作房间传输、将 Firebase Service Account private_key 误填入前端 VITE_ 环境变量导致打包泄露等真实安全误配。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（B）给出 PASS_WITH_FIXES：指出 parse_dotenv 未正确剥离引号后行尾注释与双反斜杠转义、export 制表符未兼容、databaseURL 协议判断区分大小写、非 dict JSON 未告警。
- **V3**：重写引号感知 _extract_quoted_value() 与 export\s+ 解析、databaseURL 大小写无关匹配、为非 dict JSON 补充 EXC-005 告警，并新增回归断言复跑 --self-test 全通过（insecure=0, hardened=100）。

## 权威参照（≥3）

- [Excalidraw GitHub Repository — Self-Hosting & Environment Variables](https://github.com/excalidraw/excalidraw)
- [Excalidraw Room Collaboration Server Documentation](https://github.com/excalidraw/excalidraw-room)
- [OWASP HTML5 & Client-Side Secret Exposure Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html)
