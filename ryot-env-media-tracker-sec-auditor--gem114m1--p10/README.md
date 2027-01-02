# Ryot 自托管媒体与健身追踪平台 .env 离线安全审计器

- **项目 ID**: `ryot-env-media-tracker-sec-auditor--gem114m1--p10`
- **所属批次**: `20270102-gem-114m1`（槽位 `P10`）
- **分类**: C. 安全配置审计与协议调试工具
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

针对自托管全能媒体/健身追踪系统 Ryot 的 .env 离线安全审计器，覆盖开放注册、SERVER_INSECURE_COOKIE、生产环境 GraphQL Playground 暴露、弱管理员令牌、过长或非法 JWT 有效期、远程 PostgreSQL sslmode 及明文 FRONTEND_URL/S3 端点。

## 真实需求证据

真实自托管需求：Ryot 汇总个人观影、阅读与健康健身数据，Docker 生产部署中常见 GraphQL Playground 遗留开启、SERVER_INSECURE_COOKIE=true 与弱管理员令牌问题。

## 运行与验证

```bash
python3 audit_ryot.py --self-test
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #2 意见，补齐 RYO-006 的 ::1 豁免、RYO-005 拦截 <=0 天数、RYO-004 升级为子串+熵检测、RYO-007/008 强制 HTTPS 并检查空主机名、修正成对引号剥离及 CLI 退出码，自测 8/8 规则全通过。

## 权威参照

- [Ryot Official Documentation — Configuration & Environment Variables](https://docs.ryot.io/configuration.html)
- [OWASP GraphQL Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)
- [RFC 8725 — JSON Web Token Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725)
