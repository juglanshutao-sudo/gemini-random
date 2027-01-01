# Rush Hour Sliding-Block Puzzle & Shortest-Path BFS Solver Studio (HiDPI Canvas + Python)

**Batch**: `20270102-g52b` | **Slot**: `P11` | **Category**: `B` | **Status**: `V3`

## Overview
Interactive 6x6 Rush Hour sliding-block puzzle studio with drag/click vehicle movement, curated multi-difficulty levels, guaranteed minimum-move BFS optimal solver with step-by-step animated hints, and verified pure-Python BFS engine.

## Key Result
Solves classic 6x6 Rush Hour boards to exact minimum-move optimality via state-canonicalized BFS with interactive hint playback and full board-invariant validation.

## Reference Projects & Gap Analysis
- [ThinkFun Rush Hour Official Game](https://www.thinkfun.com/products/rush-hour/) — *Gap*: Physical board game without an interactive optimal BFS hint engine or custom board validator.
- [Michael Fogleman — Rush Hour Database & Solver](https://www.michaelfogleman.com/rush/) — *Gap*: C++ solver study; our studio packages an interactive HiDPI browser playable board alongside a clean, tested Python BFS solver.
- [Hearn & Demaine (2005) — PSPACE-Completeness of Sliding-Block Puzzles](https://erikdemaine.org/papers/NCL_TCS/) — *Gap*: Establishes theoretical complexity; our studio provides concrete shortest-path state-space exploration on 6x6 instances.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + node --check PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 fixed missing target car 'X' StopIteration crash, duplicate vehicle ID rejection, and bool coordinate guards; unittest and node --check pass. Live Chromium screenshot blocked by sandbox zygote.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
