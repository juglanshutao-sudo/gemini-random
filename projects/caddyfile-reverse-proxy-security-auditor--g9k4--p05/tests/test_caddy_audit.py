import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from caddy_audit import audit_caddyfile


def test_v2_bypasses_caught():
    cfg = """
{
    admin 0.0.0.0:2019
}
site-a.example.com {
    header Strict-Transport-Security "max-age=0"
    file_server {
        browse
    }
}
site-b.example.com {
    reverse_proxy {http.request.header.X-Target}
}
"""
    ids = {f.rule_id for f in audit_caddyfile(cfg)}
    for exp in ["CAD011", "CAD005", "CAD008", "CAD010"]:
        assert exp in ids, f"Missing {exp} in {ids}"


def test_hardened_caddyfile():
    cfg = """
api.example.com {
    header Strict-Transport-Security "max-age=31536000; includeSubDomains"
    header Content-Security-Policy "default-src 'self' #not-a-comment"
    reverse_proxy https://backend.internal:8443 {
        header_up Host {upstream_hostport}
    }
}
"""
    assert audit_caddyfile(cfg) == []
