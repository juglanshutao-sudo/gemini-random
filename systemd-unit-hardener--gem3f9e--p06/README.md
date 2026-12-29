# Offline Linux systemd .service Security & Reliability Auditor CLI (`systemd-unit-hardener--gem3f9e--p06`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P06` · **Category**: `C`
- **Entrypoint**: `systemd_audit.py` · **Independent Reviews**: `1`

## Overview
Zero-dependency Python CLI scoring systemd .service unit exposure (0–10) against privilege isolation directives (User/DynamicUser, NoNewPrivileges, ProtectSystem, ProtectHome, PrivateTmp) and unsafe ExecStart patterns.

## Real-World Demand Evidence
Real-world engineering demand: Linux services deployed via custom systemd units routinely run as root without ProtectSystem/NoNewPrivileges or fail silently without Restart=on-failure; offline pre-deploy auditing catches sandboxing regressions before host rollout.

## Independent Audit & V3 Iteration
Reviewer B caught 2 MAJOR bugs: missing backslash line-continuation joining and ignored systemd ExecStart= drop-in reset semantics, plus Type=oneshot false positive on SYS006 and missed ExecStartPre chmod 0777; all fixed in V3 with 3/3 regression tests.

## References
- [systemd.exec(5) Official Execution Environment Configuration Manual](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
- [systemd-analyze security Official Documentation](https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html)
- [CIS Distribution Independent Linux Benchmark](https://www.cisecurity.org/benchmark/distribution_independent_linux)
