import tomllib
from dataclasses import dataclass
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    remediation: str


WEAK_SECRETS = {"", "changeme", "secret", "komodo", "password", "123456", "default"}


def audit_komodo_toml(text: str) -> List[Finding]:
    try:
        cfg = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [Finding("KM-000", "CRITICAL", f"TOML 解析失败: {exc}", "修正 TOML 语法错误。")]

    findings: List[Finding] = []
    passkey = str(cfg.get("passkey", ""))
    if not passkey or passkey.lower() in WEAK_SECRETS or len(passkey) < 16:
        findings.append(Finding("KM-001", "CRITICAL", f"passkey 缺失或过弱（长度 {len(passkey)}），Core 与 Periphery 节点间通信易被劫持。", "设置 >= 24 位高熵随机 passkey。"))

    jwt_secret = str(cfg.get("jwt_secret", ""))
    if "jwt_secret" in cfg and (jwt_secret.lower() in WEAK_SECRETS or len(jwt_secret) < 24):
        findings.append(Finding("KM-002", "CRITICAL", "jwt_secret 强度不足，攻击者可伪造管理员会话令牌。", "生成 >= 32 字节随机十六进制/Base64 密钥。"))

    if cfg.get("ssl_enabled") is False:
        findings.append(Finding("KM-003", "HIGH", "ssl_enabled = false，Periphery 控制面未启用 TLS 加密。", "启用 ssl_enabled = true 并配置证书或隔离在内网隧道。"))

    allowed_ips = cfg.get("allowed_ips", [])
    if isinstance(allowed_ips, list) and any(str(ip).strip() in ("0.0.0.0/0", "::/0", "*") for ip in allowed_ips):
        findings.append(Finding("KM-004", "CRITICAL", "allowed_ips 包含通配网段（0.0.0.0/0 或 *），任何主机均可访问 Periphery API。", "仅放行 Komodo Core 所在固定内网 IP。"))

    if cfg.get("transparent_mode") is True:
        findings.append(Finding("KM-005", "HIGH", "启用了 transparent_mode = true，所有用户均可查看非授权资源与部署细节。", "生产环境设为 transparent_mode = false 落实最小权限。"))

    if cfg.get("enable_new_users") is True:
        findings.append(Finding("KM-006", "HIGH", "启用了 enable_new_users = true，新注册账号无需审批即可获得权限。", "设为 false 并由管理员手动审批新用户。"))

    if cfg.get("disable_confirm_dialog") is True:
        findings.append(Finding("KM-007", "MEDIUM", "启用了 disable_confirm_dialog = true，删除容器/重建堆栈等高危操作缺少二次确认。", "保持 disable_confirm_dialog = false。"))

    return findings
