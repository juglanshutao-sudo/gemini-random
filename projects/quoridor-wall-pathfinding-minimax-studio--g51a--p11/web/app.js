// Quoridor Wall-Pathfinding Minimax Studio — Playable 9x9 Quoridor with BFS Validation & 2-Ply Alpha-Beta AI
const N = 9;
const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;

let pawns = [[8, 4], [0, 4]];
let wallsLeft = [10, 10];
let hWalls = new Set();
let vWalls = new Set();
let turn = 0;
let mode = "move";
let showBfs = true;
let gameOver = false;
let aiTimer = null;
let matchId = 0;
let hoverWall = null;

function isBlocked(r1, c1, r2, c2) {
  if (r2 < 0 || r2 >= N || c2 < 0 || c2 >= N) return true;
  if (r2 === r1 + 1) return hWalls.has(`${r1},${c1}`) || hWalls.has(`${r1},${c1 - 1}`);
  if (r2 === r1 - 1) return hWalls.has(`${r2},${c1}`) || hWalls.has(`${r2},${c1 - 1}`);
  if (c2 === c1 + 1) return vWalls.has(`${r1},${c1}`) || vWalls.has(`${r1 - 1},${c1}`);
  if (c2 === c1 - 1) return vWalls.has(`${r1},${c2}`) || vWalls.has(`${r1 - 1},${c2}`);
  return true;
}

function bfsPath(player) {
  const goalRow = player === 0 ? 0 : N - 1;
  const start = pawns[player];
  const q = [[start[0], start[1]]];
  const parent = new Map([[`${start[0]},${start[1]}`, null]]);
  while (q.length) {
    const [r, c] = q.shift();
    if (r === goalRow) {
      const path = [];
      let cur = `${r},${c}`;
      while (cur) { path.push(cur.split(",").map(Number)); cur = parent.get(cur); }
      return path.reverse();
    }
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
      const nr = r + dr, nc = c + dc, key = `${nr},${nc}`;
      if (!parent.has(key) && !isBlocked(r, c, nr, nc)) {
        parent.set(key, `${r},${c}`);
        q.push([nr, nc]);
      }
    }
  }
  return null;
}

function legalPawnMoves(player) {
  const [r, c] = pawns[player];
  const [or, oc] = pawns[1 - player];
  const out = [];
  for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
    const nr = r + dr, nc = c + dc;
    if (isBlocked(r, c, nr, nc)) continue;
    if (nr === or && nc === oc) {
      const jr = nr + dr, jc = nc + dc;
      if (!isBlocked(nr, nc, jr, jc)) out.push([jr, jc]);
      else {
        for (const [sr, sc] of (dr !== 0 ? [[0,-1],[0,1]] : [[-1,0],[1,0]])) {
          if (!isBlocked(nr, nc, nr + sr, nc + sc)) out.push([nr + sr, nc + sc]);
        }
      }
    } else {
      out.push([nr, nc]);
    }
  }
  return out;
}

function canPlaceWall(orient, r, c) {
  if (r < 0 || r >= N - 1 || c < 0 || c >= N - 1) return false;
  const key = `${r},${c}`;
  if (hWalls.has(key) || vWalls.has(key)) return false;
  if (orient === "H" && (hWalls.has(`${r},${c - 1}`) || hWalls.has(`${r},${c + 1}`))) return false;
  if (orient === "V" && (vWalls.has(`${r - 1},${c}`) || vWalls.has(`${r + 1},${c}`))) return false;
  const set = orient === "H" ? hWalls : vWalls;
  set.add(key);
  const ok = Boolean(bfsPath(0) && bfsPath(1));
  set.delete(key);
  return ok;
}

function evaluateState() {
  if (pawns[1][0] === N - 1) return 1000;
  if (pawns[0][0] === 0) return -1000;
  const p0 = bfsPath(0), p1 = bfsPath(1);
  if (!p0 || !p1) return 0;
  return (p0.length - p1.length) * 10 + (wallsLeft[1] - wallsLeft[0]) * 1.5;
}

