const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const PRESETS = [
  { rows: 5, cols: 5, clues: { "2,2": [1, "L"], "0,4": [1, "L"] } },
  { rows: 6, cols: 6, clues: { "0,0": [1, "R"], "2,2": [1, "D"], "5,5": [1, "L"] } },
];
const ARROWS = { U: "↑", D: "↓", L: "←", R: "→" };
const DIRS = { U: [-1, 0], D: [1, 0], L: [0, -1], R: [0, 1] };

let puz = PRESETS[0];
let shaded = new Set();
let loopPath = [];

function key(r, c) { return `${r},${c}`; }

function getViolations() {
  const adjErr = new Set(), clueErr = new Set();
  for (const k of shaded) {
    const [r, c] = k.split(",").map(Number);
    for (const [dr, dc] of Object.values(DIRS)) {
      if (shaded.has(key(r + dr, c + dc))) adjErr.add(k);
    }
  }
  for (const [k, [cnt, d]] of Object.entries(puz.clues)) {
    const [r0, c0] = k.split(",").map(Number);
    const [dr, dc] = DIRS[d];
    let s = 0;
    for (let r = r0 + dr, c = c0 + dc; r >= 0 && r < puz.rows && c >= 0 && c < puz.cols; r += dr, c += dc) {
      if (shaded.has(key(r, c))) s++;
    }
    if (s > cnt) clueErr.add(k);
  }
  return { adjErr, clueErr };
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const cw = canvas.width / puz.cols, ch = canvas.height / puz.rows;
  const { adjErr, clueErr } = getViolations();
  for (let r = 0; r < puz.rows; r++) {
    for (let c = 0; c < puz.cols; c++) {
      const k = key(r, c);
      if (puz.clues[k]) ctx.fillStyle = clueErr.has(k) ? "#7f1d1d" : "#374151";
      else if (shaded.has(k)) ctx.fillStyle = adjErr.has(k) ? "#991b1b" : "#0f172a";
      else ctx.fillStyle = "#1e293b";
      ctx.fillRect(c * cw, r * ch, cw, ch);
      ctx.strokeStyle = "#4b5563";
      ctx.strokeRect(c * cw, r * ch, cw, ch);
      if (puz.clues[k]) {
        const [cnt, d] = puz.clues[k];
        ctx.fillStyle = "#fbbf24";
        ctx.font = "bold 20px system-ui";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(`${cnt}${ARROWS[d]}`, (c + 0.5) * cw, (r + 0.5) * ch);
      }
    }
  }
  if (loopPath.length > 1) {
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 4; ctx.beginPath();
    loopPath.forEach(([r, c], i) => {
      const x = (c + 0.5) * cw, y = (r + 0.5) * ch;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.closePath(); ctx.stroke();
  }
}

function findCycle(cells) {
  const n = cells.length;
  if (n < 4 || n % 2 !== 0) return null;
  const set = new Set(cells.map(([r, c]) => key(r, c)));
  const adj = new Map();
  for (const [r, c] of cells) {
    const k = key(r, c);
    const nbrs = Object.values(DIRS).map(([dr, dc]) => [r + dr, c + dc]).filter(([nr, nc]) => set.has(key(nr, nc)));
    if (nbrs.length < 2) return null;
    adj.set(k, nbrs);
  }
  // BFS connectedness check
  const start = cells[0], sk = key(start[0], start[1]);
  const seen = new Set([sk]), q = [start];
  while (q.length) {
    const u = q.shift();
    for (const v of adj.get(key(u[0], u[1]))) {
      const vk = key(v[0], v[1]);
      if (!seen.has(vk)) { seen.add(vk); q.push(v); }
    }
  }
  if (seen.size !== n) return null;

  const path = [start], vis = new Set([sk]);
  function dfs(u) {
    if (path.length === n) return adj.get(key(u[0], u[1])).some(([nr, nc]) => key(nr, nc) === sk);
    const cands = adj.get(key(u[0], u[1])).filter(([nr, nc]) => !vis.has(key(nr, nc)));
    cands.sort((a, b) =>
      adj.get(key(a[0], a[1])).filter(w => !vis.has(key(w[0], w[1]))).length -
      adj.get(key(b[0], b[1])).filter(w => !vis.has(key(w[0], w[1]))).length
    );
    for (const v of cands) {
      const vk = key(v[0], v[1]);
      vis.add(vk); path.push(v);
      if (dfs(v)) return true;
      path.pop(); vis.delete(vk);
    }
    return false;
  }
  return dfs(start) ? path : null;
}

function autoSolve() {
  const free = [];
  for (let r = 0; r < puz.rows; r++) for (let c = 0; c < puz.cols; c++) if (!puz.clues[key(r, c)]) free.push([r, c]);
  const rays = Object.entries(puz.clues).map(([k, [cnt, d]]) => {
    const [r0, c0] = k.split(",").map(Number);
    const [dr, dc] = DIRS[d];
    const ray = [];
    for (let r = r0 + dr, c = c0 + dc; r >= 0 && r < puz.rows && c >= 0 && c < puz.cols; r += dr, c += dc) {
      if (!puz.clues[key(r, c)]) ray.push(key(r, c));
    }
    return { ray, cnt };
  });
  const curShaded = new Set(), decided = new Set();
  function ok() {
    return rays.every(({ ray, cnt }) => {
      let s = 0, rem = 0;
      for (const rk of ray) { if (curShaded.has(rk)) s++; if (!decided.has(rk)) rem++; }
      return s <= cnt && s + rem >= cnt;
    });
  }
  function bt(idx) {
    if (idx === free.length) {
      if (!ok()) return null;
      const loopCells = free.filter(([r, c]) => !curShaded.has(key(r, c)));
      const cyc = findCycle(loopCells);
      return cyc ? [new Set(curShaded), cyc] : null;
    }
    const [r, c] = free[idx], k = key(r, c);
    decided.add(k);
    if (ok()) { const res = bt(idx + 1); if (res) return res; }
    const adjS = Object.values(DIRS).some(([dr, dc]) => curShaded.has(key(r + dr, c + dc)));
    if (!adjS) {
      curShaded.add(k);
      if (ok()) { const res = bt(idx + 1); if (res) return res; }
      curShaded.delete(k);
    }
    decided.delete(k);
    return null;
  }
  const ans = bt(0);
  if (ans) {
    shaded = ans[0]; loopPath = ans[1];
    document.getElementById("msg").textContent = `Solved! Shaded=${shaded.size}, Loop length=${loopPath.length}`;
  } else {
    document.getElementById("msg").textContent = "No valid solution found.";
  }
  draw();
}

canvas.addEventListener("click", (e) => {
  const rect = canvas.getBoundingClientRect();
  const c = Math.max(0, Math.min(puz.cols - 1, Math.floor(((e.clientX - rect.left) / rect.width) * puz.cols)));
  const r = Math.max(0, Math.min(puz.rows - 1, Math.floor(((e.clientY - rect.top) / rect.height) * puz.rows)));
  const k = key(r, c);
  if (puz.clues[k]) return;
  if (shaded.has(k)) shaded.delete(k); else shaded.add(k);
  loopPath = [];
  const { adjErr, clueErr } = getViolations();
  document.getElementById("msg").textContent = (adjErr.size || clueErr.size)
    ? `Rule violation: ${adjErr.size} adjacent-shade error(s), ${clueErr.size} clue overflow(s).`
    : `Shaded=${shaded.size} (no local violations).`;
  draw();
});
document.getElementById("btn-solve").onclick = autoSolve;
document.getElementById("btn-reset").onclick = () => {
  shaded.clear(); loopPath = [];
  document.getElementById("msg").textContent = "Board reset.";
  draw();
};
document.getElementById("preset").onchange = (e) => {
  puz = PRESETS[Number(e.target.value)]; shaded.clear(); loopPath = [];
  document.getElementById("msg").textContent = "Loaded preset.";
  draw();
};
draw();
