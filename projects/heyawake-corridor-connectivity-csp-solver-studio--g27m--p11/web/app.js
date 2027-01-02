const ROWS = 4, COLS = 4;
const ROOMS = [
  { name: "R1", cells: [[0, 0], [0, 1], [1, 0], [1, 1]], clue: 1 },
  { name: "R2", cells: [[0, 2], [0, 3], [1, 2], [1, 3]], clue: 1 },
  { name: "R3", cells: [[2, 0], [2, 1], [3, 0], [3, 1]], clue: 1 },
  { name: "R4", cells: [[2, 2], [2, 3], [3, 2], [3, 3]], clue: 2 },
];
let grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));

function roomOf(r, c) {
  return ROOMS.findIndex((rm) => rm.cells.some(([rr, cc]) => rr === r && cc === c));
}

function diagnose(g) {
  const roomCounts = ROOMS.map((rm) => rm.cells.filter(([r, c]) => g[r][c] === 1).length);
  const cluesOk = ROOMS.every((rm, i) => rm.clue === null || roomCounts[i] === rm.clue);

  const adjPairs = [];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      if (g[r][c] === 1) {
        if (r + 1 < ROWS && g[r + 1][c] === 1) adjPairs.push([[r, c], [r + 1, c]]);
        if (c + 1 < COLS && g[r][c + 1] === 1) adjPairs.push([[r, c], [r, c + 1]]);
      }
    }
  }
  const adjOk = adjPairs.length === 0;

  const whites = [];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      if (g[r][c] === 0) whites.push([r, c]);
    }
  }
  let reachable = 0;
  if (whites.length) {
    const seen = new Set([`${whites[0][0]},${whites[0][1]}`]);
    const q = [whites[0]];
    while (q.length) {
      const [r, c] = q.shift();
      for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
        const nr = r + dr, nc = c + dc, k = `${nr},${nc}`;
        if (nr >= 0 && nr < ROWS && nc >= 0 && nc < COLS && g[nr][nc] === 0 && !seen.has(k)) {
          seen.add(k);
          q.push([nr, nc]);
        }
      }
    }
    reachable = seen.size;
  }
  const connOk = reachable === whites.length;

  let lineOk = true;
  for (let r = 0; r < ROWS; r++) {
    const rs = new Set();
    for (let c = 0; c < COLS; c++) {
      if (g[r][c] === 0) {
        rs.add(roomOf(r, c));
        if (rs.size >= 3) lineOk = false;
      } else rs.clear();
    }
  }
  for (let c = 0; c < COLS; c++) {
    const rs = new Set();
    for (let r = 0; r < ROWS; r++) {
      if (g[r][c] === 0) {
        rs.add(roomOf(r, c));
        if (rs.size >= 3) lineOk = false;
      } else rs.clear();
    }
  }

  return {
    roomCounts,
    cluesOk,
    adjPairs,
    adjOk,
    reachable,
    totalWhites: whites.length,
    connOk,
    lineOk,
    valid: cluesOk && adjOk && connOk && lineOk,
  };
}

function isValid(g) {
  return diagnose(g).valid;
}

function solveCSP() {
  const g = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  let nodes = 0;
  function bt(pos) {
    nodes++;
    if (pos === ROWS * COLS) return isValid(g);
    const r = Math.floor(pos / COLS), c = pos % COLS;
    for (const v of [0, 1]) {
      g[r][c] = v;
      if (v === 1 && ((r > 0 && g[r - 1][c] === 1) || (c > 0 && g[r][c - 1] === 1))) continue;
      if (bt(pos + 1)) return true;
    }
    return false;
  }
  const ok = bt(0);
  return ok ? g : null;
}

