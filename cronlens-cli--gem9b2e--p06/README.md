# CronLens CLI (`P06` · Batch `20261230-gem-9b2e`)

- **Category**: `C` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `cronlens.py`
- **Real-Demand Evidence**: Operations teams frequently hit CPU/DB spikes ('thundering herd') when multiple cron jobs align at :00 or misunderstand POSIX DOM+DOW OR rules.

## Overview
Zero-dependency POSIX/Vixie 5-field cron parser, @macro expander, fast next-N fire-time simulator with POSIX DOM/DOW OR semantics, and multi-job thundering-herd stampede detector.

## V2 Independent Review & Fixes
V2 CRITICAL FIX from Reviewer A: fixed DOW=7 and 5-7 expansion bug, implemented POSIX/Vixie DOM+DOW OR semantics, added @macros + --start + fast month/day skip; 3/3 tests PASS.

## References
- [crontab.guru](https://crontab.guru/)
- [Vixie Cron / crontab(5) POSIX Manual](https://man7.org/linux/man-pages/man5/crontab.5.html)
- [croniter Python Library](https://github.com/kiorky/croniter)
