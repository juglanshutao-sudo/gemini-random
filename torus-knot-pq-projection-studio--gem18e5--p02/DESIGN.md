# DESIGN.md — (p, q)-Torus Knot 3D Projection Studio

## 1. Visual Diagnosis of Prior Version
- Generic `#0b1120` dark-blue background with purple `#a78bfa` title and default blue range sliders.
- **Severe rendering defect**: drawing an 11px dark outline behind every individual 1/720 segment created visible dotted/beaded gaps along the knot tube!
- No drag-to-orbit on canvas, no quick topological presets (Trefoil, Cinquefoil, Torus Link), no optional reference torus cage, and missing `<meta name="viewport">`.

## 2. Three Substantially Distinct Upgrade Directions Considered
1. **Warm Obsidian Kinetic Sculpture Gallery (Selected)**: Deep gallery obsidian (`#0e0c0a`), brushed-bronze (`#cfa05c`) & warm ivory (`#f2ebe0`) editorial serif typography, continuous depth-shaded metallic ribbon rendering (eliminating the beaded-gap bug via extended-overlap z-sorted segments + inner specular highlight), optional translucent reference torus wireframe, drag-to-orbit, and topological invariant ledger.
   - *Why chosen*: Torus knots are sculptural 3D topological forms; a warm museum-plinth obsidian aesthetic with metallic depth shading elevates the mathematics into an exhibition piece without blue-purple AI clichés.
2. **Alabaster Daylight Architectural Render**: White background with dark ink knot.
   - *Why rejected*: Overlaps with P02/P03 daylight polarity and weakens specular 3D depth separation.
3. **Wireframe CAD Terminal**: Green-on-black vector mesh.
   - *Why rejected*: Overlaps with P01 scientific oscilloscope style.

## 3. Design Tokens & Craft Rules
- **Palette**: `--obsidian: #0e0c0a`, `--plinth: #161310`, `--rule: rgba(242, 235, 224, 0.13)`, `--ivory: #f2ebe0`, `--muted: #9e9487`, `--bronze: #cfa05c`.
- **Typography**: Editorial serif (`Georgia, "Times New Roman", serif`) for sculpture title & knot symbol `T(p, q)`; clean sans-serif + `tabular-nums` monospace for invariants.
- **Layout**: Full-bleed gallery viewport (`1fr`) + refined right exhibition placard & control column (`352px`) on desktop; stacked flow on `<= 900px` (`390px` mobile verified).
- **Preserved Contracts**: Exact `(p, q)` torus knot parametric equations (`R=145, r=60`), `gcd(p, q)`, crossing number `min(p(q-1), q(p-1))`, `#pVal`, `#qVal`, `#rx`, `#ry`, `#stats`, 100% offline.
