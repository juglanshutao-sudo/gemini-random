# QUIC / TCP Congestion Control Simulator: Reno vs RFC 9438 CUBIC vs BBR

- **Batch**: `20261230-g6f4` | **Slot**: `P16` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/cc_sim.py`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `not_applicable_cli`

## Summary
Packet-level bottleneck queue simulator comparing TCP Reno, RFC 9438 CUBIC, and BBRv1 across deep-buffer clean links (bufferbloat) and 1% random-loss wireless links.

## Core Mechanism
RFC 9438 CUBIC (W_cubic + TCP-friendly W_est + slow start), BBRv1 10-RTT windowed BtlBw max-filter with periodic ProbeRTT, bw>0 validation, and binomial stochastic packet drops.

## Verified V2/V3 Benchmark & Test Results
deep_buffer_clean: Reno util=1.000 avg_q=36.99ms (3 losses), CUBIC util=1.000 avg_q=41.511ms (2 losses), BBR util=0.9694 avg_q=1.222ms (0 losses); lossy_wireless_1pct: Reno util=0.1065, CUBIC util=0.0738, BBR util=0.9572 (avg_q=1.217ms).

## Verified References
- https://www.ietf.org/proceedings/89/rfc/rfc5681.txt
- https://www.rfc-editor.org/info/rfc9438/
- https://research.google/pubs/bbr-congestion-based-congestion-control-2/
- https://www.ietf.org/archive/id/draft-cardwell-ccwg-bbr-00.html
