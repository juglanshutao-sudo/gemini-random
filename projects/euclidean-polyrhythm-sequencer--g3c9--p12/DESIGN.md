# DESIGN — Euclidean Polyrhythm Sequencer

- **Aesthetic Direction:** Analog Drum Machine & Radial Step Sequencer (brushed anodized charcoal hardware deck with terracotta hit pads and sage-teal playhead needle).
- **Surface Mode:** Operate / Experience (live WebAudio rhythm instrument).
- **Palette Tokens (`:root`):**
  - `--bg-chassis: #17191D` (anodized charcoal chassis)
  - `--surface-deck: #202329` (raised console deck panels)
  - `--surface-well: #111316` (recessed radial scope well)
  - `--border-seam: #343944` (machined panel seams)
  - `--border-lit: #525969` (active button borders)
  - `--text-cream: #F4F1EA` (warm cream panel labels)
  - `--text-dim: #A6AAB5` (secondary metadata and step hints)
  - `--accent-terracotta: #EA580C` (active hits and Play transport)
  - `--accent-terracotta-hover: #F97316` (transport hover state)
  - `--accent-teal: #14B8A6` (sage-teal playhead needle and LCM badge)
  - `--accent-ochre: #E5A93C` (middle Snare voice ring)
- **Typography:** UI `"Segoe UI", system-ui, -apple-system, sans-serif`; Numeric `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `tabular-nums`.
- **Layout & Responsive Structure:** Hardware transport header (Play/Stop, BPM slider, LCM cycle badge); 2-column deck (`minmax(0, 1.15fr) minmax(290px, 380px)`) pairing the radial scope + world-rhythm preset strip with a 3-channel voice rack (`Pulses`, `Steps`, `Rotate`, `Mute`, step pip matrix); stacks at `<= 900px` with `overflow-x: clip`.
- **Domain Signature Gesture:** Concentric Euclidean polygon rings swept by a sage-teal playhead needle synchronized to the live Bjorklund step-pip LED strip.
