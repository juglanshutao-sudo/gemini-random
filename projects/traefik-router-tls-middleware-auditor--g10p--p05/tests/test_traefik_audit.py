import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from traefik_audit import audit_traefik_config


def test_insecure_and_lowercase_keys():
    cfg = """
api:
  insecure: true
providers:
  docker: {}
entrypoints:
  web:
    address: ":80/tcp"
    forwardedheaders:
      insecure: true
    http:
      redirections:
        entrypoint:
          to: ""
          scheme: http
tls:
  options:
    default:
      minVersion: VersionTLS10
http:
  middlewares:
    cors-mw:
      headers:
        accessControlAllowOriginListRegex: [".*"]
        accessControlAllowCredentials: true
  serversTransports:
    up:
      insecureSkipVerify: true
serverstransport:
  insecureskipverify: true
"""
    ids = {f["id"] for f in audit_traefik_config(cfg)}
    assert {"TRF001", "TRF002", "TRF003", "TRF004", "TRF005", "TRF006", "TRF007", "TRF008"}.issubset(ids), ids


def test_malformed_yaml_does_not_crash():
    res = audit_traefik_config("a: [1, 2")
    assert res and res[0]["id"] == "TRF000"


def test_hardened_traefik_config():
    cfg = """
api:
  insecure: false
providers:
  docker:
    exposedByDefault: false
entryPoints:
  web:
    address: ":80"
    http:
      redirections:
        entryPoint:
          to: websecure
          scheme: https
tls:
  options:
    default:
      minVersion: VersionTLS13
"""
    assert audit_traefik_config(cfg) == []


if __name__ == "__main__":
    test_insecure_and_lowercase_keys()
    test_malformed_yaml_does_not_crash()
    test_hardened_traefik_config()
    print("P05 V2 tests passed!")
