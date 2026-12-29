# LogPulse (`P07`)

- **Project ID**: `logpulse-triage--gem7f4a--p07`
- **Batch**: `20261230-gem-7f4a` | **Category**: `C` (实用软件与开发工具) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `logpulse.py`

## Overview
Zero-dependency incident log triage CLI supporting JSONL/Nginx/Syslog parsing, Drain-lite template clustering, MAD/z-score error burst & median-per-minute p95 latency spike detection, and Markdown incident reports.

## Real-Demand Evidence
On-call engineers frequently triage raw Nginx/JSONL/Syslog dumps on air-gapped hosts without Datadog/ELK; Drain template mining + robust MAD anomaly detection gives immediate root-cause clusters.

## References (>= 3)
- **Drain: Online Log Parsing (He et al., ICWS 2017)** (https://jiemingzhu.github.io/pub/pjhe_icws2017.pdf): Lightweight zero-dependency Drain-lite implementation in pure Python
- **lnav (Logfile Navigator)** (https://lnav.org/): Added automated statistical burst/p95 spike detection & Markdown postmortem export
- **Robust MAD Anomaly Detection (Leys et al.)** (https://www.sciencedirect.com/science/article/abs/pii/S0022103113000668): Combined per-minute median p95 baseline to prevent global-p95 masking

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed Nginx '-' byte count regex, isolated non-numeric latency_ms parsing so JSON metadata isn't dropped, escaped backticks in Markdown templates, and removed unused import.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
