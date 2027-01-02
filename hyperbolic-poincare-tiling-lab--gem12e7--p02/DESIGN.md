# Design System — Poincaré Disk Hyperbolic Tiling Lab (`hyperbolic-poincare-tiling-lab--gem12e7--p02`)

## Aesthetic Direction
**Midnight Observatory & Brass Astrolabe**: A celestial-instrument dark interface inspired by 19th-century brass astrolabes and star charts, replacing the generic slate-blue sidebar layout with a precision astronomical plate framing the Poincaré disk.

## Color & Material Tokens
- **Observatory Ground (`--bg`)**: `#0a0d14` (deep celestial ink, non-pure black)
- **Instrument Panel (`--panel`)**: `#111622` with `#263044` hairline bezels
- **Astrolabe Brass Accent (`--brass`)**: `#d4a853` for primary headings, focus rings, and active geodesic markings
- **Celestial Teal Accent (`--teal`)**: `#4fb3a8` for secondary hyperbolic tessellation highlights
- **Ivory Ink (`--fg`)**: `#ede7d9` primary text; `#98a3b8` muted telemetry labels

## Typography & Hierarchy
- **Display Serif**: `Georgia, "Times New Roman", serif` for the studio title and plate header, evoking engraved astronomical instruments.
- **UI Sans**: System sans-serif for crisp control labels and Schläfli preset selectors.
- **Tabular Monospace**: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums` for `{p, q}` geometry, interior angle, hyperbolic defect, and tile count readouts.

## Layout & Responsive Strategy
- **Desktop (`1440×900`)**: 2-column observatory deck (`340px` instrument panel + centered Poincaré disk plate) engineered to fit cleanly within a `755px` viewport height without scroll clipping.
- **Mobile (`390×844`)**: Single-column stack with the interactive Poincaré disk prioritized above the controls, touch-friendly Möbius drag (`touch-action: none`), and zero horizontal overflow.

## Verification Gates
- Interactive presets (`{7,3}`, `{5,4}`, `{6,4}`, `{8,3}`, `{4,5}`), recursion depth (`1–4`), pointer Möbius disk drag, and `Reset` preserved.
- Audited with `antigravity-designer` (`design_kit.py validate html` & `audit`), `frontend-design`, `web-design-engineer`, and `impeccable`.
