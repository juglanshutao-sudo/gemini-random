# Independent Adversarial Review & Remediation — P16 (`quic-cubic-bbr-congestion-sim--g6f4--p16`)

- **Reviewer Scope**: 1 independent reviewer (Interactive/AI/Systems)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Upgraded CUBIC to RFC 9438 (W_cubic + W_est + slow start); upgraded BBR to 10-RTT windowed BtlBw max-filter + periodic ProbeRTT; added bw>0 guard and binomial packet loss.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `not_applicable_cli`
- **Verified Metrics**: deep_buffer_clean: Reno util=1.000 avg_q=36.99ms (3 losses), CUBIC util=1.000 avg_q=41.511ms (2 losses), BBR util=0.9694 avg_q=1.222ms (0 losses); lossy_wireless_1pct: Reno util=0.1065, CUBIC util=0.0738, BBR util=0.9572 (avg_q=1.217ms).
