# Offline POSIX Cron ↔ systemd OnCalendar Translator & Simulator

- **Project ID**: `cron-systemd-calendar-converter--gem13f2--p08`
- **Batch**: `20261230-gem-13f2` (`P08`)
- **Category**: `C` — 工程审计与开发工具
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

100% browser-local bidirectional translator between 5-field POSIX Cron and systemd.time(7) OnCalendar schedules with shorthand expansion (daily/hourly/weekly/monthly), direction-aware AND/OR DOM+DOW trigger simulation over a 366-day window, and semantic divergence warnings.

## Real-Demand Evidence

Linux SREs migrating legacy crontabs to systemd timers frequently hit silent scheduling bugs due to POSIX Cron's DOM-OR-DOW rule vs systemd's DOM-AND-DOW rule and need an offline translator with live next-fire verification.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Added direction-aware combineMode (OR for POSIX Cron vs AND for systemd OnCalendar), used 01/N step base for date fields, added systemd shorthand parsing (daily/hourly/weekly/monthly), expanded lookahead to 366 days, and surfaced explicit DOM/DOW & seconds-drop warnings.

## References

- [systemd.time(7) — Time and Date Specifications (Calendar Events)](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html)
- [POSIX crontab(5) Manual Page — Vixie Cron Semantics](https://man7.org/linux/man-pages/man5/crontab.5.html)
- [ArchWiki — systemd/Timers Migration Guide](https://wiki.archlinux.org/title/Systemd/Timers)
