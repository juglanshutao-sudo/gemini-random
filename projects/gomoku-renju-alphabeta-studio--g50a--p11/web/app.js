const N = 15, CELL = 32, PAD = 31, LOGICAL_SIZE = 510;
const HOSHI = [[3, 3], [3, 7], [3, 11], [7, 3], [7, 7], [7, 11], [11, 3], [11, 7], [11, 11]];
const COLS = "ABCDEFGHIJKLMNO";

let grid = Array.from({ length: N }, () => Array(N).fill(0));
let history = [];
let turn = 1, winner = 0, winLine = null;
let hoverPos = null;

function syncHiDPI(canvas, w, h) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}

function getWinLine(r, c, p) {
  const dirs = [[1, 0], [0, 1], [1, 1], [1, -1]];
  for (const [dr, dc] of dirs) {
    const line = [[r, c]];
    for (const s of [1, -1]) {
      let nr = r + dr * s, nc = c + dc * s;
      while (nr >= 0 && nr < N && nc >= 0 && nc < N && grid[nr][nc] === p) {
        line.push([nr, nc]);
        nr += dr * s;
        nc += dc * s;
      }
    }
    if (line.length >= 5) {
      line.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      return line;
    }
  }
  return null;
}

function checkWin(r, c, p) {
  return getWinLine(r, c, p) !== null;
}

function formatCoord(r, c) {
  return `${COLS[c]}${N - r}`;
}

