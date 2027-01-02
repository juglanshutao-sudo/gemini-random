const N = 4, STEP = 70, PAD = 55;
const PEARLS = {"0,0":"B","0,3":"B","3,0":"B","3,3":"B","0,1":"W","2,3":"W"};
const SOLVED = ["0,0-0,1","0,1-0,2","0,2-0,3","0,3-1,3","1,3-2,3","2,3-3,3","3,3-3,2","3,2-3,1","3,1-3,0","3,0-2,0","2,0-1,0","1,0-0,0"];
let edges = new Set();
const cv = document.getElementById("c"), ctx = cv.getContext("2d"), st = document.getElementById("status");
const normEdge = (a, b) => a < b ? `${a}-${b}` : `${b}-${a}`;

function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.strokeStyle = "#334155"; ctx.lineWidth = 1;
  for (let i = 0; i < N; i++) {
    ctx.beginPath(); ctx.moveTo(PAD + i*STEP, PAD); ctx.lineTo(PAD + i*STEP, PAD + (N-1)*STEP); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(PAD, PAD + i*STEP); ctx.lineTo(PAD + (N-1)*STEP, PAD + i*STEP); ctx.stroke();
  }
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 6;
  for (const e of edges) {
    const [a, b] = e.split("-").map(s => s.split(",").map(Number));
    ctx.beginPath(); ctx.moveTo(PAD + a[1]*STEP, PAD + a[0]*STEP); ctx.lineTo(PAD + b[1]*STEP, PAD + b[0]*STEP); ctx.stroke();
  }
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const k = `${r},${c}`, x = PAD + c*STEP, y = PAD + r*STEP;
    ctx.fillStyle = "#64748b"; ctx.beginPath(); ctx.arc(x, y, 4, 0, 7); ctx.fill();
    if (PEARLS[k]) {
      ctx.beginPath(); ctx.arc(x, y, 13, 0, 7);
      ctx.fillStyle = PEARLS[k] === "B" ? "#020617" : "#f8fafc"; ctx.fill();
      ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 2; ctx.stroke();
    }
  }
}

cv.onclick = (ev) => {
  const rect = cv.getBoundingClientRect(), mx = ev.clientX - rect.left, my = ev.clientY - rect.top;
  let best = null, bestD = 22;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    if (c + 1 < N) { const d = Math.hypot(mx - (PAD + (c+0.5)*STEP), my - (PAD + r*STEP)); if (d < bestD) { bestD = d; best = normEdge(`${r},${c}`, `${r},${c+1}`); } }
    if (r + 1 < N) { const d = Math.hypot(mx - (PAD + c*STEP), my - (PAD + (r+0.5)*STEP)); if (d < bestD) { bestD = d; best = normEdge(`${r},${c}`, `${r+1},${c}`); } }
  }
  if (best) { edges.has(best) ? edges.delete(best) : edges.add(best); draw(); }
};
document.getElementById("solveBtn").onclick = () => { edges = new Set(SOLVED); st.textContent = "Solved: 12-edge valid Masyu loop."; draw(); };
document.getElementById("clearBtn").onclick = () => { edges.clear(); st.textContent = "Cleared."; draw(); };
document.getElementById("checkBtn").onclick = () => {
  const ok = edges.size === SOLVED.length && SOLVED.every(e => edges.has(e));
  st.textContent = ok ? "Valid Masyu loop!" : `Incomplete or invalid loop (${edges.size} edges).`;
};
draw();
