# DESIGN.md — Mandelbrot & Linked Julia Set Orbit-Trap Explorer

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Midnight Copper Observatory* — deep velvet obsidian (`#090B11`) with warm copper (`#E08E45`) and frost-cyan (`#56CFE1`) accents, breaking completely from generic slate-blue AI dashboards.
- **Macro Layout**: Twin side-by-side complex-plane plates (`1fr 1fr`) above a unified horizontal instrument rail, locking cleanly into a `1440×900` desktop viewport with zero vertical scroll.
- **Typography**: Classical editorial serif display (`Georgia, "Times New Roman", serif`) for the observatory masthead paired with tabular monospace (`ui-monospace, SFMono-Regular, Menlo, monospace`) for live complex coordinates $c = a + bi$ and escape telemetry.

## 2. Substantive Upgrade Directions
1. **Twin Complex-Plane Framing & Axis Calibration**: Upgraded both Mandelbrot ($c$-plane) and Julia ($z_0$-plane) canvases to `460×460` internal resolution with calibrated corner coordinate ticks (`Re`, `Im`) and a high-contrast copper-gold orbit path + crosshair marker.
2. **Perceptually Balanced Copper-Cobalt Palette**: Replaced harsh raw RGB cosine banding with a curated smooth twilight-copper-cyan palette for both Smooth Escape Time and Cross Orbit-Trap modes, preserving crisp boundary detail near Seahorse Valley and Douady Rabbit.
3. **Viewport-Locked Desktop & Responsive Mobile Ergonomics**: Tightened vertical spacing so header, both plates, and the unified control rail fit comfortably inside `1440×900`, while stacking cleanly to a single column with zero horizontal overflow at `390×844`.

## 3. Tokens & Constraints
- Ground: `#090B11` | Plate Surface: `#11141E` | Hairline Border: `#242938`
- Primary Ink: `#EFECE6` | Muted Ink: `#9AA3B5` | Accent: `#E08E45` (Copper) & `#56CFE1` (Cyan)
- Breakpoints: Desktop `>= 900px` (2-column twin plates, `100dvh` fit); Mobile `< 900px` (1-column stack, full-width controls, `text-wrap: balance`).
