const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const CELL = 84, PAD = 12;
const INITIAL = [
  { id: "C", r: 0, c: 1, h: 2, w: 2, color: "#c0392b" },
  { id: "V1", r: 0, c: 0, h: 2, w: 1, color: "#2980b9" },
  { id: "V2", r: 0, c: 3, h: 2, w: 1, color: "#2980b9" },
  { id: "H1", r: 2, c: 1, h: 1, w: 2, color: "#d4ac0d" },
  { id: "S1", r: 3, c: 1, h: 1, w: 1, color: "#27ae60" },
  { id: "S2", r: 3, c: 2, h: 1, w: 1, color: "#27ae60" },
];
let blocks = INITIAL.map((b) => ({ ...b }));
let selected = "C", moves = 0;

function occupied(skipId) {
  const g = Array.from({ length: 5 }, () => Array(4).fill(null));
  for (const b of blocks) if (b.id !== skipId) for (let dr = 0; dr < b.h; dr++) for (let dc = 0; dc < b.w; dc++) g[b.r + dr][b.c + dc] = b.id;
  return g;
}
function tryMove(id, dr, dc) {
  const b = blocks.find((x) => x.id === id);
  if (!b) return false;
  const nr = b.r + dr, nc = b.c + dc;
  if (nr < 0 || nc < 0 || nr + b.h > 5 || nc + b.w > 4) return false;
  const g = occupied(id);
  for (let rr = nr; rr < nr + b.h; rr++) for (let cc = nc; cc < nc + b.w; cc++) if (g[rr][cc]) return false;
  b.r = nr; b.c = nc; moves += 1; draw(); return true;
}
function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const b of blocks) {
    ctx.fillStyle = b.color;
    ctx.fillRect(PAD + b.c * CELL + 3, PAD + b.r * CELL + 3, b.w * CELL - 6, b.h * CELL - 6);
    if (selected === b.id) { ctx.strokeStyle = "#fff"; ctx.lineWidth = 3; ctx.strokeRect(PAD + b.c * CELL + 3, PAD + b.r * CELL + 3, b.w * CELL - 6, b.h * CELL - 6); }
  }
  const cao = blocks.find((x) => x.id === "C");
  statusEl.textContent = (cao.r === 3 && cao.c === 1) ? `Solved in ${moves} moves!` : `Moves: ${moves} | Selected: ${selected}`;
}
canvas.addEventListener("click", (e) => {
  const rect = canvas.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left - PAD) / CELL), r = Math.floor((e.clientY - rect.top - PAD) / CELL);
  const hit = blocks.find((b) => r >= b.r && r < b.r + b.h && c >= b.c && c < b.c + b.w);
  if (hit) { selected = hit.id; draw(); return; }
  const sel = blocks.find((b) => b.id === selected);
  if (sel) {
    const dr = r < sel.r ? -1 : (r >= sel.r + sel.h ? 1 : 0);
    const dc = c < sel.c ? -1 : (c >= sel.c + sel.w ? 1 : 0);
    if (Math.abs(dr) + Math.abs(dc) === 1) tryMove(selected, dr, dc);
  }
});
window.addEventListener("keydown", (e) => {
  const map = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] };
  if (map[e.key]) { e.preventDefault(); tryMove(selected, map[e.key][0], map[e.key][1]); }
});
document.getElementById("hint").onclick = () => {
  for (const b of blocks) for (const [dr, dc] of [[1,0],[0,-1],[0,1],[-1,0]]) if (tryMove(b.id, dr, dc)) return;
};
document.getElementById("reset").onclick = () => { blocks = INITIAL.map((b) => ({ ...b })); moves = 0; selected = "C"; draw(); };
draw();
