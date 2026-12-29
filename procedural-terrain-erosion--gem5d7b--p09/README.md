# Hydraulic Erosion & Procedural Island Heightmap Studio (`procedural-terrain-erosion--gem5d7b--p09`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P09` | **Category**: `D`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Interactive 2D fBm island generator with mass-conserving particle hydraulic erosion, hillshade lighting, contour lines, and PNG export.

## Independent Review & V3 Iteration
Reviewer C measured -8.86% terrain mass loss from discarded droplet sediment and phantom zero-clamp erosion plus float64 hash overflow; all fixed in V3 with Mulberry32 seeded PRNG.

## References
- [Beyer (2015) Implementation of a Method for Hydraulic Erosion](https://www.firespark.de/resources/downloads/implementation%20of%20a%20methode%20for%20hydraulic%20erosion.pdf)
- [Sebastian Lague: Coding Adventure Hydraulic Erosion](https://github.com/SebLague/Hydraulic-Erosion)
- [Red Blob Games: Making Maps with Noise Functions](https://www.redblobgames.com/maps/terrain-from-noise/)
