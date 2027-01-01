# GitLab Self-Managed CI/CD Hardening Auditor (CVE-2026-97229)

- **Batch / Slot**: `20270101-g49a` / `P05`
- **Category**: `E` | **Exploration**: `False` | **Real Demand**: `True`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Zero-dependency offline security auditor for GitLab Omnibus (`gitlab.rb`) and `.gitlab-ci.yml` configurations detecting CVE-2026-97229 vulnerable releases (19.2 < 19.2.8, 19.3 < 19.3.4, 19.4 < 19.4.2), exposed HTTP/public signup/registration posture, and unsafe CI regex/runner patterns, emitting JSON and SARIF 2.1.0.

## Public Real-Demand Evidence (2026 CVE)
- https://socprime.com/blog/cve-2026-97229-critical-gitlab-rce-vulnerability/
- https://www.rapid7.com/blog/post/etr-cve-2026-97229-critical-unauthenticated-remote-code-execution-in-gitlab/

## Reference Projects & Gap Analysis
- [GitLab Security Scanner / Trivy Misconfig](https://github.com/aquasecurity/trivy) — **Gap**: Broad container/IaC scanner that does not parse self-managed Omnibus `gitlab.rb` Ruby assignments alongside `.gitlab-ci.yml` for CVE-2026-97229 exposure.
- [Checkov](https://github.com/bridgecrewio/checkov) — **Gap**: Heavy Python framework focused on Terraform/K8s/CloudFormation rather than zero-dependency offline GitLab Omnibus + CI regex hardening audits.
- [GitLab Runner / Omnibus gitlab-ctl check-config](https://gitlab.com/gitlab-org/omnibus-gitlab) — **Gap**: Validates Ruby syntax only and requires a live Omnibus installation rather than offline CVE-2026-97229 posture auditing with SARIF 2.1.0 output.

## V2 Verified Highlights & Remediation
- Detects CVE-2026-97229 (CVSS 10.0, Oct 12 2026) vulnerable GitLab CE/EE 19.2 < 19.2.8, 19.3 < 19.3.4, and 19.4 < 19.4.2 including prerelease suffixes (-rc/-pre/-dev).
- R4 V2 hardening: quote-aware inline `#` comment stripping, duplicate-key last-write-wins resolution, whitespace-only secret detection, and prerelease semver boundary checks.
- Emits JSON and SARIF 2.1.0 with exit code 2 on findings and 0 on hardened configs.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/auditor.py samples/insecure_gitlab.rb --format sarif
```

## Review & Verification
- **Adversarial Review**: R4 (Security Auditors QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
