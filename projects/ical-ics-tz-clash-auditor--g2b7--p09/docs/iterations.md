# V0–V3 Iteration Log — P09

- **V0**: Scoped hypothesis/spec and researched 3+ verified open-source references (collective/icalendar, niccokunzmann/python-recurring-ical-events, pimutils/khal).
- **V1**: Implemented core engine/CLI/benchmarks and initial automated tests.
- **V2**: Executed independent adversarial review (1 independent reviewer (CLI Tools Reviewer)) and remediated all high/medium findings: Added STATUS:CANCELLED override guard, RFC 5545 DURATION parsing, and FREQ=YEARLY expansion.
- **V3**: Re-ran full test suite + regression tests and visually verified generated artifacts (`cli_output_verified`).
