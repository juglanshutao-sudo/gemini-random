const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const info = document.getElementById("info");
const SIZE = 400;
const CELL = SIZE / 4;
let board = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];

function setupHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = SIZE + "px";
  cv.style.height = SIZE + "px";
  cv.width = Math.round(SIZE * dpr);
  cv.height = Math.round(SIZE * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
setupHiDPI();

function lineConflicts(tiles) {
  const n = tiles.length;
  if (n < 2) return 0;
  const adj = Array.from({length: n}, () => new Set());
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) if (tiles[i] > tiles[j]) { adj[i].add(j); adj[j].add(i); }
  let removed = 0;
  while (true) {
    let best = 0;
    for (let i = 1; i < n; i++) if (adj[i].size > adj[best].size) best = i;
    if (adj[best].size === 0) break;
    for (const nb of adj[best]) adj[nb].delete(best);
    adj[best].clear();
    removed++;
  }
  return 2 * removed;
}
function mlc(b) {
  let d = 0;
  for (let i = 0; i < 16; i++) {
    const v = b[i]; if (!v) continue;
    d += Math.abs(Math.floor(i / 4) - Math.floor((v - 1) / 4)) + Math.abs((i % 4) - ((v - 1) % 4));
  }
  for (let r = 0; r < 4; r++) {
    const row = [];
    for (let c = 0; c < 4; c++) { const v = b[r * 4 + c]; if (v && Math.floor((v - 1) / 4) === r) row.push(v); }
    d += lineConflicts(row);
  }
  for (let c = 0; c < 4; c++) {
    const col = [];
    for (let r = 0; r < 4; r++) { const v = b[r * 4 + c]; if (v && (v - 1) % 4 === c) col.push(v); }
    d += lineConflicts(col);
  }
  return d;
}
function inversions(b) {
  const t = b.filter(x => x !== 0); let inv = 0;
  for (let i = 0; i < t.length; i++) for (let j = i + 1; j < t.length; j++) if (t[i] > t[j]) inv++;
  return inv;
}
function isSolvable(b) {
  const inv = inversions(b), br = 4 - Math.floor(b.indexOf(0) / 4);
  return br % 2 === 1 ? inv % 2 === 0 : inv % 2 === 1;
}
function draw() {
  ctx.fillStyle = "#0f172a"; ctx.fillRect(0, 0, SIZE, SIZE);
  for (let i = 0; i < 16; i++) {
    const v = board[i]; if (!v) continue;
    const r = Math.floor(i / 4), c = i % 4;
    ctx.fillStyle = v === i + 1 ? "#0284c7" : "#334155";
    ctx.fillRect(c * CELL + 4, r * CELL + 4, CELL - 8, CELL - 8);
    ctx.fillStyle = "#f8fafc"; ctx.font = "bold 28px system-ui"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(String(v), c * CELL + CELL / 2, r * CELL + CELL / 2);
  }
  info.textContent = `Solvable: ${isSolvable(board)} | Inversions: ${inversions(board)} | MLC Heuristic: ${mlc(board)}`;
}
cv.addEventListener("click", e => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left) / (rect.width / 4));
  const r = Math.floor((e.clientY - rect.top) / (rect.height / 4));
  if (r < 0 || r >= 4 || c < 0 || c >= 4) return;
  const idx = r * 4 + c, z = board.indexOf(0);
  const zr = Math.floor(z / 4), zc = z % 4;
  if (Math.abs(r - zr) + Math.abs(c - zc) === 1) {
    [board[idx], board[z]] = [board[z], board[idx]];
    draw();
  }
});
document.getElementById("shufBtn").addEventListener("click", () => {
  board = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
  let prevZ = -1;
  for (let k = 0; k < 40; k++) {
    const z = board.indexOf(0), r = Math.floor(z / 4), c = z % 4, nb = [];
    if (r > 0) nb.push(z - 4); if (r < 3) nb.push(z + 4); if (c > 0) nb.push(z - 1); if (c < 3) nb.push(z + 1);
    const filtered = nb.filter(x => x !== prevZ);
    const pick = filtered[Math.floor(Math.random() * filtered.length)];
    [board[z], board[pick]] = [board[pick], board[z]];
    prevZ = z;
  }
  draw();
});
document.getElementById("swapBtn").addEventListener("click", () => {
  board = [1,2,3,4,5,6,7,8,9,10,11,12,13,15,14,0]; draw();
});
draw();
