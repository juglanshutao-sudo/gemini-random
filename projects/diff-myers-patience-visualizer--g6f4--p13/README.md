# Myers O(ND) vs Patience Diff Side-by-Side Visualizer

- **Batch**: `20261230-g6f4` | **Slot**: `P13` | **Category**: `D`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `index.html`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Summary
Interactive side-by-side code diff visualizer comparing Myers O(ND) shortest edit scripts against Bram Cohen's Patience Diff unique-line LIS anchoring.

## Core Mechanism
Common prefix/suffix trimming in Myers O(ND) shortest-edit-script solver paired with unique-line Longest Increasing Subsequence (LIS) anchoring in Patience Diff.

## Verified V2/V3 Benchmark & Test Results
Node.js unit tests PASS: verifies exact minimum edit distance on Myers, common prefix/suffix trimming, and semantic function-block anchoring on Patience Diff.

## Verified References
- http://www.xmailserver.org/diff2.pdf
- https://bramcohen.livejournal.com/73318.html
- https://github.com/janestreet/patdiff
- https://github.com/NeaByteLab/Myers-Diff
