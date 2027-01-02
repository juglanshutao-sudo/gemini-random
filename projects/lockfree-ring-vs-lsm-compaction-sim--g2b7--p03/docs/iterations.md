# V0–V3 Iteration Log — P03

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (meta/rocksdb, cockroachdb/pebble, Monkey (SIGMOD '17) & Dostoevsky (SIGMOD '18)).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (3 independent reviewers (Problem/Fairness, Math/Code, Stats/Counterexamples)) and remediated all high/medium findings: Fixed Monkey iterative water-filling bit-budget conservation, final memtable flush for non-zero on-disk lookup RAF, dynamic deepest-level Lazy Leveling, and Panel B legend headroom.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`verified_via_view_file`).
