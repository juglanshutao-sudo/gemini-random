import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from haproxy_audit import audit_haproxy


def test_insecure_haproxy():
    cfg = """
global
    stats socket /run/haproxy/admin.sock level admin
    ssl-default-bind-options ssl-min-ver TLSv1.0
defaults
    mode http
    no option http-use-htx
    option accept-invalid-http-request
frontend https_in
    bind *:443 ssl crt /etc/ssl/site.pem allow-0rtt
    stats enable
backend app
    server s1 10.0.0.2:443 ssl verify none
"""
    ids = {f.rule_id for f in audit_haproxy(cfg)}
    for exp in ["HAP001", "HAP002", "HAP003", "HAP004", "HAP005", "HAP006", "HAP007", "HAP008", "HAP009"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_hardened_haproxy():
    cfg = """
global
    stats socket /run/haproxy/admin.sock mode 600 level admin
    ssl-default-bind-options ssl-min-ver TLSv1.2
defaults
    mode http
    timeout http-request 10s
    timeout client 30s
    timeout server 30s
frontend https_in
    bind *:443 ssl crt /etc/ssl/site.pem
backend app
    server s1 10.0.0.2:443 ssl verify required ca-file /etc/ssl/ca.pem
"""
    assert audit_haproxy(cfg) == []
