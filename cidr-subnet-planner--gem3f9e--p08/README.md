# Offline IPv4 CIDR / VLSM Subnet Planner & Overlap Auditor (`cidr-subnet-planner--gem3f9e--p08`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P08` · **Category**: `C`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
Browser-based unsigned 32-bit IPv4 VLSM subnet allocator and multi-CIDR overlap/canonicality auditor supporting /0–/32 edge boundaries without signed-integer overflow.

## Real-World Demand Evidence
Real-world engineering demand: Cloud VPC/Kubernetes architects routinely need offline VLSM subnet packing and CIDR overlap verification before applying Terraform/AWS VPC peering changes to avoid irreversible IP space collisions.

## Independent Audit & V3 Iteration
Reviewer B verified unsigned 32-bit /0, /31, /32 arithmetic and caught 1 MAJOR DOM XSS vulnerability via unescaped innerHTML on subnet names/CIDRs; V3 added escapeHtml() sanitization and strict integer/octet validation.

## References
- [RFC 4632: Classless Inter-domain Routing (CIDR)](https://datatracker.ietf.org/doc/html/rfc4632)
- [RFC 3021: Using 31-Bit Prefixes on IPv4 Point-to-Point Links](https://datatracker.ietf.org/doc/html/rfc3021)
- [Visual Subnet Calculator (davidc.net)](https://www.davidc.net/sites/default/subnets/subnets.html)
