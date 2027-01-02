# V0–V3 Iteration Log — P16

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (thblt/write-yourself-a-git, rafifos/ugit, jelmer/dulwich & libgit2/libgit2).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (Interactive & Systems Reviewer)) and remediated all high/medium findings: Fixed three-way merge hunk-slot attribution, maximal-common-ancestor LCA on asymmetric DAGs, full fsck reachability, and newline fidelity.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
