# Tentai Show (Spiral Galaxies) 180° Symmetry CSP Solver Studio

> Batch `20261231-g25e` · Slot `P11` · Domain `A` · Category `interactive` · Stage `V3`

## Overview
Interactive Spiral Galaxies (Tentai Show) puzzle studio and MRV backtracking CSP solver enforcing full grid partition, 180-degree rotational symmetry around star centers, center-cell locking, and BFS orthogonal connectivity.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
node --check web/app.js && python3 -m http.server 8000 --directory web
```

## V2 Adversarial Review Highlights

- Closed R5 P0 by adding full BFS orthogonal connectivity and center-ownership checks to web/app.js validate() and solveCSP().
- Locked forced center-covering cells against accidental overwrite in the interactive UI and added the 6x6 Nebulae preset.
- Added unit tests for rejecting disconnected symmetric galaxies and solving 6x6 Nebulae.

## Authoritative References

- [Nikoli Co., Ltd. — Official Tentai Show Rules](https://www.nikoli.co.jp/en/puzzles/tentai_show/)
- [Simon Tatham's Portable Puzzle Collection — Galaxies](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/galaxies.html)
- [Friedman (2002), Spiral Galaxies Puzzles are NP-complete](https://erich-friedman.github.io/papers/spiral.pdf)
- [Tentai Show — Wikipedia](https://en.wikipedia.org/wiki/Tentai_Show)
