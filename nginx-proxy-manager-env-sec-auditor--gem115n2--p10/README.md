# Nginx Proxy Manager (.env / config.json) 离线安全审计器

- **项目编号**：`nginx-proxy-manager-env-sec-auditor--gem115n2--p10`
- **所属批次**：`20270102-gem-115n2`（Slot `P10`）
- **类别**：C. 真实需求安全审计与协议调试器
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`audit_npm.py`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

针对 Nginx Proxy Manager 部署环境变量 .env 与 config.json 的 10 条确定性安全审计规则，覆盖默认/短管理员密码、超级用户数据库账号、空数据库口令、81 端口 IPv4/IPv6 通配暴露、缺失 JWT_SECRET 与 NODE_TLS_REJECT_UNAUTHORIZED=0。

## 复现与验证

```bash
python3 audit_npm.py --self-test
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 B 意见：在 parse_env_text 中支持剥离未加引号的行内 # 注释、在 NPM-01 补充管理员密码 <12 位检测、在 NPM-02 拦截空数据库密码、在 NPM-04 补全 [::]:81 与 :81 监听检测、在 NPM-08 拦截缺失 JWT_SECRET，复验 --self-test 全通过。

## 权威参照（≥3）

- [Nginx Proxy Manager Official GitHub Repository](https://github.com/NginxProxyManager/nginx-proxy-manager)
- [Nginx Proxy Manager Documentation — Advanced Configuration](https://nginxproxymanager.com/advanced-config/)
- [CIS Docker & Reverse Proxy Hardening Practices](https://docs.docker.com/engine/security/)
