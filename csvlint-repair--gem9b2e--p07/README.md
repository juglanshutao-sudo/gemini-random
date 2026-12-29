# CSVLint & Repair (`P07` · Batch `20261230-gem-9b2e`)

- **Category**: `C` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `csvlint.py`
- **Real-Demand Evidence**: Data engineers spend hours debugging ragged rows, mixed semicolon/tab exports, and silent type drift in vendor CSV drops before ETL ingestion.

## Overview
Offline CSV/TSV delimiter sniffer, ragged-row repairer, inferred-schema type anomaly detector, and normalized CSV + JSON audit report exporter.

## V2 Independent Review & Fixes
V2 FIX: aligned test assertion to verify both date and overflow-joined amount type anomalies; 1/1 test PASS.

## References
- [Frictionless Data / Goodtables](https://framework.frictionlessdata.io/)
- [csvkit](https://csvkit.readthedocs.io/)
- [qsv High-Performance CSV Toolkit](https://github.com/jqnatividad/qsv)
