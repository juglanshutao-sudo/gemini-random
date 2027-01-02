import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from envoy_audit import audit_envoy_config


def test_raw_buffer_and_default_chain_and_or_ids():
    cfg = """
admin:
  address:
    socket_address:
      address: "0:0:0:0:0:0:0:0"
      port_value: 9901
static_resources:
  listeners:
    - name: ingress
      default_filter_chain:
        transport_socket:
          name: envoy.transport_sockets.raw_buffer
        filters:
          - name: envoy.filters.network.http_connection_manager
            typed_config:
              use_remote_address: false
              http_filters:
                - name: envoy.filters.http.rbac
                  typed_config:
                    rules:
                      action: ALLOW
                      policies:
                        open:
                          principals: [{or_ids: {ids: [{any: true}]}}]
                          permissions: [{any: true}]
  clusters:
    - name: up
      transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          common_tls_context:
            combined_validation_context:
              default_validation_context:
                trust_chain_verification: ACCEPT_UNTRUSTED
"""
    ids = {f["id"] for f in audit_envoy_config(cfg)}
    assert {"ENV001", "ENV002", "ENV004", "ENV005", "ENV006"}.issubset(ids), ids


def test_pipe_admin_and_hardened_tls():
    cfg = """
admin:
  address:
    pipe:
      path: /var/run/envoy-admin.sock
static_resources:
  listeners:
    - name: https
      filter_chains:
        - transport_socket:
            name: envoy.transport_sockets.tls
            typed_config:
              common_tls_context:
                tls_params:
                  tls_minimum_protocol_version: TLSv1_3
          filters: []
"""
    assert audit_envoy_config(cfg) == []


def test_malformed_yaml():
    res = audit_envoy_config("a: [1, 2")
    assert res and res[0]["id"] == "ENV000"


if __name__ == "__main__":
    test_raw_buffer_and_default_chain_and_or_ids()
    test_pipe_admin_and_hardened_tls()
    test_malformed_yaml()
    print("P06 V2 tests passed!")
