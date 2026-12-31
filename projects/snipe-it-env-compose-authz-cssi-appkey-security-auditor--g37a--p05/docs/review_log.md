# 独立对抗评审与 V0–V3 迭代日志 (P05)

- **项目**: `snipe-it-env-compose-authz-cssi-appkey-security-auditor--g37a--p05`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Red-Team)

## 1. 参照项目与差距分析（立项 V0）
- https://nvd.nist.gov/vuln/detail/CVE-2026-145645
- https://www.cve.org/CVERecord?id=CVE-2026-145625
- https://www.tenable.com/cve/CVE-2026-161547
- https://github.com/grokability/snipe-it

- **差距分析**: Snipe-IT 官方仓库与通用容器扫描器缺乏针对部署期 APP_KEY 32 字节熵、APP_DEBUG 与 2026 三项复合版本区间 CVE 的离线静态审计工具；本审计器零依赖即可接入 CI SARIF 门禁。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R4 发现硬编码 docker-compose.yml 遗漏 compose.yaml、YAML 映射语法切分 base64 等号误报、elif 掩盖 SNIPE-003、未解析长 ${VAR} 绕过弱密钥检测与边车库误报。V2 全部修复并新增红队回归单测通过。
- **核心实现更新**: V2 支持 compose.yaml/compose.yml 自动发现、env_file 加载、YAML 映射/流式语法防 base64 等号误切、预发布版本号精确比较、未解析长 ${VAR} 与低熵重复密钥识别、非应用数据库边车防误报及独立 if 规则避免 SNIPE-003 被 elif 掩盖。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `not_applicable_cli_auditor`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
