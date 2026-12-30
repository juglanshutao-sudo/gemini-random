# Regex Engine Benchmark: Backtracking vs Thompson NFA vs PikeVM Captures

- **批次 / 槽位**: `20261230-g9k4` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/regex_vm.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Regex execution engine benchmark comparing exponential-blowup Backtracking against linear-time Thompson NFA and PikeVM submatch capture tracking on ReDoS patterns.

## 核心机制

Iterative LIFO add_thread avoiding Python RecursionError at n=1000, SAVE slot bounds checking, epsilon-cycle guard, and exact leftmost-greedy PikeVM submatch capture slots.

## V2–V3 实测结果与验收结论

On a?^n a^n (n=18): Backtracking aborts at step budget 50000 while Thompson NFA and PikeVM finish in 876 steps with exact captures [0, 18]; iterative add_thread handles n=1000 without RecursionError (all V2 tests PASS).

## V2 独立对抗评审整改摘要

- Converted recursive add_thread to iterative LIFO stack to eliminate RecursionError at n=1000.
- Added SAVE slot bounds validation and epsilon-cycle guards.

## 参考项目与文献

- https://swtch.com/~rsc/regexp/regexp2.html
- https://github.com/google/re2
- https://github.com/rust-lang/regex/blob/master/regex-automata/src/nfa/thompson/pikevm.rs
- https://github.com/burntsushi/rebar
