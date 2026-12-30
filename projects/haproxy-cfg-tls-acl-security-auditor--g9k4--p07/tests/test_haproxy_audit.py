import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from haproxy_audit import audit_haproxy


def test_v2_order_independent_and_octal_mode():
    cfg = """
global
    stats socket /run/haproxy/admin.sock mode 0600 level admin
    ssl-default-bind-options no-tlsv11 no-tlsv10 no-sslv3
defaults
    timeout http-request 10s
    timeout client 30s
    timeout server 30s
frontend f
    stats enable
    stats http-request auth
"""
    assert audit_haproxy(cfg) == []


def test_v2_timeout_zero_and_tcp_admin():
    cfg = """
global
    stats socket ipv4@0.0.0.0:9999 level admin
defaults
    timeout http-request 0
    timeout client 0s
    timeout server 0ms
frontend f
    stats admin if TRUE
"""
    ids = {f.rule_id for f in audit_haproxy(cfg)}
    for exp in ["HAP006", "HAP008", "HAP009", "HAP010"]:
        assert exp in ids
