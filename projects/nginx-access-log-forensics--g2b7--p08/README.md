# Streaming Nginx/Apache Access-Log Latency & Anomaly Forensics CLI

- **Batch / Slot**: `20261230-g2b7` / `P08`
- **Category**: `C` | **Exploration**: `False` | **Real-Demand**: `True`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: allinurl/goaccess, lebinh/ngxtop, tstack/lnav

## V2–V3 Review Fixes
Fixed malformed timestamp ValueError crash, tightened word-boundary bot UA regex, and isolated bot traffic from 5xx spike detection.
