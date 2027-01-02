# Design System — A* / JPS / Weighted A* Pathfinding Arena

## Aesthetic Direction
**Tactical Cartography Grid Bench**: Crisp technical survey paper (`#F4F6F9`), slate obstacle walls (`#1E293B`), cobalt explored frontier (`#2563EB`), emerald optimal path (`#047857`), and warm ochre start/goal pins (`#B45309`). Directly binds to `src/pathfinder.js` (`searchGrid`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F4F6F9`
- `--surface`: `#FFFFFF`
- `--ink`: `#0F172A` (17.8:1 on `#FFFFFF`)
- `--muted`: `#475569` (7.5:1 on `#FFFFFF`)
- `--cobalt`: `#1D4ED8` (6.7:1 on `#FFFFFF`, white text 6.7:1)
- `--emerald`: `#047857` (5.5:1 on `#FFFFFF`)

## Layout Architecture
Top algorithm & maze preset ribbon above a responsive split layout: interactive click-to-paint grid canvas on the left and a live 4-algorithm benchmark comparison table (A* vs JPS vs Weighted A* vs Dijkstra showing nodes expanded and exact path cost) on the right.
