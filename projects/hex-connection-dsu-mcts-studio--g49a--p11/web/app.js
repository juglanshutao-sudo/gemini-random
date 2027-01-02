(() => {
  "use strict";

  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const statusEl = document.getElementById("status");
  const moveCounterEl = document.getElementById("moveCounter");
  const aiModeEl = document.getElementById("aiMode");
  const undoBtn = document.getElementById("undoBtn");
  const resetBtn = document.getElementById("reset");
  const dsuRedGroupsEl = document.getElementById("dsuRedGroups");
  const dsuBlueGroupsEl = document.getElementById("dsuBlueGroups");
  const redBridgePill = document.getElementById("redBridgePill");
  const blueBridgePill = document.getElementById("blueBridgePill");
  const aiPolicyText = document.getElementById("aiPolicyText");
  const aiCellText = document.getElementById("aiCellText");
  const aiWinRateText = document.getElementById("aiWinRateText");
  const aiSimsText = document.getElementById("aiSimsText");
  const historyBox = document.getElementById("historyBox");

  const LOGICAL_W = 600;
  const LOGICAL_H = 440;
  const N = 7;
  const R = 24;
  const OX = 92;
  const OY = 68;
  const DIRS = [[-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0]];
  const COLS = ["A", "B", "C", "D", "E", "F", "G"];

  let board = [];
  let history = [];
  let over = false;
  let winPath = new Set();
  let hoverCell = null;
  let lastDpr = 0;

  class DSU {
    constructor(size) {
      this.parent = Array.from({ length: size }, (_, i) => i);
      this.rank = new Array(size).fill(0);
    }
    find(x) {
      while (this.parent[x] !== x) {
        this.parent[x] = this.parent[this.parent[x]];
        x = this.parent[x];
      }
      return x;
    }
    union(a, b) {
      let ra = this.find(a), rb = this.find(b);
      if (ra === rb) return false;
      if (this.rank[ra] < this.rank[rb]) [ra, rb] = [rb, ra];
      this.parent[rb] = ra;
      if (this.rank[ra] === this.rank[rb]) this.rank[ra]++;
      return true;
    }
  }

  function syncHiDPI() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (dpr !== lastDpr) {
      lastDpr = dpr;
      cv.width = Math.round(LOGICAL_W * dpr);
      cv.height = Math.round(LOGICAL_H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
  }

  function center(r, c) {
    return [OX + c * R * 1.78 + r * R * 0.89, OY + r * R * 1.54];
  }

  function hexLabel(r, c) {
    return `${COLS[c]}${r + 1}`;
  }

  function computeDSUStats(b, player) {
    const size = N * N;
    const vStart = size;
    const vEnd = size + 1;
    const dsu = new DSU(size + 2);
    const occupied = [];

    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        if (b[r][c] !== player) continue;
        const id = r * N + c;
        occupied.push(id);
        if (player === 1) {
          if (r === 0) dsu.union(id, vStart);
          if (r === N - 1) dsu.union(id, vEnd);
        } else {
          if (c === 0) dsu.union(id, vStart);
          if (c === N - 1) dsu.union(id, vEnd);
        }
        for (const [dr, dc] of DIRS) {
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < N && nc >= 0 && nc < N && b[nr][nc] === player) {
            dsu.union(id, nr * N + nc);
          }
        }
      }
    }

    const roots = new Set(occupied.map((id) => dsu.find(id)));
    return {
      groups: roots.size,
      bridged: dsu.find(vStart) === dsu.find(vEnd),
    };
  }

  function findWinningPath(p) {
    const vis = Array.from({ length: N }, () => Array(N).fill(false));
    const prev = Array.from({ length: N }, () => Array(N).fill(null));
    const q = [];

    for (let i = 0; i < N; i++) {
      const r = p === 1 ? 0 : i;
      const c = p === 1 ? i : 0;
      if (board[r][c] === p) {
        vis[r][c] = true;
        q.push([r, c]);
      }
    }

    while (q.length) {
      const [r, c] = q.shift();
      if ((p === 1 && r === N - 1) || (p === 2 && c === N - 1)) {
        const path = new Set();
        let cur = [r, c];
        while (cur) {
          path.add(`${cur[0]},${cur[1]}`);
          cur = prev[cur[0]][cur[1]];
        }
        return path;
      }
      for (const [dr, dc] of DIRS) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < N && nc >= 0 && nc < N && !vis[nr][nc] && board[nr][nc] === p) {
          vis[nr][nc] = true;
          prev[nr][nc] = [r, c];
          q.push([nr, nc]);
        }
      }
    }
    return null;
  }

  function checkWin(b, p) {
    return computeDSUStats(b, p).bridged;
  }

  function drawEdgeGuides() {
    ctx.save();
    ctx.lineCap = "round";
    ctx.lineWidth = 7;

    const tl = center(0, 0), tr = center(0, N - 1);
    const bl = center(N - 1, 0), br = center(N - 1, N - 1);

    ctx.strokeStyle = "#c83e2b";
    ctx.beginPath();
    ctx.moveTo(tl[0] - 18, tl[1] - 32);
    ctx.lineTo(tr[0] + 18, tr[1] - 32);
    ctx.moveTo(bl[0] - 18, bl[1] + 32);
    ctx.lineTo(br[0] + 18, br[1] + 32);
    ctx.stroke();

    ctx.strokeStyle = "#1d4ed8";
    ctx.beginPath();
    ctx.moveTo(tl[0] - 32, tl[1] - 10);
    ctx.lineTo(bl[0] - 32, bl[1] + 10);
    ctx.moveTo(tr[0] + 32, tr[1] - 10);
    ctx.lineTo(br[0] + 32, br[1] + 10);
    ctx.stroke();

    ctx.font = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
    ctx.fillStyle = "#4b525c";
    ctx.textAlign = "center";
    for (let c = 0; c < N; c++) {
      const [x, y] = center(0, c);
      ctx.fillText(COLS[c], x, y - 40);
    }
    ctx.textAlign = "right";
    for (let r = 0; r < N; r++) {
      const [x, y] = center(r, 0);
      ctx.fillText(String(r + 1), x - 38, y + 4);
    }
    ctx.restore();
  }

  function draw() {
    syncHiDPI();
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

    drawEdgeGuides();

    const lastMove = history.length ? history[history.length - 1] : null;

    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const [x, y] = center(r, c);
        const val = board[r][c];
        const isWin = winPath.has(`${r},${c}`);
        const isLast = lastMove && lastMove.r === r && lastMove.c === c;
        const isHover = !over && val === 0 && hoverCell && hoverCell[0] === r && hoverCell[1] === c;

        ctx.beginPath();
        for (let k = 0; k < 6; k++) {
          const a = Math.PI / 6 + (k * Math.PI) / 3;
          const px = x + (R - 1.5) * Math.cos(a);
          const py = y + (R - 1.5) * Math.sin(a);
          if (k === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.closePath();

        if (val === 1) ctx.fillStyle = "#c83e2b";
        else if (val === 2) ctx.fillStyle = "#1d4ed8";
        else if (isHover) ctx.fillStyle = "#f2dfd9";
        else ctx.fillStyle = "#ece8df";
        ctx.fill();

        ctx.strokeStyle = isWin ? "#1b1e23" : "#b8b0a1";
        ctx.lineWidth = isWin ? 3 : 1.2;
        ctx.stroke();

        if (isLast) {
          ctx.beginPath();
          ctx.arc(x, y, 4.2, 0, Math.PI * 2);
          ctx.fillStyle = "#f6f4ee";
          ctx.fill();
        }
      }
    }
  }

  function updateTelemetry() {
    const red = computeDSUStats(board, 1);
    const blue = computeDSUStats(board, 2);

    dsuRedGroupsEl.textContent = String(red.groups);
    dsuBlueGroupsEl.textContent = String(blue.groups);

    redBridgePill.textContent = red.bridged ? "BRIDGED" : "OPEN";
    redBridgePill.classList.toggle("bridged-red", red.bridged);

    blueBridgePill.textContent = blue.bridged ? "BRIDGED" : "OPEN";
    blueBridgePill.classList.toggle("bridged-blue", blue.bridged);

    moveCounterEl.textContent = `Move ${history.length}`;

    if (!history.length) {
      historyBox.innerHTML = `<span class="history-empty">Click any empty tile to place Terracotta Red.</span>`;
    } else {
      historyBox.innerHTML = history
        .map((m, idx) => {
          const cls = m.p === 1 ? "is-red" : "is-blue";
          const tag = m.p === 1 ? "R" : "B";
          return `<span class="move-tag ${cls}">${idx + 1}.${tag} ${hexLabel(m.r, m.c)}</span>`;
        })
        .join("");
    }
  }

  function setStatus(text, tone = "") {
    statusEl.textContent = text;
    statusEl.className = "status-banner" + (tone ? ` ${tone}` : "");
  }

  function chooseAIMove() {
    const empty = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        if (board[r][c] === 0) empty.push([r, c]);
      }
    }
    if (!empty.length) return null;

    const mode = aiModeEl.value;
    if (mode === "center") {
      empty.sort((a, b) => (Math.abs(a[0] - 3) + Math.abs(a[1] - 3)) - (Math.abs(b[0] - 3) + Math.abs(b[1] - 3)));
      return { r: empty[0][0], c: empty[0][1], policy: "Center Heuristic", winRate: null, sims: 0 };
    }

    // Immediate win check
    for (const [r, c] of empty) {
      board[r][c] = 2;
      const win = checkWin(board, 2);
      board[r][c] = 0;
      if (win) return { r, c, policy: "MCTS (Winning Move)", winRate: 1.0, sims: 1 };
    }

    // Light Monte Carlo rollout across empty cells (fast & deterministic-bounded)
    const simsPerMove = Math.max(4, Math.floor(120 / empty.length));
    let best = empty[0];
    let bestRate = -1;
    let totalSims = 0;

    for (const [r, c] of empty) {
      let wins = 0;
      for (let s = 0; s < simsPerMove; s++) {
        const sim = board.map((row) => row.slice());
        sim[r][c] = 2;
        const pool = empty.filter(([er, ec]) => er !== r || ec !== c);
        for (let i = pool.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          const tmp = pool[i];
          pool[i] = pool[j];
          pool[j] = tmp;
        }
        for (let i = 0; i < pool.length; i++) {
          const [pr, pc] = pool[i];
          sim[pr][pc] = i % 2 === 0 ? 1 : 2;
        }
        if (checkWin(sim, 2)) wins++;
        totalSims++;
      }
      const rate = wins / simsPerMove;
      if (rate > bestRate) {
        bestRate = rate;
        best = [r, c];
      }
    }

    return { r: best[0], c: best[1], policy: "Light MCTS", winRate: bestRate, sims: totalSims };
  }

  function aiMove() {
    const choice = chooseAIMove();
    if (!choice) return;
    board[choice.r][choice.c] = 2;
    history.push({ r: choice.r, c: choice.c, p: 2 });

    aiPolicyText.textContent = choice.policy;
    aiCellText.textContent = hexLabel(choice.r, choice.c);
    aiWinRateText.textContent = choice.winRate !== null ? `${Math.round(choice.winRate * 100)}%` : "—";
    aiSimsText.textContent = String(choice.sims);

    if (checkWin(board, 2)) {
      over = true;
      winPath = findWinningPath(2) || new Set();
      setStatus("Blue AI wins! Left ↔ Right bridge completed.", "win-blue");
    } else {
      setStatus("Red's turn (connect Top to Bottom)");
    }
    updateTelemetry();
    draw();
  }

  function hitTest(clientX, clientY) {
    const rect = cv.getBoundingClientRect();
    const mx = (clientX - rect.left) * (LOGICAL_W / rect.width);
    const my = (clientY - rect.top) * (LOGICAL_H / rect.height);
    let best = null;
    let bestD = R * 0.95;
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const [x, y] = center(r, c);
        const d = Math.hypot(mx - x, my - y);
        if (d < bestD) {
          bestD = d;
          best = [r, c];
        }
      }
    }
    return best;
  }

  cv.addEventListener("pointermove", (e) => {
    const cell = hitTest(e.clientX, e.clientY);
    const changed = JSON.stringify(cell) !== JSON.stringify(hoverCell);
    hoverCell = cell;
    if (changed) draw();
  });

  cv.addEventListener("pointerleave", () => {
    if (hoverCell) {
      hoverCell = null;
      draw();
    }
  });

  cv.addEventListener("click", (e) => {
    if (over) return;
    const best = hitTest(e.clientX, e.clientY);
    if (!best || board[best[0]][best[1]] !== 0) return;

    board[best[0]][best[1]] = 1;
    history.push({ r: best[0], c: best[1], p: 1 });

    if (checkWin(board, 1)) {
      over = true;
      winPath = findWinningPath(1) || new Set();
      setStatus("Red wins! Top ↔ Bottom bridge completed.", "win-red");
      updateTelemetry();
      draw();
      return;
    }

    updateTelemetry();
    draw();
    aiMove();
  });

  undoBtn.addEventListener("click", () => {
    if (!history.length) return;
    const popCount = history[history.length - 1].p === 2 && history.length >= 2 ? 2 : 1;
    for (let i = 0; i < popCount; i++) {
      const m = history.pop();
      if (m) board[m.r][m.c] = 0;
    }
    over = false;
    winPath = new Set();
    setStatus("Red's turn (connect Top to Bottom)");
    updateTelemetry();
    draw();
  });

  function reset() {
    board = Array.from({ length: N }, () => Array(N).fill(0));
    history = [];
    over = false;
    winPath = new Set();
    hoverCell = null;
    aiPolicyText.textContent = aiModeEl.value === "mcts" ? "Light MCTS" : "Center Heuristic";
    aiCellText.textContent = "—";
    aiWinRateText.textContent = "—";
    aiSimsText.textContent = "0";
    setStatus("Red's turn (connect Top to Bottom)");
    updateTelemetry();
    draw();
  }

  aiModeEl.addEventListener("change", () => {
    aiPolicyText.textContent = aiModeEl.value === "mcts" ? "Light MCTS" : "Center Heuristic";
  });

  window.addEventListener("resize", () => {
    lastDpr = 0;
    draw();
  });

  resetBtn.addEventListener("click", reset);
  reset();
})();
