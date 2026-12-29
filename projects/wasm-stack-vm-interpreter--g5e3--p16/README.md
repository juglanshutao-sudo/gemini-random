# Fuel-Metered WebAssembly Stack VM Interpreter

- **Batch / Slot**: `20261230-g5e3` / `P16`
- **Category**: `G` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/wasm_vm.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Zero-dependency WebAssembly-inspired stack VM interpreter with deterministic fuel metering, structured block/loop/br/br_if control flow, linear memory bounds checks, and strict 32-bit signed/unsigned arithmetic trap semantics.

## Core Mechanism

Fuel-metered instruction dispatch with TrapError enforcement on INT32_MIN / -1 overflow in i32.div_s, divide-by-zero, branch depth bounds, local index bounds, and operand stack underflow.

## Verified Results & Findings

Executes iterative factorial, Fibonacci, and linear-memory accumulation programs deterministically with exact instruction-fuel accounting and WebAssembly-compliant trap boundaries.

## V2 Adversarial Review Remediation

- Trapped INT32_MIN / -1 signed overflow in i32.div_s with TrapError per W3C WebAssembly Core Spec.
- Added bounds checks for br/br_if label depth, local.get/local.set indices, and operand stack underflow.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://www.w3.org/TR/wasm-core/all/
- https://github.com/wasmi-labs/wasmi
- https://github.com/wasm3/wasm3
- https://github.com/bytecodealliance/wasmtime/issues/4109
