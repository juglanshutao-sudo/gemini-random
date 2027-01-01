# Falling-Sand Cellular Alchemy Studio (HiDPI Canvas + Python Physics Kernel)

> Batch `20270102-g51a` · Slot `P10` · Category `A` · Status `V3`

Interactive HiDPI Canvas falling-sand cellular automaton studio with sand, water, stone, wood, fire, steam, and acid reactions paired with a deterministic Python mass-conservation test kernel.

## Key Findings & Verification
- **Outcome**: Verified sand gravity settling, mass conservation, and fire-water steam conversion across deterministic Python tests and syntax-verified HiDPI JS app.
- **Automated Verification**: `2/2 unittest + node --check`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 added bool-type guard on material IDs in Python kernel; 2/2 unit tests and node --check pass. Headless browser screenshot blocked by sandbox Chromium zygote.

## Reference Projects & Gap Analysis
- **[Sandspiel (Max Bittker)](https://sandspiel.club/)**: Sandspiel uses Rust/WASM; our studio pairs a zero-build HiDPI HTML5 Canvas engine with a mirrored Python cellular-reaction kernel for deterministic unit testing.
- **[Powder Toy](https://powdertoy.co.uk/)**: Powder Toy is a C++ desktop binary; our browser studio runs instantly offline with live brush sizing, element palette, and reaction counters.
- **[Noita Falling Everything Engine (GDC)](https://www.gdcvault.com/play/1025695/Exploring-the-Tech-and-Design)**: GDC talk describes custom C++ chunking; our implementation distills bottom-up deterministic cellular rules into readable JS + Python.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
