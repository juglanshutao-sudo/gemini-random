# Seafile (seahub_settings.py) 自托管私有云 AST 离线安全审计器

- **项目 ID**：`seafile-conf-cloud-sec-auditor--gem73v7--p10`
- **批次 / 槽位**：`20261231-gem-73v7` / `P10`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_seafile.py`
- **独立评审人数**：1 名

## 项目简介与实测结果

基于 Python ast 模块的 Seafile seahub_settings.py 离线静态安全审计器，全树扫描 if/try 分支、支持字符串拼接字面量求值、集合型 ALLOWED_HOSTS 及 DATABASES 下标赋值硬编码密码检测，覆盖 DEBUG、弱 SECRET_KEY、Cookie 安全标志、明文 URL 与开放注册等 10 条规则。

## 真实需求证据

Seafile 自托管团队私有云依赖 Python 格式的 seahub_settings.py 配置，因直接执行存在安全风险且正则易被注释/条件分支误导，运维亟需基于静态 AST 的零执行安全基线审计工具。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出仅遍历 tree.body 漏检 if/try 块内赋值、未折叠字符串 + 拼接、ALLOWED_HOSTS 未支持 set 类型，以及未检测 DATABASES['default']['PASSWORD'] = ... 下标修改。
- **V3**：升级为 ast.walk 全树遍历、扩展 _safe_eval 支持 BinOp(Add) 字符串拼接、支持 set 类型 ALLOWED_HOSTS 及两级下标赋值检测，自测与 V3 边界用例全部通过（insecure=10, secure=0, v3_edge=PASS）。

## 权威参照（≥ 3 项）

- [Seafile Admin Manual — Seahub Configuration (seahub_settings.py)](https://manual.seafile.com/latest/config/seahub_settings_py/)
- [Django Documentation — Deployment Checklist & Security Settings](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [Python Standard Library — ast (Abstract Syntax Trees)](https://docs.python.org/3/library/ast.html)
