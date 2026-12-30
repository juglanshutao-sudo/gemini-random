const canvas = document.getElementById("board");
const ctx = canvas ? canvas.getContext("2d") : null;
const PALETTE = ["#bfdbfe", "#bbf7d0", "#fef08a", "#fecaca", "#ddd6fe", "#fed7aa", "#a5f3fc", "#fbcfe8"];
let N = 6, clues = [], solution = [], userRects = [], dragStart = null, dragCur = null;

function generatePuzzle(n) {
  N = n;
  let rects = [[0, 0, n - 1, n - 1]];
  while (true) {
    const big = rects.filter(([r0, c0, r1, c1]) => (r1 - r0 + 1) * (c1 - c0 + 1) > 4);
    if (!big.length) break;
    const pick = big[Math.floor(Math.random() * big.length)];
    rects = rects.filter((r) => r !== pick);
    const [r0, c0, r1, c1] = pick;
    const h = r1 - r0 + 1, w = c1 - c0 + 1;
    if (h >= w && h > 1) {
      const cut = r0 + Math.floor(Math.random() * (h - 1));
      rects.push([r0, c0, cut, c1], [cut + 1, c0, r1, c1]);
    } else {
      const cut = c0 + Math.floor(Math.random() * (w - 1));
      rects.push([r0, c0, r1, cut], [r0, cut + 1, r1, c1]);
    }
  }
  solution = rects;
  clues = rects.map(([r0, c0, r1, c1]) => [
    r0 + Math.floor(Math.random() * (r1 - r0 + 1)),
    c0 + Math.floor(Math.random() * (c1 - c0 + 1)),
    (r1 - r0 + 1) * (c1 - c0 + 1),
  ]);
  userRects = [];
  render();
}

function render() {
  if (!ctx) return;
  const cell = canvas.width / N;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  userRects.forEach(([r0, c0, r1, c1], idx) => {
    ctx.fillStyle = PALETTE[idx % PALETTE.length];
    ctx.fillRect(c0 * cell, r0 * cell, (c1 - c0 + 1) * cell, (r1 - r0 + 1) * cell);
    ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 3;
    ctx.strokeRect(c0 * cell, r0 * cell, (c1 - c0 + 1) * cell, (r1 - r0 + 1) * cell);
  });
  ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 1;
  for (let i = 0; i <= N; i++) {
    ctx.beginPath(); ctx.moveTo(i * cell, 0); ctx.lineTo(i * cell, canvas.height); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, i * cell); ctx.lineTo(canvas.width, i * cell); ctx.stroke();
  }
  if (dragStart && dragCur) {
    const r0 = Math.min(dragStart[0], dragCur[0]), r1 = Math.max(dragStart[0], dragCur[0]);
    const c0 = Math.min(dragStart[1], dragCur[1]), c1 = Math.max(dragStart[1], dragCur[1]);
    ctx.strokeStyle = "#2563eb"; ctx.lineWidth = 3;
    ctx.strokeRect(c0 * cell, r0 * cell, (c1 - c0 + 1) * cell, (r1 - r0 + 1) * cell);
  }
  ctx.fillStyle = "#0f172a"; ctx.font = `bold ${Math.floor(cell * 0.42)}px system-ui`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  clues.forEach(([r, c, a]) => ctx.fillText(String(a), (c + 0.5) * cell, (r + 0.5) * cell));
}

function cellFromEvent(e) {
  const rect = canvas.getBoundingClientRect();
  const cell = rect.width / N;
  return [
    Math.max(0, Math.min(N - 1, Math.floor((e.clientY - rect.top) / cell))),
    Math.max(0, Math.min(N - 1, Math.floor((e.clientX - rect.left) / cell))),
  ];
}

if (typeof document !== "undefined" && canvas) {
  canvas.addEventListener("mousedown", (e) => { dragStart = cellFromEvent(e); dragCur = dragStart; render(); });
  canvas.addEventListener("mousemove", (e) => { if (dragStart) { dragCur = cellFromEvent(e); render(); } });
  window.addEventListener("mouseup", () => {
    if (dragStart && dragCur) {
      const r0 = Math.min(dragStart[0], dragCur[0]), r1 = Math.max(dragStart[0], dragCur[0]);
      const c0 = Math.min(dragStart[1], dragCur[1]), c1 = Math.max(dragStart[1], dragCur[1]);
      userRects.push([r0, c0, r1, c1]);
    }
    dragStart = dragCur = null; checkWin(); render();
  });
  document.getElementById("newBtn").addEventListener("click", () => generatePuzzle(Number(document.getElementById("sizeSel").value)));
  document.getElementById("solveBtn").addEventListener("click", () => { userRects = solution.slice(); document.getElementById("status").textContent = `Solved: ${solution.length} rectangles.`; render(); });
  document.getElementById("clearBtn").addEventListener("click", () => { userRects = []; render(); });
  generatePuzzle(6);
}

function validateRects() {
  const seen = new Set();
  for (const [r0, c0, r1, c1] of userRects) {
    const area = (r1 - r0 + 1) * (c1 - c0 + 1);
    const inside = clues.filter(([r, c]) => r >= r0 && r <= r1 && c >= c0 && c <= c1);
    if (inside.length !== 1 || inside[0][2] !== area) return false;
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
      const k = r * N + c;
      if (seen.has(k)) return false;
      seen.add(k);
    }
  }
  return seen.size === N * N;
}
function checkWin() {
  const st = document.getElementById("status");
  if (!st) return;
  if (validateRects()) st.textContent = "Solved! Every rectangle matches its clue area with zero overlap.";
}
