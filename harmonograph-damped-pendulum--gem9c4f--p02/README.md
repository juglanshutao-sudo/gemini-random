# P02 — 4-Pendulum Damped Harmonograph Resonance Atelier

- **Project ID**: `harmonograph-damped-pendulum--gem9c4f--p02`
- **Batch**: `20261230-gem-9c4f` | **Category**: `A` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive 4-pendulum damped harmonic oscillator synthesizer plotting musical frequency ratios (2:3, 3:4, 1:2, 4:5), phase detuning, amplitude half-life, and residual amplitude vs energy decay.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer A caught a physics labeling error where residual amplitude exp(-d*T) was labeled as Residual Energy (which decays as exp(-2*d*T)).
- **V3 (Fixes & Regression)**: Separated Residual Amplitude exp(-dT) and Residual Energy exp(-2dT) telemetry readouts; verified with node --check.

## Authoritative References
- [Anthony Ashton — Harmonograph: A Visual Guide to the Mathematics of Music](https://woodenbooks.com/index.php?id_product=12&controller=product)
- [MIT OpenCourseWare 8.03 Vibrations and Waves — Damped Oscillators](https://ocw.mit.edu/courses/8-03sc-physics-iii-vibrations-and-waves-fall-2016/)
- [Wolfram MathWorld — Harmonograph Equations](https://mathworld.wolfram.com/Harmonograph.html)
