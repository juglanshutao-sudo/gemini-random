# Islamic Girih Star-Polygon Tessellation Loom (Hankin Method + SVG Export)

- **Batch / Slot**: `20261231-g27m` / `P12`
- **Domain**: `B` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## 1. Overview & Core Mechanism
Interactive geometric tessellation studio and Python SVG generator implementing Hankin's polygons-in-contact method for Islamic star-and-rosette interlacing patterns.

**Core Mechanism**: Orientation-invariant CW/CCW signed-area inward normals, ray-ray intersection trimming for Hankin contact angles, auto-fit SVG viewBox export, and real-time Canvas loom.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/TheBeachLab/islamic-geometry
- https://github.com/evoluteur/islamic-patterns
- https://github.com/topics/pattern-generator

**Gap Analysis**: Existing web Islamic pattern galleries rely on preset SVG assets or lack orientation-safe Hankin contact-angle geometry with deterministic Python SVG export; this loom computes arbitrary contact angles and delta offsets live and exports clean auto-fitted SVGs.

## 3. Key Verification Results & Findings
支持方格与六边形网格的 Hankin 接触角星纹实时调节与自适应 `viewBox` SVG 导出。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
