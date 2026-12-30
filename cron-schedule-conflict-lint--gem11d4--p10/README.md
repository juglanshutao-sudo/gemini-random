# Offline Crontab Schedule Conflict, High-Frequency & Safety Linter CLI

- **Project ID**: `cron-schedule-conflict-lint--gem11d4--p10`
- **Batch**: `20261230-gem-11d4` (`P10`, Category `D`)
- **Entrypoint**: `cron_lint.py`
- **Independent Reviews**: 1

## Overview
Zero-dependency offline CLI auditing POSIX crontabs and @daily/@hourly/@reboot macros for canonical schedule stampedes, <=5-minute high-frequency overlap risks, missing flock locks, missing stderr redirection, and dangerous rm -rf / commands.

## Real-Demand Evidence
SRE and DevOps teams need static crontab linters in CI to catch thundering-herd schedule collisions, missing flock guards on high-frequency jobs, and destructive shell commands before production deployment.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable cron_lint.py prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: MAJOR V2 fix: hardened CRON004 rm -rf / regex against trailing args, fixed CRON002 to flag <=5 min (len(mins)>=12), grouped CRON003 by canonical expanded schedule tuple, scanned @daily/@hourly/@reboot macros, and separated CRON006 (missing flock).

## Authoritative References
- [POSIX.1-2017 crontab Specification (IEEE Std 1003.1)](https://pubs.opengroup.org/onlinepubs/9699919799/utilities/crontab.html)
- [Linux man-pages — crontab(5) File Format](https://man7.org/linux/man-pages/man5/crontab.5.html)
- [Linux man-pages — flock(1) Lock Management](https://man7.org/linux/man-pages/man1/flock.1.html)
