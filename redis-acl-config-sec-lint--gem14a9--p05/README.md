# Zero-Dependency Redis redis.conf & ACL Security Policy Auditor

- **Project ID**: `redis-acl-config-sec-lint--gem14a9--p05`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P05` | **Category**: `C (工程审计与开发工具)`
- **Entrypoint**: `redis_sec_lint.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Zero-dependency Python CLI auditing redis.conf against 7 CIS Redis Benchmark security rules (RDS-001..RDS-007) with last-directive-wins effective state tracking for bind/protected-mode/requirepass/ACL users, broad privilege detection (+@all, allcommands, allkeys, +@admin, +@dangerous), aclfile alerts, and all 9 high-risk command checks.

## Real-Demand Evidence

Platform and security teams routinely ship Redis in containers/VMs where default bind 0.0.0.0, disabled protected-mode, nopass default ACLs, or exposed FLUSHALL/CONFIG commands cause production compromises; teams need an offline CI linter for redis.conf before deployment.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `redis_sec_lint.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Implemented last-directive-wins effective state for bind, protected-mode, requirepass (handling requirepass "" clear), and user ACL overrides; extended RDS-004 to catch allcommands/allkeys/+@admin/+@dangerous; added RDS-007 for un-audited aclfile; enforced all 9 DANGEROUS_COMMANDS requiring empty-string disable.

## Authoritative References

- [Redis Official Documentation — Redis Security & ACLs](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)
- [Redis Official Documentation — Access Control Lists (ACL)](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/)
- [CIS Redis Benchmark](https://www.cisecurity.org/benchmark/redis)
