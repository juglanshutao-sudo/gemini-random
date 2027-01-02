# OpenBao insecure deployment
# image: quay.io/openbao/openbao:2.6.1
openbao_version = "2.6.1"
disable_mlock = true
raw_storage_endpoint = true
BAO_DEV_ROOT_TOKEN_ID = "root-dev-token"

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = 1
}
