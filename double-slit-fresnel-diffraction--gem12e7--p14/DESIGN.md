# Design System — Far-Field Fraunhofer Double-Slit Optical Lab (`double-slit-fresnel-diffraction--gem12e7--p14`)

## Aesthetic Direction
**Optical Bench Darkroom Instrument**: A dedicated dark-mode laboratory instrument inspired by laser optical tables and oscilloscopes—true darkroom canvas so simulated spectral interference fringes (`380–700 nm`) glow with physical clarity, framed by anodized graphite housings and calibrated millimeter axes.

## Color & Material Tokens
- **Darkroom Ground (`--bg`)**: `#0a0d12`
- **Anodized Bezel (`--panel`)**: `#121721` with `#252e3f` 1px instrument borders
- **Optical Well (`--well`)**: `#070a0f`
- **Live Laser Accent (`--laser`)**: Dynamically synced to the active wavelength `λ` via `wavelengthToRGB(λ)` (default `532 nm` Nd:YAG emerald `#2be84a`)
- **Ink Hierarchy**: `#edf2f7` primary text, `#9aa6b8` technical annotations, `#f59e0b` missing-order alert badge

## Typography & Calibrated Visuals
- **UI Sans**: System sans-serif for crisp laboratory labels and laser line presets (`405 nm Violet`, `488 nm Argon`, `532 nm Nd:YAG`, `633 nm HeNe`).
- **Tabular Monospace**: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums` for `Δy`, central envelope width `2λL/a`, `d/a` ratio, Fresnel number `F = a²/(λL)`, and missing-order detection.
- **Calibrated Oscilloscope Plot**: Adds explicit horizontal position ticks (`-4 cm` to `+4 cm`), normalized intensity `I / I₀` gridlines (`0.0`, `0.5`, `1.0`), legend (`Total I(θ)` vs `Envelope sinc²(β)`), and visual markers at suppressed missing orders when `d/a` is an integer `≥ 2`.

## Layout & Responsive Strategy
- **Desktop (`1440×900`)**: 2-column optical bench (`344px` control rail + wide screen-strip & intensity-oscilloscope stage) calibrated to fit completely inside `755px` height.
- **Mobile (`390×844`)**: Optical screen & plot stack above controls with zero horizontal overflow.
