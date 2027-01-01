#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Heyawacky 4x4 puzzles."""
from collections import deque

PUZZLES = [
  {
    "name": "Puzzle 1",
    "rooms": {
      "0": [
        [
          0,
          0
        ],
        [
          0,
          1
        ]
      ],
      "1": [
        [
          0,
          2
        ],
        [
          1,
          2
        ]
      ],
      "2": [
        [
          0,
          3
        ],
        [
          1,
          3
        ]
      ],
      "3": [
        [
          1,
          0
        ],
        [
          2,
          0
        ],
        [
          3,
          0
        ]
      ],
      "4": [
        [
          1,
          1
        ],
        [
          2,
          1
        ],
        [
          2,
          2
        ]
      ],
      "5": [
        [
          3,
          1
        ],
        [
          3,
          2
        ]
      ],
      "6": [
        [
          2,
          3
        ],
        [
          3,
          3
        ]
      ]
    },
    "room_clues": {
      "4": 2,
      "2": 0
    },
    "solution_mask": 5156
  },
  {
    "name": "Puzzle 2",
    "rooms": {
      "0": [
        [
          0,
          0
        ],
        [
          1,
          0
        ]
      ],
      "1": [
        [
          0,
          1
        ],
        [
          0,
          2
        ]
      ],
      "2": [
        [
          0,
          3
        ],
        [
          1,
          3
        ],
        [
          2,
          3
        ]
      ],
      "3": [
        [
          1,
          1
        ],
        [
          1,
          2
        ],
        [
          2,
          2
        ]
      ],
      "4": [
        [
          2,
          0
        ],
        [
          2,
          1
        ],
        [
          3,
          0
        ]
      ],
      "5": [
        [
          3,
          1
        ],
        [
          3,
          2
        ],
        [
          3,
          3
        ]
      ]
    },
    "room_clues": {
      "0": 1,
      "4": 0,
      "2": 1
    },
    "solution_mask": 1065
  }
]

def is_valid(mask, rooms, room_clues):
    for r in range(4):
        for c in range(4):
            if (mask >> (r*4+c)) & 1:
                if r+1 < 4 and ((mask >> ((r+1)*4+c)) & 1): return False
                if c+1 < 4 and ((mask >> (r*4+c+1)) & 1): return False
    for rid, target in room_clues.items():
        cnt = sum(1 for (r,c) in rooms[rid] if (mask >> (r*4+c)) & 1)
        if cnt != target: return False
    whites = [(r,c) for r in range(4) for c in range(4) if not ((mask >> (r*4+c)) & 1)]
    if not whites: return False
    vis = {whites[0]}; q = deque([whites[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4 and not ((mask >> (nr*4+nc)) & 1) and (nr, nc) not in vis:
                vis.add((nr, nc)); q.append((nr, nc))
    if len(vis) != len(whites): return False
    cell_room = {tuple(rc): rid for rid, cells in rooms.items() for rc in cells}
    for r in range(4):
        run = []
        for c in range(4):
            if (mask >> (r*4+c)) & 1: run = []
            else:
                rid = cell_room[(r,c)]
                if not run or run[-1] != rid: run.append(rid)
                if len(run) >= 3: return False
    for c in range(4):
        run = []
        for r in range(4):
            if (mask >> (r*4+c)) & 1: run = []
            else:
                rid = cell_room[(r,c)]
                if not run or run[-1] != rid: run.append(rid)
                if len(run) >= 3: return False
    return True

def main():
    for p in PUZZLES:
        rooms = {k: [tuple(rc) for rc in v] for k, v in p["rooms"].items()}
        sols = [m for m in range(1 << 16) if is_valid(m, rooms, p["room_clues"])]
        print(f"{p['name']}: SOLUTIONS={len(sols)}, expected={p['solution_mask']}, found={sols}")
        assert len(sols) == 1 and sols[0] == p["solution_mask"]
    print("HEYAWACKY_4X4_VERIFIED: ALL_PUZZLES_UNIQUE_SOLUTIONS=1")

if __name__ == "__main__":
    main()
