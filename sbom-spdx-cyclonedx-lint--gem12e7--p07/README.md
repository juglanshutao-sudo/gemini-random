# P07 · SBOM (SPDX 2.3 & CycloneDX 1.5) Supply-Chain & NTIA Minimum-Elements Linter

- **Project ID**: `sbom-spdx-cyclonedx-lint--gem12e7--p07`
- **Batch**: `20261230-gem-12e7` | **Category**: `C (工程审计与开发工具)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `sbom_lint.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Software supply-chain compliance (US EO 14028 / NTIA Minimum Elements / EU CRA) requires automated CI verification of SPDX and CycloneDX SBOM completeness, PURLs, cryptographic hashes, supplier identity, and copyleft license policies.

## Overview
Zero-dependency Python SBOM quality & compliance auditor validating SPDX 2.3 and CycloneDX 1.5 JSON documents against NTIA minimum elements, PURL coverage, SHA-256/512 checksums, supplier metadata, CycloneDX 1.5 tool formats, and tokenized SPDX compound license expressions.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `sbom_lint.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Tokenized compound SPDX license expressions (e.g., MIT OR GPL-3.0-only) to catch strong copyleft without false-positiving LGPL; added NTIA supplier check (SBOM-007), CycloneDX 1.5 object-format metadata.tools support, and SPDX licenseConcluded/licenseDeclared fallback.

## Authoritative References
- [NTIA (2021) The Minimum Elements For a Software Bill of Materials (SBOM)](https://www.ntia.gov/report/2021/minimum-elements-software-bill-materials-sbom)
- [SPDX Specification v2.3 (ISO/IEC 5962:2021)](https://spdx.github.io/spdx-spec/v2.3/)
- [OWASP CycloneDX v1.5 Specification](https://cyclonedx.org/docs/1.5/json/)
