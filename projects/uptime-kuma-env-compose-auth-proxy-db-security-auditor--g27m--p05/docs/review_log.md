# Security Red-Team Review & V2 Remediation Log (P05)

- **Reviewer**: R4b (Independent Security Red-Team).
- **V2 Remediations**: Added quote-aware inline `#` comment stripping, YAML flow-list & `env_file` dict parsing, multi-service `network_mode`/`pid`/`ipc`/`uts`/`security_opt` accumulation, corrected Compose-over-`.env` precedence, `@sha256:` digest support, `-dev`/`-nightly` prerelease ordering, `CAP_` prefix normalization, `podman.sock`/`containerd.sock` detection, `0.0.0.0/0` trust-proxy detection, and exact container port `3001` matching.
