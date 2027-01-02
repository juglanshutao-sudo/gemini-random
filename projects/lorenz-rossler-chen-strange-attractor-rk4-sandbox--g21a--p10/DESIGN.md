# 3D Chaotic Attractors RK4 Phase-Portrait Sandbox — Design Spec
- **Visual Direction**: Deep Observatory Phase Oscilloscope (`#0c1015` obsidian slate, `#ecf2f8` crisp white, amber/cyan/emerald/violet phase traces).
- **Root Fixes**: Fixed broken `#c` vs `#cv` canvas ID mismatch that prevented any trajectory from rendering; added interactive 3D orbit drag, Lorenz/Rössler/Chen switcher, step slider, and dual-orbit sensitivity (`Δx = 1e-4`) divergence telemetry.
- **Accessibility & Responsive**: Responsive 390px/1440px console, HiDPI canvas, `aria-pressed` system switcher, and live divergence readout.
