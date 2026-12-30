# Hilbert, Peano & Z-Order Space-Filling Curve Locality Lab (`P02`)

- **Project ID**: `hilbert-peano-spacefill-lab--gem10a8--p02`
- **Batch**: `20261230-gem-10a8` | **Category**: `A` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html`
- **Independent Reviews**: `1`
## Overview
Interactive 2D-to-1D spatial locality lab comparing Hilbert (2-adic), Peano (3-adic), Z-Order/Morton, and Row-Major Raster curves with mean/max L1 step and 2D-neighbor 1D index gap metrics.

## V2 Independent Review -> V3 Fixes
Added exact 3-adic Peano curve recursion (k=1..3 -> 3x3, 9x9, 27x27) verified via Node.js bijection and max L1 step == 1 tests.

## Authoritative References
- [Hilbert (1891) Ueber die stetige Abbildung einer Linie auf ein Flachenstuck, Math. Ann.](https://doi.org/10.1007/BF01199431)
- [Peano (1890) Sur une courbe, qui remplit toute une aire plane, Math. Ann.](https://doi.org/10.1007/BF01199438)
- [Sagan (1994) Space-Filling Curves, Springer-Verlag](https://link.springer.com/book/10.1007/978-1-4612-0871-6)
