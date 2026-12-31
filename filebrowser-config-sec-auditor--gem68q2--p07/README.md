# FileBrowser settings.json / .env 零依赖安全配置审计器

- **项目编号**: `filebrowser-config-sec-auditor--gem68q2--p07`（批次 `20261231-gem-68q2` · 槽位 `P07`）
- **类别**: C · 真实需求安全审计、协议调试与工程工具
- **入口文件**: `audit_filebrowser.py`
- **探索研发**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

面向 FileBrowser 的零依赖 Python 安全配置审计器，同时支持 settings.json 与 FB_* .env 输入，涵盖无鉴权（FB-01）、基于 posixpath.normpath 规范化的高危根目录检测（FB-02）、全 token 级危险 shell 命令扫描（FB-03）、明文全网卡监听（FB-04）、公开自注册（FB-05）、代理鉴权缺 header（FB-06）、弱密码长度策略（FB-07）与大小写不敏感明文 baseURL（FB-08）。

## 真实需求证据

轻量自托管文件管理器 FileBrowser 在 NAS 与 VPS 部署中频繁因 auth.method=noauth、挂载根路径为 / 或路径穿越别名、允许执行 bash/rm/curl 等危险 shell 命令、开启 signup 自注册及 proxy 鉴权缺失 header 导致整机接管，急需轻量静态审计 CLI。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 B 评 PASS WITH ISSUES：指出 root 目录未做路径规范化（如 /var/../etc 绕过）、commands 仅查首词（env bash 绕过）、baseURL 用大小写敏感 startswith('http://')、.env 引号注释瑕疵及 self_test 未测 FB-06 与 .env 路径。
- **V3**: 引入 posixpath.normpath 与反斜杠规范化、对 commands 全分隔符 token 逐一提取 basename 检查、FB-08 改用 urlparse().scheme.lower()=='http'、修复 .env 引号解析并补全 FB-02/FB-06/FB-08 .env 回归测试，--self-test 全部通过。

## 权威参考资料

- [FileBrowser Official GitHub Repository & Configuration Reference](https://github.com/filebrowser/filebrowser)
- [FileBrowser Official Documentation — Configuration & Authentication](https://filebrowser.org/configuration)
- [OWASP OS Command Injection Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)
