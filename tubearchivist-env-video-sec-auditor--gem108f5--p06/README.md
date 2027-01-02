# TubeArchivist .env 自托管视频归档服务安全配置审计器

- **项目编号**：`tubearchivist-env-video-sec-auditor--gem108f5--p06`
- **所属批次**：`20270102-gem-108f5`（P06 / 自托管与协议安全审计）
- **入口文件**：`audit_tubearchivist.py`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

面向 TubeArchivist Docker 部署 `.env` 的安全审计 CLI（规则 TA-001~TA-008），核查 TA_PASSWORD 与 ELASTIC_PASSWORD 强度、DJANGO_DEBUG、非 HTTPS 公网 TA_HOST、Redis 认证凭据、ES 暴露及不安全 Cookie 策略。

## 真实需求证据

TubeArchivist 自托管部署文档与社区故障帖高频报告默认 TA_PASSWORD/ELASTIC_PASSWORD 未修改、Elasticsearch 禁用安全校验、Redis 无密码暴露及非 HTTPS 公网 TA_HOST 导致视频归档库与索引被未授权访问的运维痛点。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：增强 parse_env_text 支持 export 前缀、单层引号剥离与行内 # 注释；修复 REDIS_CON 空字符串回退到 REDIS_HOST；补充 main() 文件读取异常处理并复验自测通过。

## 权威参照

- [TubeArchivist Official Installation & Environment Variables](https://docs.tubearchivist.com/installation/docker-compose/)
- [TubeArchivist GitHub Repository](https://github.com/tubearchivist/tubearchivist)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
