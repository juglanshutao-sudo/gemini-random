# OASIS SARIF v2.1.0 静态安全扫描报告离线调试与校验器

- **项目 ID**: `sarif-v210-security-report-debugger--gem111i8--p08`
- **所属批次**: `20270102-gem-111i8`（槽位 `P08`，类别 `C · 离线安全审计与配置调试工具`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

纯前端零依赖 SARIF v2.1.0 离线调试与安全校验工作台，支持 runs/tool/rules/results 结构完整性校验、ruleId 交叉引用检查、路径遍历（含 %2e%2e 解码）与 HTML/事件处理器/vbscript/data:text/html 注入检测。

## 真实需求证据

GitHub Code Scanning、Semgrep、CodeQL、Trivy 均以 OASIS SARIF v2.1.0 作为标准交换格式，但实务中频繁因 schema 版本不匹配、ruleId 悬空引用、路径遍历 URI（含 URL 编码 %2e%2e）或报告字段内嵌 XSS 载荷导致 CI 上传失败或 Web 审阅端风险。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 MINOR_FIX：建议 hasPathTraversal 先做 decodeURIComponent 以拦截 %2e%2e 编码绕过，并扩展 hasSuspiciousHtmlPayload 覆盖 onerror= 事件处理器、vbscript: 与 data:text/html。
- **V3**: 完整应用上述两项安全强化并通过 Node VM 单元测试验证 src/%2e%2e/etc/passwd、<img src=x onerror=alert(1)>、vbscript:msgbox(1) 与 data:text/html 全部精准命中。

## 权威参照（≥ 3 条）

- [OASIS Standard — Static Analysis Results Interchange Format (SARIF) Version 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html)
- [GitHub Docs — SARIF Support for Code Scanning](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning)
- [OWASP XSS Filter Evasion Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XSS_Filter_Evasion_Cheat_Sheet.html)