function candidateActions(player, includeWalls) {
  const actions = legalPawnMoves(player).map(([r, c]) => ({ type: "move", r, c }));
  if (includeWalls && wallsLeft[player] > 0) {
    const oppPath = bfsPath(1 - player);
    const seen = new Set();
    if (oppPath) {
      for (let i = 0; i < Math.min(3, oppPath.length - 1); i++) {
        const [r, c] = oppPath[i];
        for (const orient of ["H", "V"]) {
          for (const [wr, wc] of [[r - 1, c], [r, c], [r - 1, c - 1], [r, c - 1]]) {
            const k = `${orient}:${wr},${wc}`;
            if (!seen.has(k) && canPlaceWall(orient, wr, wc)) {
              seen.add(k);
              actions.push({ type: "wall", orient, wr, wc });
            }
          }
        }
      }
    }
  }
  return actions;
}

function minimax(depth, alpha, beta, maximizing) {
  if (depth === 0 || pawns[0][0] === 0 || pawns[1][0] === N - 1) return evaluateState();
  const player = maximizing ? 1 : 0;
  const actions = candidateActions(player, depth >= 2);
  if (maximizing) {
    let best = -Infinity;
    for (const act of actions) {
      const prevPawn = pawns[1];
      if (act.type === "move") pawns[1] = [act.r, act.c];
      else { (act.orient === "H" ? hWalls : vWalls).add(`${act.wr},${act.wc}`); wallsLeft[1]--; }
      const val = minimax(depth - 1, alpha, beta, false);
      if (act.type === "move") pawns[1] = prevPawn;
      else { (act.orient === "H" ? hWalls : vWalls).delete(`${act.wr},${act.wc}`); wallsLeft[1]++; }
      if (val > best) best = val;
      if (best > alpha) alpha = best;
      if (beta <= alpha) break;
    }
    return best;
  } else {
    let best = Infinity;
    for (const act of actions) {
      const prevPawn = pawns[0];
      if (act.type === "move") pawns[0] = [act.r, act.c];
      else { (act.orient === "H" ? hWalls : vWalls).add(`${act.wr},${act.wc}`); wallsLeft[0]--; }
      const val = minimax(depth - 1, alpha, beta, true);
      if (act.type === "move") pawns[0] = prevPawn;
      else { (act.orient === "H" ? hWalls : vWalls).delete(`${act.wr},${act.wc}`); wallsLeft[0]++; }
      if (val < best) best = val;
      if (best < beta) beta = best;
      if (beta <= alpha) break;
    }
    return best;
  }
}

function aiTurn(runId) {
  aiTimer = null;
  if (gameOver || runId !== matchId) return;
  const actions = candidateActions(1, true);
  let bestAct = actions[0], bestVal = -Infinity;
  for (const act of actions) {
    const prevPawn = pawns[1];
    if (act.type === "move") pawns[1] = [act.r, act.c];
    else { (act.orient === "H" ? hWalls : vWalls).add(`${act.wr},${act.wc}`); wallsLeft[1]--; }
    const val = minimax(1, -Infinity, Infinity, false);
    if (act.type === "move") pawns[1] = prevPawn;
    else { (act.orient === "H" ? hWalls : vWalls).delete(`${act.wr},${act.wc}`); wallsLeft[1]++; }
    if (val > bestVal) { bestVal = val; bestAct = act; }
  }
  if (bestAct && bestAct.type === "wall") {
    (bestAct.orient === "H" ? hWalls : vWalls).add(`${bestAct.wr},${bestAct.wc}`);
    wallsLeft[1]--;
    turn = 0;
    document.getElementById("statusLog").textContent = `Crimson AI (2-ply minimax) placed a ${bestAct.orient === "H" ? "horizontal" : "vertical"} wall at (${bestAct.wr + 1}, ${bestAct.wc + 1}). Your turn.`;
    draw();
    return;
  }
  if (bestAct && bestAct.type === "move") pawns[1] = [bestAct.r, bestAct.c];
  if (pawns[1][0] === N - 1) {
    gameOver = true;
    document.getElementById("statusLog").textContent = "Crimson AI reached the bottom edge and wins!";
  } else {
    turn = 0;
    document.getElementById("statusLog").textContent = "Crimson AI advanced (2-ply minimax). Your turn (Blue).";
  }
  draw();
}

