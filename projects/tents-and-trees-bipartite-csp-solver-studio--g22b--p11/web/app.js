const PRESETS = [
  {
    n: 5,
    trees: [[0,1],[1,4],[2,0],[3,2],[4,4]],
    rowClues: [2,0,1,1,1],
    colClues: [2,0,1,1,1]
  },
  {
    n: 6,
    trees: [[0,1],[0,4],[2,0],[2,3],[3,5],[5,1],[5,4]],
    rowClues: [2,0,1,1,2,1],
    colClues: [2,1,0,2,1,1]
  }
];

let cur = PRESETS[0];
let state = []; // 0=blank, 1=tent, 2=grass

function initBoard(idx) {
  cur = PRESETS[idx];
  state = Array.from({ length: cur.n }, () => Array(cur.n).fill(0));
  render();
  document.getElementById("status").textContent = `Loaded ${cur.n}x${cur.n} puzzle (${cur.trees.length} trees).`;
}

function isTree(r, c) {
  return cur.trees.some(([tr, tc]) => tr === r && tc === c);
}

function kingNeighbors(r, c, n) {
  const out = [];
  for (let dr = -1; dr <= 1; dr++) {
    for (let dc = -1; dc <= 1; dc++) {
      if (!dr && !dc) continue;
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < n && nc >= 0 && nc < n) out.push([nr, nc]);
    }
  }
  return out;
}

function orthoNeighbors(r, c, n) {
  return [[-1,0],[1,0],[0,-1],[0,1]]
    .map(([dr, dc]) => [r + dr, c + dc])
    .filter(([nr, nc]) => nr >= 0 && nr < n && nc >= 0 && nc < n);
}

function solveCSP() {
  const n = cur.n;
  const trees = cur.trees;
  const rowRem = [...cur.rowClues];
  const colRem = [...cur.colClues];
  const domains = trees.map(([r, c]) =>
    orthoNeighbors(r, c, n).filter(([nr, nc]) => !isTree(nr, nc) && cur.rowClues[nr] > 0 && cur.colClues[nc] > 0)
  );
  const used = new Set();
  const assigned = Array(trees.length).fill(null);
  let nodes = 0;

  function key(r, c) { return `${r},${c}`; }

  function bt(count) {
    nodes++;
    if (count === trees.length) {
      return rowRem.every(v => v === 0) && colRem.every(v => v === 0);
    }
    let best = -1, bestCands = null;
    for (let i = 0; i < trees.length; i++) {
      if (assigned[i] !== null) continue;
      const legal = domains[i].filter(([r, c]) => {
        if (used.has(key(r, c)) || rowRem[r] <= 0 || colRem[c] <= 0) return false;
        return !kingNeighbors(r, c, n).some(([nr, nc]) => used.has(key(nr, nc)));
      });
      if (legal.length === 0) return false;
      if (!bestCands || legal.length < bestCands.length) {
        best = i; bestCands = legal;
      }
    }
    for (const [r, c] of bestCands) {
      assigned[best] = [r, c];
      used.add(key(r, c));
      rowRem[r]--; colRem[c]--;
      if (bt(count + 1)) return true;
      rowRem[r]++; colRem[c]++;
      used.delete(key(r, c));
      assigned[best] = null;
    }
    return false;
  }

  const ok = bt(0);
  if (ok) {
    state = Array.from({ length: n }, () => Array(n).fill(2));
    for (const [r, c] of assigned) state[r][c] = 1;
    render();
    document.getElementById("status").textContent = `Solved in ${nodes} MRV search nodes!`;
  } else {
    document.getElementById("status").textContent = `No solution found (${nodes} nodes).`;
  }
}

function render() {
  const board = document.getElementById("board");
  board.style.gridTemplateColumns = `repeat(${cur.n + 1}, 48px)`;
  board.innerHTML = "";
  for (let r = 0; r < cur.n; r++) {
    for (let c = 0; c < cur.n; c++) {
      const div = document.createElement("div");
      if (isTree(r, c)) {
        div.className = "cell tree";
        div.textContent = "T";
      } else {
        const v = state[r][c];
        div.className = "cell " + (v === 1 ? "tent" : v === 2 ? "grass" : "empty");
        div.textContent = v === 1 ? "^" : v === 2 ? "." : "";
        div.onclick = () => { state[r][c] = (state[r][c] + 1) % 3; render(); };
      }
      board.appendChild(div);
    }
    const rc = document.createElement("div");
    rc.className = "cell clue";
    rc.textContent = cur.rowClues[r];
    board.appendChild(rc);
  }
  for (let c = 0; c < cur.n; c++) {
    const cc = document.createElement("div");
    cc.className = "cell clue";
    cc.textContent = cur.colClues[c];
    board.appendChild(cc);
  }
}

if (typeof document !== "undefined") {
  document.getElementById("preset").onchange = e => initBoard(Number(e.target.value));
  document.getElementById("btn-solve").onclick = solveCSP;
  document.getElementById("btn-clear").onclick = () => initBoard(Number(document.getElementById("preset").value));
  initBoard(0);
}
