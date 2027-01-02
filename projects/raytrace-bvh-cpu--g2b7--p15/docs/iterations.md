# V0–V3 Iteration Log — P15

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (RayTracing/raytracing.github.io, mmp/pbrt-v4, jbikker/tinybvh).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (Interactive & Systems Reviewer)) and remediated all high/medium findings: Fixed inv_rd copysign bug on tiny negative ray components and softened translucent dielectric glass shadows.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`verified_via_view_file`).