function draw() {
  if (!ctx) return;
  const W = 540, s = W / N;
  ctx.fillStyle = "#3b2f26";
  ctx.fillRect(0, 0, W, W);

  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      ctx.fillStyle = r === 0 ? "#e2e8f5" : r === N - 1 ? "#f3e1df" : "#ede3d2";
      ctx.fillRect(c * s + 4, r * s + 4, s - 8, s - 8);
    }
  }

  const p0Path = bfsPath(0), p1Path = bfsPath(1);
  if (showBfs) {
    if (p0Path) {
      ctx.strokeStyle = "rgba(29, 78, 216, 0.55)";
      ctx.lineWidth = 3;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      p0Path.forEach(([r, c], i) => (i === 0 ? ctx.moveTo(c * s + s / 2, r * s + s / 2) : ctx.lineTo(c * s + s / 2, r * s + s / 2)));
      ctx.stroke();
    }
    if (p1Path) {
      ctx.strokeStyle = "rgba(185, 28, 28, 0.48)";
      ctx.lineWidth = 2.5;
      ctx.setLineDash([3, 5]);
      ctx.beginPath();
      p1Path.forEach(([r, c], i) => (i === 0 ? ctx.moveTo(c * s + s / 2 + 3, r * s + s / 2 + 3) : ctx.lineTo(c * s + s / 2 + 3, r * s + s / 2 + 3)));
      ctx.stroke();
    }
    ctx.setLineDash([]);
  }

  if (!gameOver && turn === 0 && mode === "move") {
    for (const [mr, mc] of legalPawnMoves(0)) {
      ctx.fillStyle = "rgba(29, 78, 216, 0.2)";
      ctx.fillRect(mc * s + 6, mr * s + 6, s - 12, s - 12);
    }
  }

  // Hover ghost wall preview
  if (!gameOver && turn === 0 && mode !== "move" && hoverWall && wallsLeft[0] > 0) {
    const { orient, wr, wc, legal } = hoverWall;
    ctx.fillStyle = legal ? "rgba(217, 138, 60, 0.65)" : "rgba(185, 28, 28, 0.55)";
    ctx.strokeStyle = legal ? "#fff7ed" : "#fecaca";
    ctx.lineWidth = 1.5;
    if (orient === "H") {
      ctx.fillRect(wc * s + 4, (wr + 1) * s - 4, s * 2 - 8, 8);
      ctx.strokeRect(wc * s + 4, (wr + 1) * s - 4, s * 2 - 8, 8);
    } else {
      ctx.fillRect((wc + 1) * s - 4, wr * s + 4, 8, s * 2 - 8);
      ctx.strokeRect((wc + 1) * s - 4, wr * s + 4, 8, s * 2 - 8);
    }
  }

  // Placed walls — high-contrast warm amber wood with light bevel (>= 4.5:1 against dark groove)
  for (const key of hWalls) {
    const [r, c] = key.split(",").map(Number);
    ctx.fillStyle = "#d98a3c";
    ctx.fillRect(c * s + 4, (r + 1) * s - 4, s * 2 - 8, 8);
    ctx.strokeStyle = "#f7e7d4";
    ctx.lineWidth = 1.25;
    ctx.strokeRect(c * s + 4.5, (r + 1) * s - 3.5, s * 2 - 9, 7);
  }
  for (const key of vWalls) {
    const [r, c] = key.split(",").map(Number);
    ctx.fillStyle = "#d98a3c";
    ctx.fillRect((c + 1) * s - 4, r * s + 4, 8, s * 2 - 8);
    ctx.strokeStyle = "#f7e7d4";
    ctx.lineWidth = 1.25;
    ctx.strokeRect((c + 1) * s - 3.5, r * s + 4.5, 7, s * 2 - 9);
  }

  const colors = ["#1d4ed8", "#b91c1c"];
  pawns.forEach(([r, c], idx) => {
    ctx.fillStyle = colors[idx];
    ctx.beginPath();
    ctx.arc(c * s + s / 2, r * s + s / 2, s * 0.28, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2.5;
    ctx.stroke();
  });

  document.getElementById("wP0").textContent = `${wallsLeft[0]} walls`;
  document.getElementById("wP1").textContent = `${wallsLeft[1]} walls`;
  document.getElementById("dP0").textContent = p0Path ? String(p0Path.length - 1) : "∞";
  document.getElementById("dP1").textContent = p1Path ? String(p1Path.length - 1) : "∞";
}

