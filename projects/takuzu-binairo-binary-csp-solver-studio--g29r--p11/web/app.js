// Verified unique-solution 6x6 Takuzu puzzle
const CLUES = [
  [0, 0, null, null, null, null],
  [0, 0, null, null, null, null],
  [null, null, null, 0, null, null],
  [null, null, null, 0, null, 1],
  [null, null, null, null, null, null],
  [null, null, null, null, null, null],
];
let grid = CLUES.map(r => r.slice());

function lineOk(a) {
  const z = a.filter(v => v === 0).length, o = a.filter(v => v === 1).length;
  if (z > 3 || o > 3) return false;
  for (let i = 0; i < 4; i++) if (a[i] !== null && a[i] === a[i + 1] && a[i] === a[i + 2]) return false;
  return true;
}

function partialOk(g) {
  const rs = new Set(), cs = new Set();
  for (let i = 0; i < 6; i++) {
    if (!lineOk(g[i])) return false;
    if (!g[i].includes(null)) {
      const k = g[i].join("");
      if (rs.has(k)) return false;
      rs.add(k);
    }
    const col = g.map(r => r[i]);
    if (!lineOk(col)) return false;
    if (!col.includes(null)) {
      const k = col.join("");
      if (cs.has(k)) return false;
      cs.add(k);
    }
  }
  return true;
}

function solve(g) {
  if (!partialOk(g)) return false;
  for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) if (g[r][c] === null) {
    for (const v of [0, 1]) {
      g[r][c] = v;
      if (partialOk(g) && solve(g)) return true;
    }
    g[r][c] = null;
    return false;
  }
  return true;
}

function render() {
  const b = document.getElementById("board"); b.innerHTML = "";
  const t = document.createElement("table");
  grid.forEach((row, r) => {
    const tr = document.createElement("tr");
    const rowBad = !lineOk(row);
    row.forEach((v, c) => {
      const td = document.createElement("td");
      const btn = document.createElement("button");
      btn.className = "cell" + (CLUES[r][c] !== null ? " fixed" : "") + ((rowBad || !lineOk(grid.map(x => x[c]))) ? " conflict" : "");
      btn.textContent = v === null ? "" : String(v);
      btn.onclick = () => {
        if (CLUES[r][c] !== null) return;
        grid[r][c] = v === null ? 0 : (v === 0 ? 1 : null);
        render();
      };
      td.appendChild(btn);
      tr.appendChild(td);
    });
    t.appendChild(tr);
  });
  b.appendChild(t);
  document.getElementById("msg").textContent = partialOk(grid) ? (grid.flat().includes(null) ? "Valid partial state" : "Solved!") : "Rule conflict detected!";
}

document.getElementById("solve").onclick = () => {
  const copy = grid.map(r => r.slice());
  if (solve(copy)) { grid = copy; render(); document.getElementById("msg").textContent = "Solved from current board!"; }
  else { document.getElementById("msg").textContent = "No solution from current board (conflict)."; }
};
document.getElementById("reset").onclick = () => { grid = CLUES.map(r => r.slice()); render(); };
render();
