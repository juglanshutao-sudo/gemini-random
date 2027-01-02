// Sokoban Engine with Level Validation, Corner + Wall-Line + 2x2 Freeze Deadlocks & A* Solver (V2)
const DIRS = [
  { name: "U", dr: -1, dc: 0 },
  { name: "D", dr: 1, dc: 0 },
  { name: "L", dr: 0, dc: -1 },
  { name: "R", dr: 0, dc: 1 },
];

function parseLevel(lines) {
  if (!Array.isArray(lines) || lines.length === 0) throw new Error("Level must be a non-empty array of strings");
  const walls = new Set(), goals = new Set(), boxes = [];
  let player = null;
  const rows = lines.length, cols = Math.max(...lines.map(l => l.length));
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < lines[r].length; c++) {
      const ch = lines[r][c], key = `${r},${c}`;
      if (ch === "#") walls.add(key);
      if (ch === "." || ch === "*" || ch === "+") goals.add(key);
      if (ch === "$" || ch === "*") boxes.push(key);
      if (ch === "@" || ch === "+") player = key;
    }
  }
  if (!player) throw new Error("Level missing player '@'");
  if (boxes.length === 0 || boxes.length !== goals.length) throw new Error("Level must have equal non-zero boxes and goals");
  boxes.sort();
  return { rows, cols, walls, goals, boxes, player };
}

function computeDeadSquares(level) {
  const dead = new Set();
  for (let r = 0; r < level.rows; r++) {
    for (let c = 0; c < level.cols; c++) {
      const key = `${r},${c}`;
      if (level.walls.has(key) || level.goals.has(key)) continue;
      const u = level.walls.has(`${r - 1},${c}`), d = level.walls.has(`${r + 1},${c}`);
      const l = level.walls.has(`${r},${c - 1}`), rt = level.walls.has(`${r},${c + 1}`);
      if ((u || d) && (l || rt)) { dead.add(key); continue; }
      // Wall-line deadlock: against top/bottom wall with no goal along that wall segment
      if (u || d) {
        const wallRow = u ? r - 1 : r + 1;
        let blockedL = false, blockedR = false, hasGoal = false;
        for (let cc = c; cc >= 0; cc--) {
          if (level.walls.has(`${r},${cc}`)) { blockedL = true; break; }
          if (!level.walls.has(`${wallRow},${cc}`)) break;
          if (level.goals.has(`${r},${cc}`)) hasGoal = true;
        }
        for (let cc = c; cc < level.cols; cc++) {
          if (level.walls.has(`${r},${cc}`)) { blockedR = true; break; }
          if (!level.walls.has(`${wallRow},${cc}`)) break;
          if (level.goals.has(`${r},${cc}`)) hasGoal = true;
        }
        if (blockedL && blockedR && !hasGoal) dead.add(key);
      }
    }
  }
  return dead;
}

function hasFreeze2x2(boxKey, boxSet, level) {
  if (level.goals.has(boxKey)) return false;
  const [r, c] = boxKey.split(",").map(Number);
  const solid = (rr, cc) => level.walls.has(`${rr},${cc}`) || boxSet.has(`${rr},${cc}`);
  for (const [dr, dc] of [[-1, -1], [-1, 0], [0, -1], [0, 0]]) {
    if (solid(r + dr, c + dc) && solid(r + dr, c + dc + 1) && solid(r + dr + 1, c + dc) && solid(r + dr + 1, c + dc + 1)) {
      return true;
    }
  }
  return false;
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
      const nr = pr + d.dr, nc = pc + d.dc, nkey = `${nr},${nc}`;
      if (level.walls.has(nkey)) continue;
      let nextBoxes = cur.boxes;
      if (boxSet.has(nkey)) {
        const br = nr + d.dr, bc = nc + d.dc, bkey = `${br},${bc}`;
        if (level.walls.has(bkey) || boxSet.has(bkey) || dead.has(bkey)) continue;
        nextBoxes = cur.boxes.map(b => (b === nkey ? bkey : b)).sort();
        if (hasFreeze2x2(bkey, new Set(nextBoxes), level)) continue;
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
