# Cellular Automata Cave & MST-Connected Dungeon Studio (`cellular-cave-dungeon-gen--gem3f9e--p09`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P09` · **Category**: `D`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
Seeded procedural roguelike cave generator combining B5678/S45678 cellular automata smoothing, 4-connected BFS cavern detection, Prim's MST corridor carving, and ASCII map export.

## Independent Audit & V3 Iteration
Reviewer C caught 2 MAJOR issues: MST representative point used BFS array midpoint instead of true geometric centroid, and spawn/exit picked finalRegs[0] instead of the largest connected component; both fixed in V3.

## References
- [Johnson, Yannakakis & Togelius (2010) Cellular Automata for Real-Time Generation of Infinite Cave Levels, PCGames](https://doi.org/10.1145/1814256.1814266)
- [RogueBasin: Cellular Automata Method for Generating Random Cave-Like Levels](https://www.roguebasin.com/index.php/Cellular_Automata_Method_for_Generating_Random_Cave-Like_Levels)
- [Prim, R. C. (1957) Shortest Connection Networks and Some Generalizations, Bell System Technical Journal](https://doi.org/10.1002/j.1538-7305.1957.tb01515.x)
