# Schnakenberg Reaction-Diffusion Turing Pattern PDE Simulator

- **Project ID**: `reaction-diffusion-schnakenberg-lab--gem14a9--p02`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P02` | **Category**: `A (生成艺术与视觉实验室)`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Interactive 2D finite-difference Schnakenberg reaction-diffusion PDE simulator (u_t = D_u Δu + a - u + u^2 v, v_t = D_v Δv + b - u^2 v) with Turing spot/stripe/labyrinth presets, dynamic stability clamping, pointer-event painting, and live equilibrium telemetry.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `index.html` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Replaced fixed concentration clamp with dynamic clampMax = max(40, 6*max(u0,v0)), added slider change auto-reinit, enforced min contrast span = 0.05 to suppress flat-field noise amplification, and upgraded canvas input to unified Pointer Events.

## Authoritative References

- [Schnakenberg, J. (1979) Simple Chemical Reaction Systems with Limit Cycle Behaviour — J. Theor. Biol.](https://doi.org/10.1016/0022-5193(79)90042-0)
- [Turing, A. M. (1952) The Chemical Basis of Morphogenesis — Phil. Trans. R. Soc. B](https://doi.org/10.1098/rstb.1952.0012)
- [Murray, J. D. (2003) Mathematical Biology II: Spatial Models and Biomedical Applications](https://doi.org/10.1007/b98869)
