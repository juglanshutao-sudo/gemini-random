# Lychee 自托管相册系统 (.env) 离线安全配置审计器

- **项目编号**：`lychee-env-photo-gallery-sec-auditor--gem100x6--p10`
- **所属批次**：`20270102-gem-100x6`（槽位 `P10`，类别 `C · 工程安全审计与离线调试`）
- **入口文件**：`lychee_auditor.py`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

零依赖 Python CLI 离线审计 Lychee 自托管相册 .env 配置，覆盖 APP_DEBUG、弱 APP_KEY、S3 凭据不完整或明文泄露、Session/CORS/信任代理通配符及数据库弱口令等 10 项高危配置。

## 真实需求证据

Lychee 自托管相册常保存家庭私人影像并接入外部 S3/R2 存储，运维配置中频繁出现 APP_DEBUG 开启、TRUSTED_PROXIES=* 伪造 IP 及 AWS_ACCESS_KEY_ID/SECRET 配对异常等真实风险。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-B（PASS_WITH_FIXES）修复：删除冗余死分支并新增 AWS_ACCESS_KEY_ID 已设但 AWS_SECRET_ACCESS_KEY 为空时的告警规则；2/2 自测与对抗用例全部通过。

## 权威参照

- [Lychee Official Documentation: Configuration & Environment](https://lycheeorg.dev/docs/)
- [Lychee GitHub Repository](https://github.com/LycheeOrg/Lychee)
- [OWASP Docker & Self-Hosted Web App Security Cheat Sheet](https://cheatsheetseries.owasp.org/)
