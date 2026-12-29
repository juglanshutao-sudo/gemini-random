// Sokoban Engine with Dead-Square Pruning & A* Optimal Push Solver
const DIRS = [
  { name: "U", dr: -1, dc: 0 },
  { name: "D", dr: 1, dc: 0 },
  { name: "L", dr: 0, dc: -1 },
  { name: "R", dr: 0, dc: 1 },
];

function parseLevel(lines) {
  const walls = new Set(), goals = new Set(), boxes = [];
  let player = null;
  const rows = lines.length, cols = Math.max(...lines.map(l => l.length));
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < lines[r].length; c++) {
      const ch = lines[r][c];
      const key = `${r},${c}`;
      if (ch === "#") walls.add(key);
      if (ch === "." || ch === "*" || ch === "+") goals.add(key);
      if (ch === "$" || ch === "*") boxes.push(key);
      if (ch === "@" || ch === "+") player = key;
    }
  }
  boxes.sort();
  return { rows, cols, walls, goals, boxes, player };
}

function computeDeadSquares(level) {
  // Simple corner deadlock detection: non-goal cell with orthogonal adjacent walls
  const dead = new Set();
  for (let r = 0; r < level.rows; r++) {
    for (let c = 0; c < level.cols; c++) {
      const key = `${r},${c}`;
      if (level.walls.has(key) || level.goals.has(key)) continue;
      const u = level.walls.has(`${r - 1},${c}`);
      const d = level.walls.has(`${r + 1},${c}`);
      const l = level.walls.has(`${r},${c - 1}`);
      const rt = level.walls.has(`${r},${c + 1}`);
      if ((u || d) && (l || rt)) dead.add(key);
    }
  }
  return dead;
}

function heuristic(boxes, goalsArr) {
  let total = 0;
  for (const b of boxes) {
    const [br, bc] = b.split(",").map(Number);
    let best = Infinity;
    for (const g of goalsArr) {
      const dist = Math.abs(br - g[0]) + Math.abs(bc - g[1]);
      if (dist < best) best = dist;
    }
    total += best;
  }
  return total;
}

function solveSokoban(level, maxExpansions = 15000) {
  const dead = computeDeadSquares(level);
  const goalsArr = Array.from(level.goals).map(g => g.split(",").map(Number));
  const startKey = `${level.player}|${level.boxes.join(";")}`;
  const open = [{ player: level.player, boxes: level.boxes, path: "", g: 0, f: heuristic(level.boxes, goalsArr) }];
  const visited = new Set([startKey]);
  let expansions = 0;

  while (open.length > 0 && expansions < maxExpansions) {
    open.sort((a, b) => a.f - b.f);
    const cur = open.shift();
    expansions++;
    if (cur.boxes.every(b => level.goals.has(b))) {
      return { solved: true, path: cur.path, moves: cur.g, expansions };
    }
    const [pr, pc] = cur.player.split(",").map(Number);
    const boxSet = new Set(cur.boxes);

    for (const d of DIRS) {
      const nr = pr + d.dr, nc = pc + d.dc;
      const nkey = `${nr},${nc}`;
      if (level.walls.has(nkey)) continue;
      let nextBoxes = cur.boxes;
      if (boxSet.has(nkey)) {
        const br = nr + d.dr, bc = nc + d.dc;
        const bkey = `${br},${bc}`;
        if (level.walls.has(bkey) || boxSet.has(bkey) || dead.has(bkey)) continue;
        nextBoxes = cur.boxes.map(b => (b === nkey ? bkey : b)).sort();
      }
      const skey = `${nkey}|${nextBoxes.join(";")}`;
      if (visited.has(skey)) continue;
      visited.add(skey);
      const ng = cur.g + 1;
      open.push({ player: nkey, boxes: nextBoxes, path: cur.path + d.name, g: ng, f: ng + heuristic(nextBoxes, goalsArr) });
    }
  }
  return { solved: false, path: "", moves: -1, expansions };
}

if (typeof module !== "undefined") module.exports = { parseLevel, computeDeadSquares, solveSokoban };
