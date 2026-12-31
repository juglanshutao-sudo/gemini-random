# P07 · Discourse app.yml 论坛容器配置安全离线审计器

- **项目 ID**：`discourse-yml-forum-sec-auditor--gem69r3--p07`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 自托管安全配置审计与协议防御工具
- **入口文件**：`discourse_auditor.py`
- **独立评审人数**：1
- **真实需求证据**：是（面向生产自托管配置/协议安全审计高频痛点）

## 简介

面向 Discourse 自托管论坛 containers/app.yml 的零依赖离线安全审计 CLI，检测 DSC-01..DSC-09（SSL 模板缺失、限流模板缺失、sshd 容器暴露、SMTP STARTTLS 关闭、弱口令、明文 HTTP 插件拉取、强制 HTTPS 关闭、占位域名与仅暴露 80 端口）。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 指出 2 项解析/规则问题：parse_app_yml 对 env 使用朴素 split('#') 会截断带引号密码中的 '#'，且未剥离 templates/expose 尾部注释；DSC-01 仅判断 'ssl' in t 会被 web.nossl.template.yml 绕过。
- **V3**：实现引号感知的 _strip_yaml_scalar() 统一处理 templates/expose/env/plugins；DSC-01 改为正则 (?:^|[/.])ssl\. 精确匹配 SSL 模板，防止 nossl 绕过；自测 9/9 检出且安全配置 100 分通过。

## 参考资料

- [Discourse Official GitHub — discourse_docker app.yml Templates](https://github.com/discourse/discourse_docker)
- [Discourse Meta — Setting up HTTPS & Rate Limiting in app.yml](https://meta.discourse.org/t/setting-up-https-support-with-lets-encrypt/40709)
- [CIS Benchmarks — Application Container Hardening Guidelines](https://www.cisecurity.org/benchmarks)