if (typeof document !== "undefined") {
  const canvas = document.getElementById("board");
  const ctx = canvas.getContext("2d");
  const statusEl = document.getElementById("status");
  const roomLedgerEl = document.getElementById("roomLedger");
  const cellCountMeta = document.getElementById("cellCountMeta");
  const reachStat = document.getElementById("reachStat");
  const adjStat = document.getElementById("adjStat");
  const solverMeta = document.getElementById("solverMeta");

  const LOGICAL_SIZE = 360;
  let lastDpr = 0;

  function syncDPR() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (dpr !== lastDpr) {
      lastDpr = dpr;
      canvas.width = Math.round(LOGICAL_SIZE * dpr);
      canvas.height = Math.round(LOGICAL_SIZE * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
  }

  function setAxiom(id, ok) {
    const el = document.getElementById(id);
    if (!el) return;
    el.classList.toggle("is-pass", ok);
    el.classList.toggle("is-fail", !ok);
    const badge = el.querySelector(".ax-state");
    if (badge) badge.textContent = ok ? "PASS" : "CHECK";
  }

  function draw() {
    syncDPR();
    const s = LOGICAL_SIZE / COLS;
    const d = diagnose(grid);

    ctx.clearRect(0, 0, LOGICAL_SIZE, LOGICAL_SIZE);

    // Subtle moss tint on satisfied rooms
    ROOMS.forEach((rm, idx) => {
      const ok = d.roomCounts[idx] === rm.clue;
      for (const [r, c] of rm.cells) {
        if (grid[r][c] === 1) {
          ctx.fillStyle = "#1c1917";
        } else if (ok) {
          ctx.fillStyle = "#f1f6f1";
        } else {
          ctx.fillStyle = "#fffdf8";
        }
        ctx.fillRect(c * s, r * s, s, s);
        ctx.strokeStyle = "#d6cfc2";
        ctx.lineWidth = 1;
        ctx.strokeRect(c * s, r * s, s, s);
      }
    });

    // Cedar room borders
    ctx.strokeStyle = "#92400e";
    ctx.lineWidth = 4;
    ctx.strokeRect(0, 0, 2 * s, 2 * s);
    ctx.strokeRect(2 * s, 0, 2 * s, 2 * s);
    ctx.strokeRect(0, 2 * s, 2 * s, 2 * s);
    ctx.strokeRect(2 * s, 2 * s, 2 * s, 2 * s);

    // Adjacent conflict markers
    if (d.adjPairs.length) {
      ctx.save();
      ctx.strokeStyle = "#dc2626";
      ctx.lineWidth = 3;
      ctx.setLineDash([4, 3]);
      for (const [[r1, c1], [r2, c2]] of d.adjPairs) {
        ctx.beginPath();
        ctx.moveTo((c1 + 0.5) * s, (r1 + 0.5) * s);
        ctx.lineTo((c2 + 0.5) * s, (r2 + 0.5) * s);
        ctx.stroke();
      }
      ctx.restore();
    }

    // Room clue numbers
    ctx.font = "700 22px Georgia, 'Iowan Old Style', serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ROOMS.forEach((rm, idx) => {
      const [r, c] = rm.cells[0];
      const dark = grid[r][c] === 1;
      const ok = d.roomCounts[idx] === rm.clue;
      ctx.fillStyle = dark ? "#fffdf8" : (ok ? "#15803d" : "#92400e");
      ctx.fillText(String(rm.clue), c * s + 10, r * s + 8);
    });

    // Update room ledger UI
    roomLedgerEl.innerHTML = ROOMS.map((rm, idx) => {
      const cnt = d.roomCounts[idx];
      const cls = cnt === rm.clue ? "is-ok" : (cnt > rm.clue ? "is-over" : "");
      return `<div class="room-pill ${cls}"><span>${rm.name}</span><span class="room-val">${cnt} / ${rm.clue}</span></div>`;
    }).join("");

    setAxiom("ax-clues", d.cluesOk);
    setAxiom("ax-adj", d.adjOk);
    setAxiom("ax-conn", d.connOk);
    setAxiom("ax-line", d.lineOk);

    const shaded = ROWS * COLS - d.totalWhites;
    cellCountMeta.textContent = `${shaded} / ${ROWS * COLS} shaded`;
    reachStat.textContent = `${d.reachable} / ${d.totalWhites}`;
    adjStat.textContent = String(d.adjPairs.length);

    statusEl.textContent = d.valid
      ? "Valid Heyawake Solution!"
      : "Incomplete / Constraint Violation";
    statusEl.classList.toggle("is-valid", d.valid);
    statusEl.classList.toggle("is-invalid", !d.valid && shaded > 0);
  }

  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const c = Math.max(0, Math.min(COLS - 1, Math.floor(((e.clientX - rect.left) / rect.width) * COLS)));
    const r = Math.max(0, Math.min(ROWS - 1, Math.floor(((e.clientY - rect.top) / rect.height) * ROWS)));
    grid[r][c] = 1 - grid[r][c];
    solverMeta.textContent = `Toggled (${r + 1}, ${c + 1})`;
    draw();
  });

  document.getElementById("solveBtn").addEventListener("click", () => {
    const t0 = performance.now();
    const sol = solveCSP();
    const ms = (performance.now() - t0).toFixed(2);
    if (sol) {
      grid = sol;
      solverMeta.textContent = `Solved in ${ms} ms`;
      draw();
    } else {
      solverMeta.textContent = "No solution found";
    }
  });

  document.getElementById("hintBtn").addEventListener("click", () => {
    const sol = solveCSP();
    if (!sol) return;
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        if (grid[r][c] !== sol[r][c]) {
          grid[r][c] = sol[r][c];
          solverMeta.textContent = `Hint applied at (${r + 1}, ${c + 1})`;
          draw();
          return;
        }
      }
    }
    solverMeta.textContent = "Board already matches solution";
  });

  document.getElementById("clearBtn").addEventListener("click", () => {
    grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    solverMeta.textContent = "Board cleared";
    draw();
  });

  window.addEventListener("resize", () => {
    lastDpr = 0;
    draw();
  });

  draw();
}
