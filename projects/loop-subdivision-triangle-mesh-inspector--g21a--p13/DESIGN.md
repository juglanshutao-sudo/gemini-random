# Loop Subdivision Triangle Mesh Inspector — Design Spec
- **Visual Direction**: Swiss CAD Drafting Blueprint (`#f3f6fa` paper, `#0f243e` Prussian blue ink, `#0b5ed7` wireframe accent).
- **Root Fixes**: Fixed broken `#c` vs `#cv` canvas ID mismatch that left the original page blank; added true Loop (1987) subdivision masks (levels 0–3), 3 base polyhedra, pointer orbit drag, Lambert shading + wireframe toggles, and live Euler characteristic (`V - E + F`) telemetry.
- **Responsiveness & Accessibility**: 1440px split drafting layout collapsing cleanly to 390px single-column; HiDPI DPR<=2 canvas; ARIA live status bar and `aria-pressed` toggle groups.
