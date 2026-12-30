# Phi Accrual Failure Detector Heartbeat Engine

- **Batch / Slot**: `20261231-g28q` / `P15`
- **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/phi_detector.py`

## Overview
Distributed systems heartbeat suspicion engine implementing Hayashibara's Phi Accrual Failure Detector using exact complementary error function survival probabilities.

## Core Mechanism
Sliding-window inter-arrival statistics with Bessel-corrected sample variance, exact erfc normal tail suspicion score phi = -log10(P(X > dt)), and strict monotonic/finite guards.

## Key Empirical / Functional Findings
Monotonically escalates phi suspicion as heartbeat silence grows, cleanly transitioning node availability across configurable thresholds without underflow.

## Reference Projects & Gap Analysis
- https://github.com/samueleresca/phi-accrual-failure-detector
- https://github.com/SamStudio8/book-notes/blob/main/designing_data_intensive_applications.md
- https://github.com/Fenny/awesome-go-1

**Gap Analysis**: Compared against Cassandra/Akka logistic approximations, this zero-dependency engine uses exact `math.erfc` Gaussian tail probabilities with Bessel sample variance and strict duplicate-timestamp rejection.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
