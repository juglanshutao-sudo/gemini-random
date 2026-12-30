# Relativistic/Acoustic Doppler Effect & Supersonic Mach Cone Simulator

- **Project ID**: `doppler-mach-cone-acoustics--gem13f2--p14`
- **Batch**: `20261230-gem-13f2` (`P14`)
- **Category**: `F` — 科学与物理仿真
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Interactive HTML5 Canvas acoustic wavefront simulator modeling subsonic Doppler frequency shifts (f_obs = f0/(1∓M)), transonic Mach-1 compression, and supersonic Mach cone half-angle sin(μ)=1/M with companion Python numerical verifier.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Aligned subsonic regime threshold to M < 0.99, unified initial source position srcX = 90 across init and reset, and coupled visual wavefront emitPeriod inversely to the f0 frequency slider.

## References

- [Doppler, C. (1842) Über das farbige Licht der Doppelsterne — Abhandlungen der Königlichen Böhmischen Gesellschaft der Wissenschaften](https://en.wikipedia.org/wiki/Doppler_effect)
- [Anderson, J. D. (2017) Fundamentals of Aerodynamics, 6th Ed. — Compressible Flow & Mach Waves](https://www.mheducation.com/highered/product/fundamentals-aerodynamics-anderson/M9781259129919.html)
- [NASA Glenn Research Center — Mach Angle & Sonic Boom Physics](https://www.grc.nasa.gov/www/k-12/airplane/machang.html)
