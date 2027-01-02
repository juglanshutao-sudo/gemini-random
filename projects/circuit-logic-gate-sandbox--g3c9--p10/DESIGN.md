# DESIGN.md — Circuit Logic Gate Sandbox

- **Aesthetic Direction**: FR-4 Solder-Mask PCB Workbench — matte fiberglass green board, etched copper gold accents, silkscreen cream markings, and crisp orthogonal schematic routing.
- **Color Tokens (`:root`)**:
  - `--bg: #0A1B13`, `--pcb: #0E2419`, `--surface: #122D1F`, `--surface-elevated: #173827`
  - `--border: #25523B`, `--border-copper: #9C6D32`
  - `--copper: #E0A458`, `--copper-bright: #F0BC75`
  - `--silk: #F2EFE9`, `--silk-muted: #B8C9BE`
  - `--high: #4FD1C5`, `--low: #6D8A7B`, `--fault: #F26B5B`
- **Typography**: System-offline `"IBM Plex Mono"` / `ui-monospace` for schematics, badges, and logs; `"IBM Plex Sans"` / `system-ui` for body copy.
- **Layout & Responsiveness**: Split workbench (`1fr` canvas + `290px` puzzle/log inspector). Reflows to vertical stack below `900px` and wraps toolbar actions cleanly below `480px` with `overflow-x: clip` and HiDPI responsive canvas scaling.
- **Accessibility & Motion**: Clean `<label>` associations, `aria-live="polite"` status and log outputs, `:focus-visible` cyan outlines, and `@media (prefers-reduced-motion: reduce)` removing transitions.
- **Signature Gesture**: Orthogonal Manhattan copper traces with drilled solder-pad vias and silkscreen IC packages bearing pin-1 copper dots, including automatic feedback-loop rail routing for the ring oscillator.
