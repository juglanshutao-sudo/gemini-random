#!/usr/bin/env python3
"""Offline security configuration auditor for Radarr (Movie Collection PVR) config.xml."""
import argparse
import json
import re
import xml.etree.ElementTree as ET

APP_NAME = "Radarr"
DEFAULT_PORT = 7878
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def audit_xml(xml_text: str) -> dict:
    findings = []
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml_text, re.I):
        return {
            "app": APP_NAME,
            "score": 0,
            "status": "REJECTED_DTD",
            "finding_count": 1,
            "findings": [{
                "id": "XML-001",
                "severity": "CRITICAL",
                "rule": "XmlSecurity",
                "message": "XML contains DOCTYPE/ENTITY declarations; rejected to prevent XXE/entity-expansion attacks.",
                "remediation": "Strip DOCTYPE/ENTITY declarations from config.xml.",
            }],
        }
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return {
            "app": APP_NAME,
            "score": 0,
            "status": "PARSE_ERROR",
            "finding_count": 1,
            "findings": [{"id": "XML-000", "severity": "CRITICAL", "message": f"Invalid XML: {exc}"}],
        }

    if root.tag != "Config":
        return {
            "app": APP_NAME,
            "score": 0,
            "status": "INVALID_ROOT",
            "finding_count": 1,
            "findings": [{
                "id": "XML-002",
                "severity": "CRITICAL",
                "rule": "XmlSchema",
                "message": f"Unexpected root element <{root.tag}>; expected <Config> for {APP_NAME} config.xml.",
                "remediation": "Provide a valid config.xml with a <Config> root element.",
            }],
        }

    def get_val(tag, default=""):
        el = root.find(tag)
        return (el.text or "").strip() if el is not None else default

    auth_method = get_val("AuthenticationMethod", "None")
    auth_req = get_val("AuthenticationRequired", "Enabled")
    bind_addr = get_val("BindAddress", "*")
    api_key = get_val("ApiKey", "")
    enable_ssl = get_val("EnableSsl", "False").lower() == "true"
    ssl_cert_pwd = get_val("SslCertPassword", "")
    log_level = get_val("LogLevel", "info").lower()
    url_base = get_val("UrlBase", "")
    port = get_val("Port", str(DEFAULT_PORT))
    analytics = get_val("AnalyticsEnabled", "True").lower() == "true"
    update_mech = get_val("UpdateMechanism", "BuiltIn")
    branch = get_val("Branch", "main")

    if auth_method.lower() == "none":
        findings.append({"id": "ARR-001", "severity": "CRITICAL", "rule": "AuthenticationMethod", "message": f"{APP_NAME} authentication is disabled (None); unauthenticated callers can access API and movie library and download controls.", "remediation": "Set <AuthenticationMethod>Forms</AuthenticationMethod> or External behind an authenticating reverse proxy."})
    elif auth_method.lower() == "basic":
        findings.append({"id": "ARR-002", "severity": "MEDIUM", "rule": "AuthenticationMethod", "message": "HTTP Basic auth sends credentials on every request; ensure strict HTTPS termination.", "remediation": "Prefer Forms or External SSO auth over TLS."})

    if auth_req.lower() == "disabledforlocaladdresses" and bind_addr.lower() not in LOOPBACK_HOSTS:
        findings.append({"id": "ARR-003", "severity": "HIGH", "rule": "AuthenticationRequired", "message": f"AuthenticationRequired is DisabledForLocalAddresses while BindAddress is non-loopback ({bind_addr}); LAN/Docker bridge/proxy traffic may bypass auth.", "remediation": "Set <AuthenticationRequired>Enabled</AuthenticationRequired> or restrict BindAddress to 127.0.0.1."})

    if bind_addr in ("*", "0.0.0.0", "::") and not enable_ssl:
        findings.append({"id": "ARR-004", "severity": "HIGH", "rule": "BindAddress", "message": f"Listening on all interfaces ({bind_addr}) on port {port} without SSL enabled.", "remediation": "Bind to 127.0.0.1 behind a TLS reverse proxy or enable SSL."})

    if not re.fullmatch(r"[0-9a-fA-F]{32,}", api_key) or len(set(api_key.lower())) < 6:
        findings.append({"id": "ARR-005", "severity": "CRITICAL", "rule": "ApiKey", "message": "ApiKey is missing, not a >=32-char hexadecimal token, or has dangerously low entropy.", "remediation": "Regenerate a 32-character cryptographically random hex API key."})

    if enable_ssl and not ssl_cert_pwd:
        findings.append({"id": "ARR-006", "severity": "MEDIUM", "rule": "SslCertPassword", "message": "SSL is enabled with an empty SslCertPassword.", "remediation": "Protect PKCS#12 certificate or terminate TLS at reverse proxy."})

    if log_level in ("trace", "debug"):
        findings.append({"id": "ARR-007", "severity": "LOW", "rule": "LogLevel", "message": f"Verbose LogLevel ({log_level}) may leak {APP_NAME} API keys, URLs, or headers into log files.", "remediation": "Set <LogLevel>info</LogLevel> in production."})

    if analytics:
        findings.append({"id": "ARR-008", "severity": "INFO", "rule": "AnalyticsEnabled", "message": "Telemetry/AnalyticsEnabled is True.", "remediation": "Set <AnalyticsEnabled>False</AnalyticsEnabled> if strict privacy is desired."})

    if update_mech.lower() == "builtin" and branch.lower() in ("develop", "nightly"):
        findings.append({"id": "ARR-009", "severity": "MEDIUM", "rule": "Branch", "message": f"Running unstable branch '{branch}' with BuiltIn auto-updater.", "remediation": "Use stable branch or pin container image digests with UpdateMechanism=Docker."})

    if url_base and not url_base.startswith("/"):
        findings.append({"id": "ARR-010", "severity": "LOW", "rule": "UrlBase", "message": f"UrlBase '{url_base}' does not start with '/', which may break reverse-proxy routing.", "remediation": "Prefix UrlBase with '/' (e.g. /" + APP_NAME.lower() + ")."})

    penalties = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5, "INFO": 1}
    score = max(0, 100 - sum(penalties.get(f["severity"], 0) for f in findings))
    return {
        "app": APP_NAME,
        "port": port,
        "bind_address": bind_addr,
        "auth_method": auth_method,
        "score": score,
        "finding_count": len(findings),
        "findings": findings,
    }


