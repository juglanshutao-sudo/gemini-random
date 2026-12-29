# V0–V3 Iteration Log — P12

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (Karl Sims RD Tool, pmneila/jsexp, amandaghassaei/gpu-io).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (Interactive & Systems Reviewer)) and remediated all high/medium findings: Derived dynamic CFL dt clamp from max(Du, Dv) and added AudioContext.resume() + cancelScheduledValues click-free ramping.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`blocked_by_sandbox_chromium_zygote`).
