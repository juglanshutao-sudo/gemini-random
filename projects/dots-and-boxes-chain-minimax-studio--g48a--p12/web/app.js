const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const scoreYouEl = document.getElementById("scoreYou");
const scoreAiEl = document.getElementById("scoreAi");
const turnBadgeEl = document.getElementById("turnBadge");
const cntSafeEl = document.getElementById("cntSafe");
const cntTwoEl = document.getElementById("cntTwo");
const cntThreeEl = document.getElementById("cntThree");
const cntDoneEl = document.getElementById("cntDone");

const R = 3, C = 3, PAD = 60, STEP = 100, LOGICAL = 420;
const BLUE = "#2563EB";
const RED = "#DC2626";
const INK = "#262626";
const OPEN_EDGE = "#DED9CE";

let h = [], v = [], hWho = [], vWho = [], owner = [];
let scores = { 1: 0, "-1": 0 };
let turn = 1, gameGen = 0, timerId = null;
let hoverEdge = null;

function init() {
  gameGen++;
  if (timerId) { clearTimeout(timerId); timerId = null; }
  h = Array.from({ length: R + 1 }, () => Array(C).fill(false));
  v = Array.from({ length: R }, () => Array(C + 1).fill(false));
  hWho = Array.from({ length: R + 1 }, () => Array(C).fill(0));
  vWho = Array.from({ length: R }, () => Array(C + 1).fill(0));
  owner = Array.from({ length: R }, () => Array(C).fill(0));
  scores = { 1: 0, "-1": 0 };
  turn = 1;
  hoverEdge = null;
  draw();
}

function boxSides(r, c) {
  return (h[r][c] ? 1 : 0) + (h[r + 1][c] ? 1 : 0) + (v[r][c] ? 1 : 0) + (v[r][c + 1] ? 1 : 0);
}

function claim(kind, r, c) {
  if (kind === "h") {
    if (h[r][c]) return false;
    h[r][c] = true;
    hWho[r][c] = turn;
  } else {
    if (v[r][c]) return false;
    v[r][c] = true;
    vWho[r][c] = turn;
  }
  let gained = 0;
  for (let br = 0; br < R; br++) {
    for (let bc = 0; bc < C; bc++) {
      if (owner[br][bc] === 0 && boxSides(br, bc) === 4) {
        owner[br][bc] = turn;
        scores[turn]++;
        gained++;
      }
    }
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
    for (let br = 0; br < R; br++) {
      for (let bc = 0; bc < C; bc++) {
        if (owner[br][bc] === 0) {
          const s = boxSides(br, bc);
          if (s === 4) complete++;
          else if (s === 3) give3++;
        }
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

function updateHud() {
  let safe = 0, two = 0, three = 0, done = 0;
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      if (owner[r][c] !== 0) done++;
      else {
        const s = boxSides(r, c);
        if (s <= 1) safe++;
        else if (s === 2) two++;
        else if (s === 3) three++;
      }
    }
  }
  cntSafeEl.textContent = String(safe);
  cntTwoEl.textContent = String(two);
  cntThreeEl.textContent = String(three);
  cntDoneEl.textContent = `${done} / ${R * C}`;
  scoreYouEl.textContent = String(scores[1]);
  scoreAiEl.textContent = String(scores[-1]);

  const over = scores[1] + scores[-1] === R * C;
  const msg = over
    ? (scores[1] === scores[-1] ? "Draw!" : scores[1] > scores[-1] ? "You Win!" : "AI Wins!")
    : (turn === 1 ? "Your turn" : "AI thinking...");

  turnBadgeEl.textContent = msg;
  turnBadgeEl.classList.toggle("is-ai", !over && turn === -1);
  turnBadgeEl.classList.toggle("is-over", over);
  statsEl.textContent = `You: ${scores[1]} | AI: ${scores[-1]}\n${msg}`;
}

function draw() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = "100%";
  cv.style.maxWidth = `${LOGICAL}px`;
  cv.style.aspectRatio = "1 / 1";
  cv.width = LOGICAL * dpr;
  cv.height = LOGICAL * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  // Subtle cream grid paper surface inside canvas
  ctx.fillStyle = "#FCFBF7";
  ctx.fillRect(0, 0, LOGICAL, LOGICAL);
  ctx.strokeStyle = "rgba(120, 113, 108, 0.14)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 20; i < LOGICAL; i += 20) {
    ctx.moveTo(i + 0.5, 0); ctx.lineTo(i + 0.5, LOGICAL);
    ctx.moveTo(0, i + 0.5); ctx.lineTo(LOGICAL, i + 0.5);
  }
  ctx.stroke();

  // Claimed boxes with pen initials
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      if (owner[r][c] !== 0) {
        const isYou = owner[r][c] === 1;
        ctx.fillStyle = isYou ? "rgba(37, 99, 235, 0.14)" : "rgba(220, 38, 38, 0.14)";
        ctx.fillRect(PAD + c * STEP + 4, PAD + r * STEP + 4, STEP - 8, STEP - 8);
        ctx.fillStyle = isYou ? BLUE : RED;
        ctx.font = "700 26px ui-monospace, Menlo, monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(isYou ? "Y" : "AI", PAD + (c + 0.5) * STEP, PAD + (r + 0.5) * STEP + 1);
      }
    }
  }

  // Hover preview edge
  if (hoverEdge && turn === 1 && scores[1] + scores[-1] < R * C) {
    const [k, r, c] = hoverEdge;
    ctx.strokeStyle = "rgba(37, 99, 235, 0.42)";
    ctx.lineWidth = 5;
    ctx.lineCap = "round";
    ctx.setLineDash([7, 6]);
    ctx.beginPath();
    if (k === "h") {
      ctx.moveTo(PAD + c * STEP, PAD + r * STEP);
      ctx.lineTo(PAD + (c + 1) * STEP, PAD + r * STEP);
    } else {
      ctx.moveTo(PAD + c * STEP, PAD + r * STEP);
      ctx.lineTo(PAD + c * STEP, PAD + (r + 1) * STEP);
    }
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Horizontal edges
  ctx.lineCap = "round";
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c < C; c++) {
      ctx.lineWidth = h[r][c] ? 5 : 3;
      ctx.strokeStyle = h[r][c] ? (hWho[r][c] === 1 ? BLUE : RED) : OPEN_EDGE;
      ctx.beginPath();
      ctx.moveTo(PAD + c * STEP, PAD + r * STEP);
      ctx.lineTo(PAD + (c + 1) * STEP, PAD + r * STEP);
      ctx.stroke();
    }
  }

  // Vertical edges
  for (let r = 0; r < R; r++) {
    for (let c = 0; c <= C; c++) {
      ctx.lineWidth = v[r][c] ? 5 : 3;
      ctx.strokeStyle = v[r][c] ? (vWho[r][c] === 1 ? BLUE : RED) : OPEN_EDGE;
      ctx.beginPath();
      ctx.moveTo(PAD + c * STEP, PAD + r * STEP);
      ctx.lineTo(PAD + c * STEP, PAD + (r + 1) * STEP);
      ctx.stroke();
    }
  }

  // Dots in graphite ink
  ctx.fillStyle = INK;
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c <= C; c++) {
      ctx.beginPath();
      ctx.arc(PAD + c * STEP, PAD + r * STEP, 6, 0, 2 * Math.PI);
      ctx.fill();
    }
  }

  updateHud();
}

