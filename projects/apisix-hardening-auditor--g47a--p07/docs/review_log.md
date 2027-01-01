# Adversarial Review & V2 Remediation Log (P07)

## Reviewer
- **R4 (Security Auditors QA, subagent `c_1a4383a1ffcf55ca`)**: Flagged unscoped `key:` and `0.0.0.0/0` matching, strict registry prefix matching missing private mirrors, portless `http://etcd` URLs, and CLI error handling.

## V2 Remediations Applied & Verified
1. Scoped Admin API key and `allow_admin` rules to their respective YAML sections, matched APISIX/Ingress image tags across arbitrary private registries, and detected portless `http://` etcd endpoints.
2. Added mutually exclusive CLI flags and graceful I/O error handling (`3/3` unit tests PASS; SARIF outputs `5` findings on insecure fixture, `0` on hardened fixture).
