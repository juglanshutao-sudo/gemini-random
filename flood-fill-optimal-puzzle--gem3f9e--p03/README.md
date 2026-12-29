# Color Flood-Fill Puzzle & 2-Ply Lookahead Coach (`flood-fill-optimal-puzzle--gem3f9e--p03`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P03` · **Category**: `B`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
Seeded 12x12 6-color Flood-It puzzle with 4-connected BFS region expansion, undo stack, par counter, and an interactive 2-ply lookahead heuristic coach.

## Independent Audit & V3 Iteration
Reviewer A verified BFS region expansion, immediate-win handling, and 2-ply lookahead logic (0 Critical/Major; minor DOM reuse and colorblind swatch label notes logged).

## References
- [Clifford, Jalsenius, Montanaro & Sach (2012) The Complexity of Flood Filling Games, Theory of Computing Systems](https://arxiv.org/abs/1001.4420)
- [Meeks & Scott (2012) The Complexity of Free-Flood-It on 2xn Boards](https://arxiv.org/abs/1101.5518)
- [Simon Tatham's Portable Puzzle Collection: Flood](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flood.html)
