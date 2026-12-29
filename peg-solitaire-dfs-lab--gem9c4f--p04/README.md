# P04 — Peg Solitaire & Bitmask Memoized DFS Solver Lab

- **Project ID**: `peg-solitaire-dfs-lab--gem9c4f--p04`
- **Batch**: `20261230-gem-9c4f` | **Category**: `B` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive 33-hole English Peg Solitaire puzzle powered by a BigInt 33-bit state-space memoized DFS solver supporting both Center-Finish (3,3) and Any-Hole victory modes.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer A flagged goal mismatch (subtitle promised center finish while solver checked popcount==1 anywhere), unannotated 150k state cap on English-32, and unscaled click mapping.
- **V3 (Fixes & Regression)**: Added explicit Goal Mode selector (Center (3,3) vs Any-Hole), enforced exact CENTER_MASK check, labeled English-32 state cap, and fixed rect-scaled click mapping; verified with node --check.

## Authoritative References
- [Beasley (1985) The Ins and Outs of Peg Solitaire, Oxford University Press](https://global.oup.com/academic/product/the-ins-and-outs-of-peg-solitaire-9780198532033)
- [Berlekamp, Conway & Guy — Winning Ways for Your Mathematical Plays (Vol. 4, Purging Pegs)](https://www.routledge.com/Winning-Ways-for-Your-Mathematical-Plays-Volume-4/Berlekamp-Conway-Guy/p/book/9781568811444)
- [Bell (2008) A Fresh Look at Peg Solitaire, Mathematics Magazine](https://doi.org/10.1080/0025570X.2007.11953447)
