import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from envoy_audit import audit_envoy_config


def test_insecure_envoy_config():
    cfg = """
admin:
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 9901
static_resources:
  listeners:
    - name: ingress_http
      filter_chains:
        - filters:
            - name: envoy.filters.network.http_connection_manager
              typed_config:
                use_remote_address: false
                http_filters:
                  - name: envoy.filters.http.rbac
                    typed_config:
                      rules:
                        action: ALLOW
                        policies:
                          allow-all:
                            principals: [{any: true}]
                            permissions: [{any: true}]
  clusters:
    - name: backend
      transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          common_tls_context:
            validation_context:
              trust_chain_verification: ACCEPT_UNTRUSTED
"""
    ids = {f["id"] for f in audit_envoy_config(cfg)}
    assert {"ENV001", "ENV002", "ENV004", "ENV005", "ENV006"}.issubset(ids), ids


def test_hardened_envoy_config():
    cfg = """
admin:
  address:
    socket_address:
      address: 127.0.0.1
      port_value: 9901
static_resources:
  listeners:
    - name: ingress_https
      filter_chains:
        - transport_socket:
            name: envoy.transport_sockets.tls
            typed_config:
              common_tls_context:
                tls_params:
                  tls_minimum_protocol_version: TLSv1_3
          filters:
            - name: envoy.filters.network.http_connection_manager
              typed_config:
                use_remote_address: true
                http_filters: []
"""
    assert audit_envoy_config(cfg) == []


if __name__ == "__main__":
    test_insecure_envoy_config()
    test_hardened_envoy_config()
    print("P06 tests passed!")
