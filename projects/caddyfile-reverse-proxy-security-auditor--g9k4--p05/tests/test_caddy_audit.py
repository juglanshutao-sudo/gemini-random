import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from caddy_audit import audit_caddyfile


def test_insecure_caddyfile():
    cfg = """
{
    auto_https off
    servers {
        trusted_proxies static 0.0.0.0/0
    }
}
http://api.example.com {
    tls internal
    file_server browse
    reverse_proxy https://backend.internal:8443 {
        transport http {
            tls_insecure_skip_verify
        }
    }
}
"""
    ids = {f.rule_id for f in audit_caddyfile(cfg)}
    for expected in ["CAD001", "CAD002", "CAD003", "CAD004", "CAD005", "CAD006", "CAD009", "CAD010"]:
        assert expected in ids, f"Missing {expected} in {ids}"


def test_hardened_caddyfile():
    cfg = """
api.example.com {
    header Strict-Transport-Security "max-age=31536000; includeSubDomains"
    reverse_proxy https://backend.internal:8443 {
        header_up Host {upstream_hostport}
    }
}
"""
    assert audit_caddyfile(cfg) == []
