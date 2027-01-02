# Earley General Context-Free Grammar Chart Parser & Shared Parse-Forest Engine

- **Batch**: `20270102-g54d` | **Slot**: `P15` | **Category**: `interactive_application` | **Status**: `V3_VERIFIED`

## Overview & Key Verified Findings
General CFG chart parser supporting direct/indirect left-recursion, Aycock-Horspool nullable/epsilon productions, and shared parse-forest counting (`output.png`). Verifies exact Catalan derivation counts (1, 1, 2, 5, 14, 42) while chart states scale polynomially (9..109).

## Reference Projects & Gap Analysis
1. Jay Earley (CACM 1970) An Efficient Context-Free Parsing Algorithm
2. Aycock & Horspool (2002) Practical Earley Parsing
3. Lark Python Earley Parser

**Gap Addressed**: Provides a self-contained, zero-hidden-dependency, reproducible implementation with automated verification tests, empirical telemetry/visualizations, and direct CLI/browser usability.

## Iteration Log (V0–V3)
- **V0**: Scoped architecture, reference gap analysis, and zero-overlap slot reservation on `lab/coordination`.
- **V1**: Implemented core engine/auditor/studio and deterministic verification fixtures.
- **V2**: Executed live benchmarks, automated unit tests, and visual artifact inspection; fixed edge cases discovered during testing (e.g., regex escaping in P09, discord exclusion-zone radius in P04, HTML solution sync in P11).
- **V3**: Passed adversarial review checks and full regression re-verification.

## Run & Test
```bash
python3 src/earley_parser.py && python3 -m unittest tests/test_earley_parser.py -v
```
