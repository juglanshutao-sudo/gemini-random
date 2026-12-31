# Shiori .env 自托管书签管理器零依赖安全审计器

- **项目编号**：`shiori-env-bookmark-sec-auditor--gem65m8--p07`
- **所属批次**：`20261231-gem-65m8`（槽位 `P07`）
- **类别**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_shiori.py`
- **独立评审数**：1

## 项目简介

针对 Go 语言自托管书签归档服务 Shiori 的 .env 静态安全审计 CLI 工具，检测 SHIORI_HTTP_SECRET_KEY 弱密钥、临时目录 /tmp 数据易失风险、数据库明文密码与 sslmode=disable、危险公网监听与调试开关等 8 项核心安全规则。

## 真实需求证据

Shiori 自托管用户在容器迁移与反代部署中常见 SHIORI_HTTP_SECRET_KEY 未设置随机高熵密钥、数据误存临时卷导致书签归档丢失及 PostgreSQL 禁用 SSL，亟需自动化部署前检查。

## 实测验证结果

--self-test PASS（bad_findings=8, good_findings=0）；/tmpfs-persistent/shiori 边界用例 0 误报。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX (MEDIUM)：指出 SHIORI_DIR 检查使用 startswith('/tmp') 会对 /tmpfs-persistent/shiori 等合法持久化路径产生前缀误报。
- **V3**：已将路径判定收紧为精确目录集合 {'/tmp', '/var/tmp'} 或严格子路径前缀 ('/tmp/', '/var/tmp/')；复验 SHIORI_DIR=/tmpfs-persistent/shiori 零误报（findings=[]），--self-test PASS（bad_findings=8, good_findings=0）。

## 参考资料

- [Shiori Official GitHub Repository & Configuration Docs](https://github.com/go-shiori/shiori)
- [Shiori Documentation — Environment Variables](https://github.com/go-shiori/shiori/blob/master/docs/Configuration.md)
- [CIS Docker Benchmark & Container Storage Security Best Practices](https://www.cisecurity.org/benchmark/docker)
