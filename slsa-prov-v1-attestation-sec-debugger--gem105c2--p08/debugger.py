import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    remediation: str


HEX_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
HEX_SHA512 = re.compile(r"^[0-9a-fA-F]{128}$")
HEX_GIT_SHA = re.compile(r"^[0-9a-fA-F]{40}$")


def debug_slsa_v1(text: str) -> List[Finding]:
    findings: List[Finding] = []
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        return [Finding("SLSA-000", "CRITICAL", f"JSON 解析失败: {exc.msg}", "提供合法 in-toto Statement JSON。")]
    if not isinstance(doc, dict):
        return [Finding("SLSA-000", "CRITICAL", "根节点必须为 JSON 对象。", "提供合法 Statement 对象。")]

    if doc.get("_type") != "https://in-toto.io/Statement/v1":
        findings.append(Finding("SLSA-001", "HIGH", f"_type 应为 https://in-toto.io/Statement/v1，当前为 {doc.get('_type')!r}。", "升级为 in-toto Statement v1。"))

    if doc.get("predicateType") != "https://slsa.dev/provenance/v1":
        findings.append(Finding("SLSA-002", "CRITICAL", f"predicateType 应为 https://slsa.dev/provenance/v1，当前为 {doc.get('predicateType')!r}。", "使用 SLSA Provenance v1.0 规范。"))

    subjects = doc.get("subject")
    if not isinstance(subjects, list) or not subjects:
        findings.append(Finding("SLSA-003", "CRITICAL", "subject 列表缺失或为空，无法绑定产物摘要。", "为每个构建产物提供 name 与 sha256/sha512 digest。"))
    else:
        for idx, sub in enumerate(subjects):
            dig = sub.get("digest", {}) if isinstance(sub, dict) else {}
            sha256 = dig.get("sha256", "") if isinstance(dig, dict) else ""
            sha512 = dig.get("sha512", "") if isinstance(dig, dict) else ""
            if not (HEX_SHA256.match(str(sha256)) or HEX_SHA512.match(str(sha512))):
                findings.append(Finding("SLSA-004", "CRITICAL", f"subject[{idx}] 缺少合法的 SHA-256 (64 hex) 或 SHA-512 (128 hex) 摘要。", "计算并写入产物强哈希摘要，避免 md5/sha1。"))

    pred = doc.get("predicate", {})
    if not isinstance(pred, dict):
        findings.append(Finding("SLSA-005", "CRITICAL", "predicate 必须为对象。", "补充 buildDefinition 与 runDetails。"))
        return findings

    bdef = pred.get("buildDefinition", {})
    if not isinstance(bdef, dict):
        bdef = {}
    btype = str(bdef.get("buildType", ""))
    try:
        parsed_bt = urlparse(btype)
        if parsed_bt.scheme != "https" or not parsed_bt.netloc:
            findings.append(Finding("SLSA-006", "HIGH", f"buildDefinition.buildType 必须为 HTTPS URI，当前为 {btype!r}。", "使用版本化的 HTTPS buildType URI。"))
    except ValueError:
        findings.append(Finding("SLSA-006", "HIGH", f"buildDefinition.buildType 格式非法: {btype!r}", "修正为合法 HTTPS URI。"))

    deps = bdef.get("resolvedDependencies", [])
    if isinstance(deps, list):
        for idx, dep in enumerate(deps):
            if not isinstance(dep, dict):
                continue
            dig = dep.get("digest", {})
            git_c = dig.get("gitCommit", "") if isinstance(dig, dict) else ""
            s256 = dig.get("sha256", "") if isinstance(dig, dict) else ""
            if not (HEX_GIT_SHA.match(str(git_c)) or HEX_SHA256.match(str(s256))):
                findings.append(Finding("SLSA-007", "HIGH", f"resolvedDependencies[{idx}] 未锁定不可变摘要（40位 gitCommit 或 sha256），存在可变分支/标签投毒风险。", "将依赖锁定到完整 commit SHA 或 sha256 摘要。"))

    rdet = pred.get("runDetails", {})
    if not isinstance(rdet, dict):
        rdet = {}
    builder = rdet.get("builder", {})
    bid = builder.get("id", "") if isinstance(builder, dict) else ""
    try:
        parsed_bid = urlparse(str(bid))
        if parsed_bid.scheme != "https" or not parsed_bid.netloc:
            findings.append(Finding("SLSA-008", "CRITICAL", f"runDetails.builder.id 必须为可信 HTTPS 构建器 URI，当前为 {bid!r}。", "设置受控隔离构建平台 URI。"))
    except ValueError:
        findings.append(Finding("SLSA-008", "CRITICAL", f"runDetails.builder.id 格式非法: {bid!r}", "修正为合法 HTTPS URI。"))

    meta = rdet.get("metadata", {})
    if isinstance(meta, dict):
        st, fn = meta.get("startedOn"), meta.get("finishedOn")
        if st and fn:
            try:
                t0 = datetime.fromisoformat(str(st).replace("Z", "+00:00"))
                t1 = datetime.fromisoformat(str(fn).replace("Z", "+00:00"))
                if t0.tzinfo is None or t1.tzinfo is None:
                    findings.append(Finding("SLSA-010", "MEDIUM", "startedOn / finishedOn 缺少 RFC3339 时区偏移（如 Z 或 +00:00）。", "使用带时区的 ISO-8601 UTC 时间戳。"))
                elif t1 < t0:
                    findings.append(Finding("SLSA-009", "MEDIUM", f"finishedOn ({fn}) 早于 startedOn ({st})，时间戳存在时钟倒挂或篡改。", "同步构建器 NTP 时钟并校验时间顺序。"))
            except ValueError:
                findings.append(Finding("SLSA-010", "MEDIUM", "startedOn / finishedOn 不是合法 RFC3339 时间戳。", "使用 ISO-8601 UTC 时间戳。"))

    return findings
