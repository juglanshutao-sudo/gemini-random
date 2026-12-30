import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from traefik_audit import audit_traefik_config


def test_insecure_traefik_config():
    cfg = """
api:
  insecure: true
providers:
  docker: {}
entryPoints:
  web:
    address: ":80"
    forwardedHeaders:
      insecure: true
tls:
  options:
    default:
      minVersion: VersionTLS10
http:
  middlewares:
    cors-mw:
      headers:
        accessControlAllowOriginList: ["*"]
        accessControlAllowCredentials: true
serversTransport:
  insecureSkipVerify: true
"""
    ids = {f["id"] for f in audit_traefik_config(cfg)}
    assert {"TRF001", "TRF002", "TRF003", "TRF004", "TRF005", "TRF006", "TRF007"}.issubset(ids), ids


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
    test_insecure_traefik_config()
    test_hardened_traefik_config()
    print("P05 tests passed!")
