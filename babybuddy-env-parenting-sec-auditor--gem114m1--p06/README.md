# Baby Buddy 自托管育儿记录系统 .env 离线安全审计器

- **项目 ID**: `babybuddy-env-parenting-sec-auditor--gem114m1--p06`
- **所属批次**: `20270102-gem-114m1`（槽位 `P06`）
- **分类**: C. 安全配置审计与协议调试工具
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

面向 Django 架构自托管育儿应用 Baby Buddy 的 .env 离线安全审计工具，检测 DEBUG=True、弱 SECRET_KEY、ALLOWED_HOSTS='*'、明文/非法 CSRF_TRUSTED_ORIGINS、未启用安全 Cookie 标志及远程 PostgreSQL 缺少 sslmode。

## 真实需求证据

真实家庭自托管需求：Baby Buddy 存储婴幼儿成长与医疗喂养隐私数据，Docker/Reverse Proxy 部署中频繁出现 DEBUG=True、ALLOWED_HOSTS=* 与明文 CSRF_TRUSTED_ORIGINS 配置失误。

## 运行与验证

```bash
python3 audit_babybuddy.py --self-test
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #2 意见，为 BB-005 与 BB-009 补齐 ::1 回环豁免、收紧 BB-005 拦截非 https 协议与空主机名、修正 parse_dotenv 仅剥离成对引号并补齐 CLI 异常与高危退出码，自测 8/8 通过。

## 权威参照

- [Baby Buddy Official Documentation — Configuration & Deployment](https://docs.baby-buddy.net/setup/configuration/)
- [Django Official Deployment Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
