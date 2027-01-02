# Design System — Offline Binary, Hexdump & Checksum Workbench (`base64-jwt-cose-hex-workbench--gem12e7--p08`)

## Aesthetic Direction
**Swiss Systems Engineering Console**: A high-contrast, light-mode utilitarian workbench modeled on Swiss technical manuals and hardware logic analyzers—clean warm alabaster surfaces, crisp 1px structural grids, zero decorative clutter, and instant visual scanability for binary encodings and byte offsets.

## Color & Material Tokens
- **Paper Ground (`--bg`)**: `#f5f5f2`
- **Card Surface (`--surface`)**: `#ffffff` with `#d7d9de` 1px borders
- **Code Well (`--well`)**: `#f0f1f4` (input/output monospace fields) and `#151922` (dark inverted canonical 16-byte hexdump console for unmistakable byte-offset legibility)
- **Primary Ink (`--ink`)**: `#12151c`; **Muted Label (`--muted`)**: `#596170`
- **Signal Accents**: International Orange `#c84b18` for active format badges & byte length, Cobalt `#1d4ed8` for offset columns and interactive controls, Emerald `#157347` for valid RFC 4648 status

## Typography & Hierarchy
- **UI Sans**: `-apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif` with tight tracking on headers and uppercase micro-labels (`0.68rem`, `0.08em` tracking).
- **Monospace**: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums` for payload inputs, Base64/Base64URL/Hex/CRC-32/SHA-256 outputs, and the 16-byte canonical hexdump.

## Layout & Functional Upgrades
- **Desktop (`1440×900`)**: Compact header bar with RFC 4648 status pill + 2-column upper deck (Input Format & Payload with quick sample chips on left; structured key-value Encodings & Digests table on right) + full-width Canonical 16-Byte Hexdump console below, fitting cleanly within `755px` viewport height.
- **Mobile (`390×844`)**: Collapses cleanly to 1 column with scrollable hexdump well (`overflow-x: auto`) and zero page-level horizontal overflow.
- **Offline Reliability Upgrade**: Adds a pure-JS FIPS 180-4 SHA-256 fallback so exact SHA-256 digests always compute even in non-secure local contexts where `crypto.subtle` is unavailable, and removes the casual rocket emoji from the default payload.
