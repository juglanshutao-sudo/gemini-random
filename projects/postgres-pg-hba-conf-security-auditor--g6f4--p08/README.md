# PostgreSQL pg_hba.conf & postgresql.conf Security Auditor CLI

- **Batch**: `20261230-g6f4` | **Slot**: `P08` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/pg_hba_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
PostgreSQL authentication and network hardening auditor checking pg_hba.conf for trust/md5/password auth, wildcard CIDRs, hostnogssenc/unencrypted host rules, rule shadowing, and postgresql.conf exposure.

## Core Mechanism
Full pg_hba parser supporting 6-column IP+netmask syntax, non-canonical /0 CIDRs, hostnogssenc, include/include_dir directives, replication exclusion from 'all' shadowing, and postgresql.conf boolean synonyms.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies 6-column IP+netmask parsing, non-canonical /0 CIDR detection, hostnogssenc flagging, replication non-shadowing, and postgresql.conf ssl=off / listen_addresses='*' detection.

## Verified Real-World Demand Evidence
- https://github.com/coollabsio/coolify/issues/6353
- https://github.com/zalando/postgres-operator/issues/2734
- https://github.com/bitnami/charts/issues/25576

## Verified References
- https://github.com/hrodrig/hbactl
- https://github.com/hexacluster/pgdsat
- https://github.com/glueck-it/pg-harden
- https://github.com/bde-labs/pg-hba-scan