if (canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = 540 * dpr;
  canvas.height = 540 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  canvas.addEventListener("pointermove", e => {
    if (gameOver || turn !== 0 || mode === "move") {
      if (hoverWall) { hoverWall = null; draw(); }
      return;
    }
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (540 / rect.width);
    const y = (e.clientY - rect.top) * (540 / rect.height);
    const s = 540 / N;
    const wr = Math.min(N - 2, Math.max(0, Math.round(y / s) - 1));
    const wc = Math.min(N - 2, Math.max(0, Math.round(x / s) - 1));
    if (!hoverWall || hoverWall.wr !== wr || hoverWall.wc !== wc || hoverWall.orient !== mode) {
      hoverWall = { orient: mode, wr, wc, legal: canPlaceWall(mode, wr, wc) };
      draw();
    }
  });
  canvas.addEventListener("pointerleave", () => {
    if (hoverWall) { hoverWall = null; draw(); }
  });

  canvas.addEventListener("click", e => {
    if (gameOver || turn !== 0) return;
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (540 / rect.width);
    const y = (e.clientY - rect.top) * (540 / rect.height);
    const s = 540 / N;
    const r = Math.floor(y / s), c = Math.floor(x / s);

    if (mode === "move") {
      const legal = legalPawnMoves(0);
      if (legal.some(([mr, mc]) => mr === r && mc === c)) {
        pawns[0] = [r, c];
        if (r === 0) {
          gameOver = true;
          document.getElementById("statusLog").textContent = "Blue (You) reached the top row and win!";
          draw();
          return;
        }
        turn = 1;
        draw();
        const runId = matchId;
        aiTimer = setTimeout(() => aiTurn(runId), 220);
      }
    } else {
      if (wallsLeft[0] <= 0) {
        document.getElementById("statusLog").textContent = "No walls remaining. Switch to Move Pawn.";
        return;
      }
      const wr = Math.min(N - 2, Math.max(0, Math.round(y / s) - 1));
      const wc = Math.min(N - 2, Math.max(0, Math.round(x / s) - 1));
      if (!canPlaceWall(mode, wr, wc)) {
        document.getElementById("statusLog").textContent = "Illegal wall placement (overlaps or blocks all paths).";
        return;
      }
      (mode === "H" ? hWalls : vWalls).add(`${wr},${wc}`);
      wallsLeft[0]--;
      hoverWall = null;
      turn = 1;
      draw();
      const runId = matchId;
      aiTimer = setTimeout(() => aiTurn(runId), 220);
    }
  });

  document.querySelectorAll("#modeGroup button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#modeGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
      btn.setAttribute("aria-pressed", "true");
      mode = btn.dataset.mode;
      hoverWall = null;
      draw();
    });
  });
  document.getElementById("toggleBfs").addEventListener("change", e => { showBfs = e.target.checked; draw(); });
  document.getElementById("btnNew").addEventListener("click", () => {
    if (aiTimer) { clearTimeout(aiTimer); aiTimer = null; }
    matchId++;
    pawns = [[8, 4], [0, 4]];
    wallsLeft = [10, 10];
    hWalls.clear(); vWalls.clear();
    turn = 0; gameOver = false; hoverWall = null;
    document.getElementById("statusLog").textContent = "New match started. Your turn (Blue).";
    draw();
  });
  draw();
}
