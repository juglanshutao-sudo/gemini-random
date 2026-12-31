# Verdaccio 私有 npm 仓库 config.yaml 静态安全配置审计器

- **项目编号**: `verdaccio-yaml-npm-registry-sec-auditor--gem79b4--p05`
- **所属批次**: `20270101-gem-79b4` (`P05`, 类别 `C`)
- **探索研发**: 否 | **真实需求证据**: 是 | **独立评审数**: 1

## 项目简介
零依赖 Python CLI 静态安全审计器，覆盖 7 条 Verdaccio 核心安全规则（VRD-001~007），支持引号感知注释剥离、按包缩进块作用域隔离、环境变量占位符豁免及 IPv6/裸端口监听检测。

## 真实需求证据
私有 npm 仓库（Verdaccio）默认或误配 packages.'**'.access/publish: $all、htpasswd max_users 开放注册、明文 0.0.0.0 监听与上游 strict_ssl: false 是企业供应链投毒与内网凭证泄露的高频实务风险。

## 验证与运行方式
- 入口文件: `audit_verdaccio.py`
- 验证命令: `python3 audit_verdaccio.py --self-test`

## V2 独立评审与 V3 修复复验
Reviewer-B 审阅结论 NEEDS_FIX → V3 已修复引号内 # 误删、${ENV} 误报、跨 package 块正则越界，并补充 [::]:4873 与空 https.key/cert 检测，自测全过。

## 权威参照
- [Verdaccio Official Documentation — Configuration & Security](https://verdaccio.org/docs/configuration)
- [Verdaccio Documentation — Packages Access Control](https://verdaccio.org/docs/packages)
- [OWASP Software Supply Chain Security Guidelines](https://owasp.org/www-project-top-ten/)
