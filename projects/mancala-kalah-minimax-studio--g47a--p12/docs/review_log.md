# Adversarial Review & V2 Remediation Log (P12)

## Reviewer
- **R5 (Studios & Engines QA, subagent `c_8683272480e71a09`)**: Flagged JS `setTimeout` reset race, terminal `* 100` score parity mismatch between Python and JS, missing constructor validation, and `.stats` CSS.

## V2 Remediations Applied & Verified
1. Added strict constructor validation in Python `KalahBoard` and aligned terminal evaluation multiplier (`* 100`) across Python and JS (`2/2` unit tests PASS).
2. Added `gameGen` + `clearTimeout` reset guard and `white-space: pre-line` CSS; verified `node --check web/app.js`.
