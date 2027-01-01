const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const R = 3, C = 3, PAD = 60, STEP = 100, LOGICAL = 420;
let h = [], v = [], owner = [], scores = { 1: 0, "-1": 0 }, turn = 1, gameGen = 0, timerId = null;

function init() {
  gameGen++;
  if (timerId) { clearTimeout(timerId); timerId = null; }
  h = Array.from({ length: R + 1 }, () => Array(C).fill(false));
  v = Array.from({ length: R }, () => Array(C + 1).fill(false));
  owner = Array.from({ length: R }, () => Array(C).fill(0));
  scores = { 1: 0, "-1": 0 }; turn = 1;
  draw();
}

function boxSides(r, c) { return (h[r][c] ? 1 : 0) + (h[r + 1][c] ? 1 : 0) + (v[r][c] ? 1 : 0) + (v[r][c + 1] ? 1 : 0); }

function claim(kind, r, c) {
  if (kind === "h") { if (h[r][c]) return false; h[r][c] = true; }
  else { if (v[r][c]) return false; v[r][c] = true; }
  let gained = 0;
  for (let br = 0; br < R; br++) for (let bc = 0; bc < C; bc++) {
    if (owner[br][bc] === 0 && boxSides(br, bc) === 4) { owner[br][bc] = turn; scores[turn]++; gained++; }
  }
  if (gained === 0) turn = -turn;
  return true;
}

function aiTurn() {
  const myGen = gameGen;
  if (turn !== -1 || scores[1] + scores[-1] === R * C) return;
  const mvs = [];
  for (let r = 0; r <= R; r++) for (let c = 0; c < C; c++) if (!h[r][c]) mvs.push(["h", r, c]);
  for (let r = 0; r < R; r++) for (let c = 0; c <= C; c++) if (!v[r][c]) mvs.push(["v", r, c]);
  let pick = mvs[0], best = -1e9;
  for (const [k, r, c] of mvs) {
    if (k === "h") h[r][c] = true; else v[r][c] = true;
    let complete = 0, give3 = 0;
    for (let br = 0; br < R; br++) for (let bc = 0; bc < C; bc++) {
      if (owner[br][bc] === 0) {
        const s = boxSides(br, bc);
        if (s === 4) complete++;
        else if (s === 3) give3++;
      }
    }
    if (k === "h") h[r][c] = false; else v[r][c] = false;
    const sc = complete * 50 - give3 * 10;
    if (sc > best) { best = sc; pick = [k, r, c]; }
  }
  if (myGen !== gameGen) return;
  claim(pick[0], pick[1], pick[2]);
  draw();
  if (turn === -1 && scores[1] + scores[-1] < R * C) {
    timerId = setTimeout(() => { if (myGen === gameGen) aiTurn(); }, 220);
  }
}

function draw() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = `${LOGICAL}px`; cv.style.height = `${LOGICAL}px`;
  cv.width = LOGICAL * dpr; cv.height = LOGICAL * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, LOGICAL, LOGICAL);
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    if (owner[r][c] !== 0) {
      ctx.fillStyle = owner[r][c] === 1 ? "rgba(56,189,248,0.35)" : "rgba(244,63,94,0.35)";
      ctx.fillRect(PAD + c * STEP + 4, PAD + r * STEP + 4, STEP - 8, STEP - 8);
    }
  }
  ctx.lineWidth = 5;
  for (let r = 0; r <= R; r++) for (let c = 0; c < C; c++) {
    ctx.strokeStyle = h[r][c] ? "#38bdf8" : "#1e293b";
    ctx.beginPath(); ctx.moveTo(PAD + c * STEP, PAD + r * STEP); ctx.lineTo(PAD + (c + 1) * STEP, PAD + r * STEP); ctx.stroke();
  }
  for (let r = 0; r < R; r++) for (let c = 0; c <= C; c++) {
    ctx.strokeStyle = v[r][c] ? "#38bdf8" : "#1e293b";
    ctx.beginPath(); ctx.moveTo(PAD + c * STEP, PAD + r * STEP); ctx.lineTo(PAD + c * STEP, PAD + (r + 1) * STEP); ctx.stroke();
  }
  ctx.fillStyle = "#f8fafc";
  for (let r = 0; r <= R; r++) for (let c = 0; c <= C; c++) {
    ctx.beginPath(); ctx.arc(PAD + c * STEP, PAD + r * STEP, 6, 0, 2 * Math.PI); ctx.fill();
  }
  const over = scores[1] + scores[-1] === R * C;
  const msg = over
    ? (scores[1] === scores[-1] ? "Draw!" : scores[1] > scores[-1] ? "You Win!" : "AI Wins!")
    : (turn === 1 ? "Your turn" : "AI thinking...");
  statsEl.textContent = `You: ${scores[1]} | AI: ${scores[-1]}
${msg}`;
}

cv.onclick = (e) => {
  if (turn !== 1 || scores[1] + scores[-1] === R * C) return;
  const rect = cv.getBoundingClientRect();
  const x = (e.clientX - rect.left) * LOGICAL / rect.width;
  const y = (e.clientY - rect.top) * LOGICAL / rect.height;
  let best = null, bestD = 18;
  for (let r = 0; r <= R; r++) for (let c = 0; c < C; c++) {
    const d = Math.hypot(x - (PAD + (c + 0.5) * STEP), y - (PAD + r * STEP));
    if (d < bestD && !h[r][c]) { bestD = d; best = ["h", r, c]; }
  }
  for (let r = 0; r < R; r++) for (let c = 0; c <= C; c++) {
    const d = Math.hypot(x - (PAD + c * STEP), y - (PAD + (r + 0.5) * STEP));
    if (d < bestD && !v[r][c]) { bestD = d; best = ["v", r, c]; }
  }
  if (best && claim(best[0], best[1], best[2])) {
    draw();
    if (turn === -1) {
      const myGen = gameGen;
      timerId = setTimeout(() => { if (myGen === gameGen) aiTurn(); }, 200);
    }
  }
};
document.getElementById("resetBtn").onclick = init;
init();
