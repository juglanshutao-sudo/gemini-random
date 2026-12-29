# Offline OpenSSH sshd_config Security Hardening Auditor CLI

- **Project ID**: `ssh-config-sec-auditor--gem2a4c--p05`
- **Batch**: `20261230-gem-2a4c` (`P05`, Category `C`)
- **Entrypoint**: `ssh_audit.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Zero-dependency offline CLI auditing OpenSSH sshd_config files under exact first-match-wins semantics, Match blocks, inline comments, and deprecated cipher/MAC/KEX algorithms with CI exit codes and JSON output.

## Real Demand Evidence
DevOps/SRE teams routinely misconfigure OpenSSH first-match-wins ordering and legacy CBC/SHA1 algorithms in hardened Linux images (Mozilla OpenSSH Guidelines & CIS Linux Benchmark).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer B flagged CRITICAL false positive on OpenSSH '-' removal operator (e.g. Ciphers -aes128-cbc), unstripped inline # comments/quotes, and partial Match-block auditing.
- **V3**: Fixed '-' removal handling, implemented quote-aware inline comment stripping, unified global & Match-block auditing with duplicate Match merging, and passed 4/4 regression self-tests.

## Authoritative References
- [OpenSSH sshd_config(5) Manual Page](https://man.openbsd.org/sshd_config)
- [Mozilla Infosec OpenSSH Hardening Guidelines](https://infosec.mozilla.org/guidelines/openssh)
- [ssh-audit Reference Project](https://github.com/jtesta/ssh-audit)
