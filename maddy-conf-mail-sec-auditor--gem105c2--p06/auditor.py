import re
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    remediation: str


def strip_comments(text: str) -> List[str]:
    lines = []
    for raw in text.splitlines():
        out = []
        in_quote = None
        i = 0
        while i < len(raw):
            ch = raw[i]
            if in_quote:
                if in_quote == '"' and ch == "\\" and i + 1 < len(raw):
                    out.append(ch)
                    out.append(raw[i + 1])
                    i += 2
                    continue
                if ch == in_quote:
                    in_quote = None
                out.append(ch)
            else:
                if ch in ('"', "'"):
                    in_quote = ch
                    out.append(ch)
                elif ch == "#":
                    break
                else:
                    out.append(ch)
            i += 1
        s = "".join(out).strip()
        if s:
            lines.append(s)
    return lines


def extract_top_level_and_blocks(lines: List[str]) -> Tuple[str, List[Tuple[str, str]]]:
    top_lines: List[str] = []
    blocks: List[Tuple[str, str]] = []
    depth = 0
    cur_header = ""
    cur_body: List[str] = []
    for line in lines:
        opens = line.count("{")
        closes = line.count("}")
        if depth == 0:
            if opens > closes:
                cur_header = line.split("{", 1)[0].strip()
                cur_body = [line.split("{", 1)[1]]
                depth = opens - closes
            elif opens > 0 and opens == closes:
                header = line.split("{", 1)[0].strip()
                body = line.split("{", 1)[1].rsplit("}", 1)[0]
                blocks.append((header, body))
            else:
                top_lines.append(line)
        else:
            depth += opens - closes
            if depth <= 0:
                cur_body.append(line.rsplit("}", 1)[0])
                blocks.append((cur_header, "\n".join(cur_body)))
                cur_header = ""
                cur_body = []
                depth = 0
            else:
                cur_body.append(line)
    if cur_header:
        blocks.append((cur_header, "\n".join(cur_body)))
    return "\n".join(top_lines), blocks


def audit_maddy_conf(text: str) -> List[Finding]:
    lines = strip_comments(text)
    joined = "\n".join(lines)
    top_text, blocks = extract_top_level_and_blocks(lines)
    findings: List[Finding] = []

    if re.search(r"(?m)^\s*tls\s+off\b", joined):
        findings.append(Finding("MD-001", "CRITICAL", "检测到 `tls off`，邮件传输或登录会话处于明文状态。", "配置有效 TLS 证书：`tls file /etc/maddy/certs/fullchain.pem /etc/maddy/certs/privkey.pem`。"))

    if re.search(r"(?m)^\s*insecure_auth\s+yes\b", joined):
        findings.append(Finding("MD-002", "CRITICAL", "启用了 `insecure_auth yes`，允许在未加密连接上发送明文账号密码。", "设置 `insecure_auth no` 并强制 STARTTLS/TLS。"))

    has_global_tls = bool(re.search(r"(?m)^\s*tls\s+(file|acme|self_signed)\b", top_text))
    imap_exposed = False
    for header, body in blocks:
        if re.search(r"^imap\s+tcp://0\.0\.0\.0:143\b", header):
            block_has_tls = bool(re.search(r"(?m)^\s*tls\s+(file|acme|self_signed)\b", body))
            block_tls_off = bool(re.search(r"(?m)^\s*tls\s+off\b", body))
            if block_tls_off or (not block_has_tls and not has_global_tls):
                imap_exposed = True
    if imap_exposed:
        findings.append(Finding("MD-003", "HIGH", "IMAP 143 端口暴露在 0.0.0.0 且该块与全局均未配置有效 TLS。", "优先使用 `tls://0.0.0.0:993` 并配置有效证书。"))

    if re.search(r"\$\(hostname\)\s*=\s*(example\.org|example\.com|localhost)\b", joined) or re.search(r"(?m)^\s*hostname\s+(mx\.example\.org|example\.org|localhost)\b", joined):
        findings.append(Finding("MD-004", "MEDIUM", "hostname 仍为占位域名（example.org / localhost），会导致 HELO/PTR 与 TLS 校验失败。", "替换为真实可解析的 FQDN 并配置对应 rDNS。"))

    mail_blocks = [b for h, b in blocks if re.match(r"^(smtp|submission)\s+", h)]
    if mail_blocks:
        mail_body = "\n".join(mail_blocks)
        if not re.search(r"(?:^|[\s;{])(?:modify\.)?dkim\b", mail_body, re.M):
            findings.append(Finding("MD-005", "HIGH", "未检测到 DKIM 签名模块（modify.dkim），外发邮件易被拒收或伪造。", "在出站管道启用 `modify.dkim` 并发布 DNS TXT 记录。"))
        if not re.search(r"(?:^|[\s;{])(?:spf|dmarc|authorize_sender)\b", mail_body, re.M):
            findings.append(Finding("MD-006", "MEDIUM", "入站 SMTP 管道未检测到 SPF/DMARC 校验（authorize_sender / dmarc）。", "在入站 `check` 块中启用 `spf` 与 `dmarc`。"))

    sub_no_auth = False
    for header, body in blocks:
        if re.search(r"^submission\s+tcp://", header) and not re.search(r"(?m)^\s*auth\s+", body):
            sub_no_auth = True
    if sub_no_auth:
        findings.append(Finding("MD-007", "CRITICAL", "Submission 端口块内未配置 `auth` 认证，存在开放中继（Open Relay）风险。", "为 submission 块配置 `auth &local_authdb`。"))

    return findings
