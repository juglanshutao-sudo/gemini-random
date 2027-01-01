# Dockge (compose.yaml / .env) 离线安全配置审计器

- **批次 / 槽位**：`20270101-gem-83f8` / `P10`
- **分类**：Cat C | **探索项目**：否 | **真实需求证据**：是 | **独立评审**：1 名
- **入口文件**：`dockge_sec_auditor.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

面向 Dockge Docker Compose 管理面板的离线安全配置审计器，检测 docker.sock（含 :ro 与 /run/docker.sock）挂载、全网卡 0.0.0.0/裸端口暴露、privileged 特权、host 网络、宿主机根目录挂载、浮动/无标签镜像与硬编码弱口令，--self-test 实测不安全配置 0 分（8 项告警）、边界变体全捕获（5/5）、加固配置 100 分。

## 真实需求证据

Dockge 是自托管 Docker Compose 管理热门工具（GitHub 15k+ Stars），其默认挂载 /var/run/docker.sock 与 5001:5001 端口暴露在自托管社区长期引发容器逃逸与宿主机提权安全讨论。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-B 检出 :ro 挂载 docker.sock 漏报（:ro 不阻止 Docker API 写操作）、0.0.0.0:port:port 与无标签镜像及带引号环境变量漏报 → V3 已全面升级正则规则并新增 5 项边界用例自测通过（insecure=0/8 findings, edge_caught=5, hardened=100）。

## 参考资料

- [Dockge GitHub Repository (louislam/dockge)](https://github.com/louislam/dockge)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- [CIS Docker Benchmark Overview](https://www.cisecurity.org/benchmark/docker)