function computeBoardTelemetry() {
  let black = 0, white = 0;
  let bestB = 0, bestW = 0;
  let score = 0;
  const dirs = [[1, 0], [0, 1], [1, 1], [1, -1]];
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const p = grid[r][c];
      if (p === 0) continue;
      if (p === 1) black++;
      else white++;
      for (const [dr, dc] of dirs) {
        const pr = r - dr, pc = c - dc;
        if (pr >= 0 && pr < N && pc >= 0 && pc < N && grid[pr][pc] === p) continue;
        let len = 0, nr = r, nc = c;
        while (nr >= 0 && nr < N && nc >= 0 && nc < N && grid[nr][nc] === p) {
          len++;
          nr += dr;
          nc += dc;
        }
        const openBack = pr >= 0 && pr < N && pc >= 0 && pc < N && grid[pr][pc] === 0 ? 1 : 0;
        const openFront = nr >= 0 && nr < N && nc >= 0 && nc < N && grid[nr][nc] === 0 ? 1 : 0;
        const openEnds = openBack + openFront;
        if (p === 1 && len > bestB) bestB = len;
        if (p === -1 && len > bestW) bestW = len;
        const weight = len >= 5 ? 10000 : len === 4 ? (openEnds === 2 ? 2000 : openEnds === 1 ? 400 : 0)
          : len === 3 ? (openEnds === 2 ? 220 : openEnds === 1 ? 35 : 0)
          : len === 2 ? (openEnds === 2 ? 24 : openEnds === 1 ? 4 : 0)
          : openEnds;
        score += p * weight;
      }
    }
  }
  return { black, white, bestB, bestW, score };
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const ctx = syncHiDPI(cv, LOGICAL_SIZE, LOGICAL_SIZE);
  const status = document.getElementById("status");
  const turnSwatch = document.getElementById("turnSwatch");
  const moveCountEl = document.getElementById("moveCount");
  const blackCountEl = document.getElementById("blackCount");
  const whiteCountEl = document.getElementById("whiteCount");
  const lastMoveEl = document.getElementById("lastMove");
  const bestRunEl = document.getElementById("bestRun");
  const evalScoreEl = document.getElementById("evalScore");
  const moveLogEl = document.getElementById("moveLog");
  const undoBtn = document.getElementById("undoBtn");
  const resetBtn = document.getElementById("resetBtn");

  function pointerToBoard(e) {
    const rect = cv.getBoundingClientRect();
    const scaleX = LOGICAL_SIZE / rect.width;
    const scaleY = LOGICAL_SIZE / rect.height;
    const x = (e.clientX - rect.left) * scaleX;
    const y = (e.clientY - rect.top) * scaleY;
    const c = Math.round((x - PAD) / CELL);
    const r = Math.round((y - PAD) / CELL);
    if (r >= 0 && r < N && c >= 0 && c < N) return { r, c };
    return null;
  }

  function updateUI() {
    const t = computeBoardTelemetry();
    moveCountEl.textContent = String(history.length);
    blackCountEl.textContent = String(t.black);
    whiteCountEl.textContent = String(t.white);
    bestRunEl.textContent = `${t.bestB} (B) / ${t.bestW} (W)`;
    evalScoreEl.textContent = t.score > 0 ? `+${t.score}` : String(t.score);
    undoBtn.disabled = history.length === 0;

    if (history.length > 0) {
      const last = history[history.length - 1];
      lastMoveEl.textContent = `${formatCoord(last.r, last.c)} (${last.p === 1 ? "B" : "W"})`;
    } else {
      lastMoveEl.textContent = "—";
    }

    if (winner !== 0) {
      status.textContent = `${winner === 1 ? "Black" : "White"} wins!`;
      turnSwatch.className = "stone-chip stone-chip-win";
    } else {
      status.textContent = `${turn === 1 ? "Black" : "White"} to move`;
      turnSwatch.className = turn === 1 ? "stone-chip stone-chip-black" : "stone-chip stone-chip-white";
    }

    moveLogEl.innerHTML = "";
    if (history.length === 0) {
      const li = document.createElement("li");
      li.className = "log-empty";
      li.textContent = "No stones placed yet. Click any intersection on the goban.";
      moveLogEl.appendChild(li);
    } else {
      const startIdx = Math.max(0, history.length - 20);
      for (let i = history.length - 1; i >= startIdx; i--) {
        const m = history[i];
        const li = document.createElement("li");
        const isLast = i === history.length - 1;
        li.className = `${m.p === 1 ? "log-black" : "log-white"}${isLast ? " log-last" : ""}`;
        const label = document.createElement("span");
        label.textContent = `#${i + 1} ${m.p === 1 ? "Black" : "White"}`;
        const coord = document.createElement("span");
        coord.textContent = formatCoord(m.r, m.c);
        li.append(label, coord);
        moveLogEl.appendChild(li);
      }
    }
  }

  function draw() {
    ctx.clearRect(0, 0, LOGICAL_SIZE, LOGICAL_SIZE);

    // Subtle warm kaya wood base
    const wood = ctx.createLinearGradient(0, 0, LOGICAL_SIZE, LOGICAL_SIZE);
    wood.addColorStop(0, "#ebd09c");
    wood.addColorStop(0.5, "#e5c38a");
    wood.addColorStop(1, "#dbb574");
    ctx.fillStyle = wood;
    ctx.fillRect(0, 0, LOGICAL_SIZE, LOGICAL_SIZE);

    // Subtle horizontal wood grain fibers
    ctx.strokeStyle = "rgba(120, 82, 28, 0.08)";
    ctx.lineWidth = 1;
    for (let y = 8; y < LOGICAL_SIZE; y += 14) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.bezierCurveTo(LOGICAL_SIZE * 0.35, y + 2, LOGICAL_SIZE * 0.65, y - 2, LOGICAL_SIZE, y + 1);
      ctx.stroke();
    }

    // Coordinates along margin
    ctx.fillStyle = "rgba(59, 42, 20, 0.78)";
    ctx.font = "600 10px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let i = 0; i < N; i++) {
      const px = PAD + i * CELL;
      const py = PAD + i * CELL;
      ctx.fillText(COLS[i], px, 13);
      ctx.fillText(COLS[i], px, LOGICAL_SIZE - 13);
      ctx.fillText(String(N - i), 13, py);
      ctx.fillText(String(N - i), LOGICAL_SIZE - 13, py);
    }

    // Goban grid lines
    ctx.strokeStyle = "#3b2a14";
    for (let i = 0; i < N; i++) {
      const pos = PAD + i * CELL;
      ctx.lineWidth = i === 0 || i === N - 1 ? 1.5 : 1;
      ctx.beginPath();
      ctx.moveTo(PAD, pos);
      ctx.lineTo(PAD + (N - 1) * CELL, pos);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(pos, PAD);
      ctx.lineTo(pos, PAD + (N - 1) * CELL);
      ctx.stroke();
    }

    // Star points (hoshi)
    ctx.fillStyle = "#3b2a14";
    for (const [hr, hc] of HOSHI) {
      ctx.beginPath();
      ctx.arc(PAD + hc * CELL, PAD + hr * CELL, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }

    // Hover preview stone
    if (hoverPos && !winner && grid[hoverPos.r][hoverPos.c] === 0) {
      const hx = PAD + hoverPos.c * CELL;
      const hy = PAD + hoverPos.r * CELL;
      ctx.save();
      ctx.beginPath();
      ctx.arc(hx, hy, 12.5, 0, Math.PI * 2);
      ctx.fillStyle = turn === 1 ? "rgba(28, 25, 23, 0.28)" : "rgba(250, 250, 247, 0.6)";
      ctx.fill();
      ctx.strokeStyle = turn === 1 ? "rgba(28, 25, 23, 0.45)" : "rgba(59, 42, 20, 0.35)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.restore();
    }

    // Stones
    const last = history.length > 0 ? history[history.length - 1] : null;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const p = grid[r][c];
        if (p === 0) continue;
        const cx = PAD + c * CELL;
        const cy = PAD + r * CELL;

        // Soft stone drop shadow
        ctx.beginPath();
        ctx.arc(cx + 1.4, cy + 2.2, 13.2, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(28, 25, 23, 0.24)";
        ctx.fill();

        // Stone body gradient (sumi slate vs clamshell white)
        const grad = ctx.createRadialGradient(cx - 4, cy - 4, 2, cx, cy, 13.5);
        if (p === 1) {
          grad.addColorStop(0, "#4a443f");
          grad.addColorStop(0.65, "#1c1917");
          grad.addColorStop(1, "#0f0d0c");
        } else {
          grad.addColorStop(0, "#ffffff");
          grad.addColorStop(0.75, "#fafaf7");
          grad.addColorStop(1, "#d9d2c5");
        }
        ctx.beginPath();
        ctx.arc(cx, cy, 13.2, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();
        ctx.strokeStyle = p === 1 ? "#141210" : "#9c9282";
        ctx.lineWidth = 0.85;
        ctx.stroke();

        // Crimson last-move marker
        if (last && last.r === r && last.c === c) {
          ctx.beginPath();
          ctx.arc(cx, cy, 4.2, 0, Math.PI * 2);
          ctx.fillStyle = "#b91c1c";
          ctx.fill();
          ctx.strokeStyle = p === 1 ? "#fafaf7" : "#7f1d1d";
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }
    }

    // Winning five-in-a-row line
    if (winLine && winLine.length >= 2) {
      const start = winLine[0];
      const end = winLine[winLine.length - 1];
      ctx.save();
      ctx.strokeStyle = "#b91c1c";
      ctx.lineWidth = 3.5;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(PAD + start[1] * CELL, PAD + start[0] * CELL);
      ctx.lineTo(PAD + end[1] * CELL, PAD + end[0] * CELL);
      ctx.stroke();
      ctx.restore();
    }
  }

  function placeStone(r, c) {
    if (winner || grid[r][c] !== 0) return;
    grid[r][c] = turn;
    history.push({ r, c, p: turn });
    const line = getWinLine(r, c, turn);
    if (line) {
      winner = turn;
      winLine = line;
    } else {
      turn = -turn;
    }
    updateUI();
    draw();
  }

  cv.addEventListener("pointermove", (e) => {
    const pos = pointerToBoard(e);
    const changed = (pos === null) !== (hoverPos === null) ||
      (pos && hoverPos && (pos.r !== hoverPos.r || pos.c !== hoverPos.c));
    if (changed) {
      hoverPos = pos;
      draw();
    }
  });

  cv.addEventListener("pointerleave", () => {
    if (hoverPos !== null) {
      hoverPos = null;
      draw();
    }
  });

  cv.addEventListener("click", (e) => {
    const pos = pointerToBoard(e);
    if (pos) placeStone(pos.r, pos.c);
  });

  undoBtn.addEventListener("click", () => {
    if (history.length === 0) return;
    const last = history.pop();
    grid[last.r][last.c] = 0;
    turn = last.p;
    winner = 0;
    winLine = null;
    updateUI();
    draw();
  });

  resetBtn.addEventListener("click", () => {
    grid = Array.from({ length: N }, () => Array(N).fill(0));
    history = [];
    turn = 1;
    winner = 0;
    winLine = null;
    hoverPos = null;
    updateUI();
    draw();
  });

  updateUI();
  draw();
}
