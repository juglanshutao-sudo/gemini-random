# Regex-to-NFA/DFA Compiler, Hopcroft Minimizer & ReDoS Visualizer

- **Batch / Slot**: `20261230-g5e3` / `P13`
- **Category**: `D` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `index.html`
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive regular expression compiler turning patterns into Thompson NFAs, subset-construction DFAs, and Hopcroft-minimized DFAs, paired with a structural ReDoS catastrophic-backtracking analyzer.

## Core Mechanism

Typed token stream (distinguishing wildcard vs escaped literal '.'), SyntaxError arity guards, Thompson NFA + subset DFA + Hopcroft minimizeDFA, and stack-based nested-quantifier/overlapping-alternation ReDoS detector.

## Verified Results & Findings

Compiles, minimizes, and simulates regex automata in O(n) time while flagging exponential ReDoS hazards such as (a+)+ and (a|aa)+; automata engine verified in Node.js (headless browser rendering blocked by sandbox Chromium zygote).

## V2 Adversarial Review Remediation

- Replaced raw string characters with a typed token stream so escaped literal '.' is distinct from wildcard.
- Added SyntaxError arity guards, full Hopcroft minimizeDFA implementation, and stack-based nested-quantifier/overlapping-alternation ReDoS detection.

## How to Run & Verify

```bash
node tests/test_regex_engine.js
```

## Verified References

- https://swtch.com/~rsc/regexp/regexp1.html
- https://fservant.github.io/papers/Davis_Coghlan_Servant_Lee_ESECFSE18.pdf
- https://github.com/HarshithReddy01/redos-analyzer
- https://github.com/georgsvit/hopcroft_dfa_minimization