function findNearestOpenEdge(e) {
  const rect = cv.getBoundingClientRect();
  const x = ((e.clientX - rect.left) * LOGICAL) / rect.width;
  const y = ((e.clientY - rect.top) * LOGICAL) / rect.height;
  let best = null, bestD = 20;
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c < C; c++) {
      const d = Math.hypot(x - (PAD + (c + 0.5) * STEP), y - (PAD + r * STEP));
      if (d < bestD && !h[r][c]) { bestD = d; best = ["h", r, c]; }
    }
  }
  for (let r = 0; r < R; r++) {
    for (let c = 0; c <= C; c++) {
      const d = Math.hypot(x - (PAD + c * STEP), y - (PAD + (r + 0.5) * STEP));
      if (d < bestD && !v[r][c]) { bestD = d; best = ["v", r, c]; }
    }
  }
  return best;
}

cv.addEventListener("mousemove", (e) => {
  if (turn !== 1 || scores[1] + scores[-1] === R * C) return;
  const next = findNearestOpenEdge(e);
  const changed = JSON.stringify(next) !== JSON.stringify(hoverEdge);
  if (changed) {
    hoverEdge = next;
    draw();
  }
});

cv.addEventListener("mouseleave", () => {
  if (hoverEdge !== null) {
    hoverEdge = null;
    draw();
  }
});

cv.onclick = (e) => {
  if (turn !== 1 || scores[1] + scores[-1] === R * C) return;
  const best = findNearestOpenEdge(e);
  if (best && claim(best[0], best[1], best[2])) {
    hoverEdge = null;
    draw();
    if (turn === -1) {
      const myGen = gameGen;
      timerId = setTimeout(() => { if (myGen === gameGen) aiTurn(); }, 200);
    }
  }
};

document.getElementById("resetBtn").onclick = init;
init();
