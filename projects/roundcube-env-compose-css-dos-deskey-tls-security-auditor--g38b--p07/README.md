# Roundcube Webmail 离线安全审计器 (CVE-2026-114731 CSS DoS / DES Key / TLS)

- **批次 / 槽位**: `20261231-g38b` / `P07`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 简介
面向自托管 Roundcube Webmail Compose 与 .env 的离线安全审计器，检测 CVE-2026-114731（CSS Proxy DoS，<1.6.20 与 1.7.x <1.7.5）、弱 ROUNDCUBEMAIL_DES_KEY、明文 IMAP/SMTP 主机配置与公网端口暴露，支持 SARIF 2.1.0。

## 核心机制与 V2 整改实测
V2 修复 RCUBE-004 多主机列表（如 ssl://a,plain://b）绕过漏洞，升级共享解析引擎以防御引号环境变量、预发布标签与顺序弱口令，并支持 *_FILE 密钥注入。

## 参照项目与差距分析
- https://github.com/roundcube/roundcubemail
- https://github.com/roundcube/roundcubemail-docker
- https://nvd.nist.gov/vuln/detail/CVE-2026-114731

**差距分析**: roundcubemail-docker 仅提供基础启动脚本，缺乏对 CVE-2026-114731 版本线、DES 密钥强度与多主机 IMAP/SMTP 明文传输的静态门禁；本工具补齐离线审计能力。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-114731
- https://www.sentinelone.com/vulnerability-database/cve-2026-114731/

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **视觉检查**: `not_applicable_cli_tool`
- **结论**: R4 发现 RCUBE-004 在逗号分隔多主机中包含一个 tls:// 前缀即可绕过其余明文主机的检测，以及共享引擎引号/预发布逃逸。V2 改为逐主机强制 TLS 校验并完成回归验证。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