def self_test():
    insecure = f"""<Config>
      <BindAddress>*</BindAddress>
      <Port>7878</Port>
      <EnableSsl>False</EnableSsl>
      <ApiKey>changeme</ApiKey>
      <AuthenticationMethod>None</AuthenticationMethod>
      <AuthenticationRequired>DisabledForLocalAddresses</AuthenticationRequired>
      <LogLevel>trace</LogLevel>
      <Branch>nightly</Branch>
      <UpdateMechanism>BuiltIn</UpdateMechanism>
      <AnalyticsEnabled>True</AnalyticsEnabled>
      <UrlBase>radarr</UrlBase>
    </Config>"""
    r_bad = audit_xml(insecure)
    assert r_bad["score"] <= 20 and r_bad["finding_count"] >= 7, f"Unexpected bad report: {r_bad}"

    hardened = f"""<Config>
      <BindAddress>127.0.0.1</BindAddress>
      <Port>7878</Port>
      <EnableSsl>False</EnableSsl>
      <ApiKey>9f86d081884c7d659a2feaa0c55ad015</ApiKey>
      <AuthenticationMethod>Forms</AuthenticationMethod>
      <AuthenticationRequired>Enabled</AuthenticationRequired>
      <LogLevel>info</LogLevel>
      <Branch>main</Branch>
      <UpdateMechanism>Docker</UpdateMechanism>
      <AnalyticsEnabled>False</AnalyticsEnabled>
      <UrlBase>/radarr</UrlBase>
    </Config>"""
    r_good = audit_xml(hardened)
    assert r_good["score"] == 100 and r_good["finding_count"] == 0, f"Unexpected good report: {r_good}"

    r_dtd = audit_xml("<!DOCTYPE foo [<!ENTITY xxe 'boom'>]><Config/>")
    assert r_dtd["status"] == "REJECTED_DTD"
    r_root = audit_xml("<Other><BindAddress>127.0.0.1</BindAddress></Other>")
    assert r_root["status"] == "INVALID_ROOT"
    r_weak_hex = audit_xml(hardened.replace("9f86d081884c7d659a2feaa0c55ad015", "a" * 32))
    assert any(f["id"] == "ARR-005" for f in r_weak_hex["findings"])
    r_lan_bypass = audit_xml(hardened.replace("127.0.0.1", "192.168.1.50").replace("Enabled", "DisabledForLocalAddresses"))
    assert any(f["id"] == "ARR-003" for f in r_lan_bypass["findings"])
    r_err = audit_xml("<Config><Broken>")
    assert r_err["status"] == "PARSE_ERROR"
    print(f"{APP_NAME} AUDITOR SELF-TEST PASS: insecure_score={r_bad['score']} ({r_bad['finding_count']} findings), hardened_score={r_good['score']}")


def main():
    ap = argparse.ArgumentParser(description=f"Audit {APP_NAME} config.xml for security misconfigurations.")
    ap.add_argument("config", nargs="?", help="Path to config.xml")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide path to config.xml or --self-test")
    with open(args.config, "r", encoding="utf-8") as fh:
        res = audit_xml(fh.read())
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
