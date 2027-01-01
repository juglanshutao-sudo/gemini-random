import re
from dataclasses import dataclass
from typing import Dict, List
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    remediation: str


WEAK_CODES = {"", "123456", "password", "siyuan", "admin", "changeme", "test", "000000"}


def parse_dotenv(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if val and val[0] in ("'", '"'):
            q = val[0]
            chars: List[str] = []
            i = 1
            while i < len(val):
                ch = val[i]
                if q == '"' and ch == "\\" and i + 1 < len(val):
                    nxt = val[i + 1]
                    if nxt in ('"', "\\"):
                        chars.append(nxt)
                        i += 2
                        continue
                if ch == q:
                    break
                chars.append(ch)
                i += 1
            val = "".join(chars)
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        env[key] = val
    return env


def audit_siyuan_env(text: str) -> List[Finding]:
    env = parse_dotenv(text)
    findings: List[Finding] = []
    code = env.get("SIYUAN_ACCESS_AUTH_CODE", "")
    if not code:
        findings.append(Finding("SY-001", "CRITICAL", "未配置 SIYUAN_ACCESS_AUTH_CODE，公网或局域网访问将无认证暴露全部笔记与工作空间。", "设置不少于 16 位高熵随机口令。"))
    elif code.lower() in WEAK_CODES or len(code) < 12:
        findings.append(Finding("SY-002", "HIGH", f"SIYUAN_ACCESS_AUTH_CODE 强度不足（长度 {len(code)} 或使用常见弱口令）。", "更换为 >= 16 位包含大小写字母与数字的随机密钥。"))

    bypass = env.get("SIYUAN_ACCESS_AUTH_CODE_BYPASS", "").lower()
    if bypass in ("true", "1", "yes"):
        findings.append(Finding("SY-003", "CRITICAL", "启用了 SIYUAN_ACCESS_AUTH_CODE_BYPASS=true，访问鉴权码将被绕过。", "立即移除或设为 false。"))

    if env.get("PUID", "") == "0":
        findings.append(Finding("SY-004", "HIGH", "容器以 PUID=0 (root) 运行，存在宿主机挂载卷提权风险。", "改用非特权用户（如 PUID=1000, PGID=1000）。"))

    bind = env.get("SIYUAN_BIND_ADDR", env.get("SIYUAN_LISTEN", ""))
    if bind.startswith("0.0.0.0") or bind.startswith("[::]"):
        findings.append(Finding("SY-005", "MEDIUM", f"服务直接监听 {bind}，建议仅绑定 127.0.0.1 并经由反向代理提供 TLS。", "改为 127.0.0.1:6806 并在前侧部署 HTTPS 反向代理。"))

    pub_url = env.get("SIYUAN_PUBLIC_URL", "")
    if pub_url:
        try:
            parsed = urlparse(pub_url)
            if not parsed.scheme or not parsed.hostname:
                findings.append(Finding("SY-007", "MEDIUM", f"SIYUAN_PUBLIC_URL 格式非法: {pub_url}", "修正为合法 https:// 域名。"))
            elif parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
                findings.append(Finding("SY-006", "HIGH", f"公开访问地址 {pub_url} 使用明文 HTTP，鉴权码与同步数据可被窃听。", "启用 HTTPS (TLS 1.2+)。"))
        except ValueError:
            findings.append(Finding("SY-007", "MEDIUM", f"SIYUAN_PUBLIC_URL 格式非法: {pub_url}", "修正为合法 https:// 域名。"))

    return findings
