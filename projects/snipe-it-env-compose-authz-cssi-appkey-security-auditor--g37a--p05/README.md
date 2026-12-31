# Snipe-IT 自托管部署离线安全审计器 (CVE-2026-145645 / 145625 / 161547 / APP_KEY)

- **批次 / 槽位**: `20261231-g37a` / `P05`
- **类别**: `C`（探索研发：`False`，真实需求：`True`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 项目简介
针对 Snipe-IT 资产管理系统 2026 年高危漏洞（CVE-2026-145645 API 越权、CVE-2026-145625 存储型 CSSi、CVE-2026-161547 clone_image_from_id 越权），离线静态审计 compose.yaml/docker-compose.yml 与 .env 配置，输出文本/JSON/SARIF 2.1.0 报告及 CI --fail-on 退出码。

## 核心机制与 V2 整改亮点
V2 支持 compose.yaml/compose.yml 自动发现、env_file 加载、YAML 映射/流式语法防 base64 等号误切、预发布版本号精确比较、未解析长 ${VAR} 与低熵重复密钥识别、非应用数据库边车防误报及独立 if 规则避免 SNIPE-003 被 elif 掩盖。

## 参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-145645
- https://www.cve.org/CVERecord?id=CVE-2026-145625
- https://www.tenable.com/cve/CVE-2026-161547
- https://github.com/grokability/snipe-it

**差距分析**：Snipe-IT 官方仓库与通用容器扫描器缺乏针对部署期 APP_KEY 32 字节熵、APP_DEBUG 与 2026 三项复合版本区间 CVE 的离线静态审计工具；本审计器零依赖即可接入 CI SARIF 门禁。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-145645
- https://www.cve.org/CVERecord?id=CVE-2026-145625
- https://www.tenable.com/cve/CVE-2026-161547

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **评审摘要**：R4 发现硬编码 docker-compose.yml 遗漏 compose.yaml、YAML 映射语法切分 base64 等号误报、elif 掩盖 SNIPE-003、未解析长 ${VAR} 绕过弱密钥检测与边车库误报。V2 全部修复并新增红队回归单测通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
