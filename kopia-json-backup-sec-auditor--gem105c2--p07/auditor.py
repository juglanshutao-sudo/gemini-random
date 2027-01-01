import json
from dataclasses import dataclass
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    remediation: str


def audit_kopia_json(text: str) -> List[Finding]:
    findings: List[Finding] = []
    try:
        cfg = json.loads(text)
    except json.JSONDecodeError as exc:
        return [Finding("KP-000", "CRITICAL", f"JSON 语法解析失败: {exc.msg}", "修正为合法 JSON 配置文件。")]
    if not isinstance(cfg, dict):
        return [Finding("KP-000", "CRITICAL", "配置根节点必须为 JSON 对象。", "确保配置为键值对对象。")]

    if cfg.get("insecureSkipVerify") is True:
        findings.append(Finding("KP-001", "CRITICAL", "启用了 insecureSkipVerify=true，备份传输易遭中间人攻击。", "移除 insecureSkipVerify 并校验服务端证书指纹。"))

    if cfg.get("disableTLS") is True:
        findings.append(Finding("KP-002", "CRITICAL", "启用了 disableTLS=true，Kopia Server 通信未加密。", "设为 false 并提供 tlsCertFile / tlsKeyFile。"))

    listen = str(cfg.get("listenAddress", ""))
    if listen.startswith("0.0.0.0") or listen.startswith(":") or listen.startswith("[::]"):
        if not (cfg.get("tlsCertFile") and cfg.get("tlsKeyFile")):
            findings.append(Finding("KP-003", "HIGH", f"服务端监听 {listen} 但未配置 tlsCertFile/tlsKeyFile。", "配置 TLS 证书或仅监听 127.0.0.1。"))

    if cfg.get("enableActions") is True:
        findings.append(Finding("KP-004", "HIGH", "启用了 enableActions=true，快照钩子可执行任意宿主机命令（RCE 放大面）。", "非必要时关闭 enableActions，或严格限制可执行脚本权限。"))

    if str(cfg.get("encryption", "")).upper() == "NONE":
        findings.append(Finding("KP-005", "CRITICAL", "仓库加密模式设为 NONE，备份快照以明文存储。", "切换为 AES256-GCM-HMAC-SHA256 或 CHACHA20-POLY1305-HMAC-SHA256。"))

    storage = cfg.get("storage", {})
    if isinstance(storage, dict):
        s_cfg = storage.get("config", {})
        if isinstance(s_cfg, dict) and (s_cfg.get("secretAccessKey") or s_cfg.get("password")):
            findings.append(Finding("KP-006", "HIGH", "配置文件中明文硬编码了存储凭证（secretAccessKey/password）。", "改用环境变量、IAM 角色或系统密钥环注入凭证。"))

    if cfg.get("ui") is True and not (cfg.get("htpasswdFile") or cfg.get("serverUsername")):
        findings.append(Finding("KP-007", "CRITICAL", "启用了 Web UI 但未配置 htpasswdFile 或 serverUsername 认证。", "配置 htpasswdFile 或服务端认证账号。"))

    return findings
