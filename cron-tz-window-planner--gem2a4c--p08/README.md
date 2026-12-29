# Offline Multi-Timezone Cron Maintenance Window & DST Collision Planner

- **Project ID**: `cron-tz-window-planner--gem2a4c--p08`
- **Batch**: `20261230-gem-2a4c` (`P08`, Category `C`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Offline browser tool evaluating 5-field Vixie cron expressions in UTC, projecting runs across IANA timezones, detecting numeric UTC-offset DST transitions, and highlighting off-hours maintenance window collisions.

## Real Demand Evidence
Global SRE teams routinely suffer missed or duplicate batch jobs during spring-forward/fall-back DST transitions and accidental daytime maintenance windows across US/EU/APAC regions.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer B flagged cron parser edge cases ('/5', '*/', '1/2/3', dow=7), locale-dependent Intl timezone suffix parsing, and UTC-hour DST warning mismatch on non-DST zones.
- **V3**: Hardened parseField (strict numeric checks, dow=7->0, single-value step), added numeric tzOffsetMin() with hourCycle:'h23' for exact DST transition detection, and passed node --check.

## Authoritative References
- [POSIX / Vixie crontab(5) Manual](https://man7.org/linux/man-pages/man5/crontab.5.html)
- [IANA Time Zone Database (tzdb)](https://www.iana.org/time-zones)
- [MDN Intl.DateTimeFormat Specification](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/DateTimeFormat)
