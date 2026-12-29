# Echo Cartographer (`P04`)

- **Project ID**: `echo-cartographer--gem7f4a--p04`
- **Batch**: `20261230-gem-7f4a` | **Category**: `B` (游戏与互动体验) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Acoustic sonar stealth roguelite in darkness with 2D ray-cast bouncing sound waves across stone/crystal/moss walls, auditory stalker AI, acoustic decoys, seeded floors, and 5-floor victory arc.

## References (>= 3)
- **Dark Echo (RAC7)** (https://www.rac7.com/DarkEcho/): Added material-dependent reflection (crystal boost, moss absorption) & acoustic decoys
- **Perception (The Deep End Games)** (https://www.thedeependgames.com/perception): Top-down 2D deterministic ray-cast echo simulator playable directly in browser
- **Red Blob Games 2D Visibility** (https://www.redblobgames.com/articles/visibility/): Extended to multi-bounce attenuated acoustic ray packets

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed Critical missing victory state (added 5-floor win completion) and window-blur stuck-key leak.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
