// Masyu Pearl-Loop CSP Studio — Interactive Edge Toggling + Real-Time Pearl & Single-Loop Verification
const PUZZLES = [
  { name: "4×4 Sanctuary", N: 4, pearls: { "0,0": "B", "0,2": "W", "3,3": "B", "2,0": "W" },
    sol: [[0,0],[0,1],[0,2],[0,3],[1,3],[2,3],[3,3],[3,2],[3,1],[3,0],[2,0],[1,0]] },
  { name: "4×4 Twin Pearls", N: 4, pearls: { "0,0": "B", "1,3": "W", "3,3": "B", "3,1": "W" },
    sol: [[0,0],[0,1],[0,2],[0,3],[1,3],[2,3],[3,3],[3,2],[3,1],[3,0],[2,0],[1,0]] },
  { name: "5×5 Kyoto Garden", N: 5, pearls: { "0,0": "B", "0,1": "W", "0,4": "B", "1,4": "W", "4,4": "B", "4,3": "W", "4,0": "B" },
    sol: [[0,0],[0,1],[0,2],[0,3],[0,4],[1,4],[2,4],[3,4],[4,4],[4,3],[4,2],[4,1],[4,0],[3,0],[2,0],[1,0]] }
];

const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
let pIdx = 0, edges = new Set();

const ekey = (r1, c1, r2, c2) => (r1 < r2 || (r1 === r2 && c1 < c2)) ? `${r1},${c1}-${r2},${c2}` : `${r2},${c2}-${r1},${c1}`;

function validateLoop() {
  const p = PUZZLES[pIdx], adj = new Map();
  for (const k of edges) {
    const [a, b] = k.split("-");
    if (!adj.has(a)) adj.set(a, []);
    if (!adj.has(b)) adj.set(b, []);
    adj.get(a).push(b); adj.get(b).push(a);
  }
  if (adj.size === 0) return { ok: false, msg: "No segments placed yet." };
  for (const [node, nbrs] of adj.entries()) if (nbrs.length !== 2) return { ok: false, msg: `Open endpoint or branch at (${node}).` };
  // Single connected component check
  const start = adj.keys().next().value, seen = new Set([start]), q = [start];
  while (q.length) {
    const u = q.shift();
    for (const v of adj.get(u)) if (!seen.has(v)) { seen.add(v); q.push(v); }
  }
  if (seen.size !== adj.size) return { ok: false, msg: "Loop has multiple disconnected components." };
  // Check every pearl (including full Masyu adjacent-cell turn/straight rules)
  const isStraight = (k) => {
    const [a, b] = adj.get(k).map(s => s.split(",").map(Number));
    return (a[0] === b[0]) || (a[1] === b[1]);
  };
  for (const [pk, kind] of Object.entries(p.pearls)) {
    if (!adj.has(pk)) return { ok: false, msg: `Pearl at (${pk}) not visited.` };
    const straight = isStraight(pk);
    const nbrs = adj.get(pk);
    if (kind === "W") {
      if (!straight) return { ok: false, msg: `White pearl (${pk}) must go straight through.` };
      if (!nbrs.some(nb => !isStraight(nb))) return { ok: false, msg: `White pearl (${pk}) must turn 90° in at least one adjacent cell.` };
    }
    if (kind === "B") {
      if (straight) return { ok: false, msg: `Black pearl (${pk}) must make a 90° turn.` };
      if (!nbrs.every(nb => isStraight(nb))) return { ok: false, msg: `Black pearl (${pk}) must go straight through both adjacent cells.` };
    }
  }
  return { ok: true, msg: "Valid single Masyu loop satisfying every pearl!" };
}

function draw() {
  if (!ctx) return;
  const p = PUZZLES[pIdx], N = p.N, W = 440, pad = 28, cell = (W - pad * 2) / N;
  ctx.fillStyle = "#fcfaf5"; ctx.fillRect(0, 0, W, W);

  // Grid cells
  ctx.strokeStyle = "#d6cfc2"; ctx.lineWidth = 1.2;
  for (let i = 0; i <= N; i++) {
    ctx.beginPath(); ctx.moveTo(pad + i * cell, pad); ctx.lineTo(pad + i * cell, pad + N * cell); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(pad, pad + i * cell); ctx.lineTo(pad + N * cell, pad + i * cell); ctx.stroke();
  }

  // Loop segments
  ctx.strokeStyle = "#0f766e"; ctx.lineWidth = 5; ctx.lineCap = "round";
  for (const k of edges) {
    const [[r1, c1], [r2, c2]] = k.split("-").map(s => s.split(",").map(Number));
    ctx.beginPath();
    ctx.moveTo(pad + (c1 + 0.5) * cell, pad + (r1 + 0.5) * cell);
    ctx.lineTo(pad + (c2 + 0.5) * cell, pad + (r2 + 0.5) * cell);
    ctx.stroke();
  }

  // Pearls
  for (const [pk, kind] of Object.entries(p.pearls)) {
    const [r, c] = pk.split(",").map(Number);
    const cx = pad + (c + 0.5) * cell, cy = pad + (r + 0.5) * cell;
    ctx.fillStyle = kind === "B" ? "#18181b" : "#ffffff";
    ctx.beginPath(); ctx.arc(cx, cy, cell * 0.24, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#18181b"; ctx.lineWidth = 2.5; ctx.stroke();
  }

  const v = validateLoop();
  document.getElementById("statusBadge").textContent = v.ok ? "Loop Solved!" : `${edges.size} Segments`;
  document.getElementById("statusLog").textContent = v.msg;
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 440 * dpr; cv.height = 440 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  cv.addEventListener("click", e => {
    const rect = cv.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 440;
    const y = ((e.clientY - rect.top) / rect.height) * 440;
    const N = PUZZLES[pIdx].N, pad = 28, cell = (440 - pad * 2) / N;
    let best = null, bestD = 26;
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
      const cx = pad + (c + 0.5) * cell, cy = pad + (r + 0.5) * cell;
      if (c + 1 < N) {
        const d = Math.hypot(x - (cx + cell / 2), y - cy);
        if (d < bestD) { bestD = d; best = ekey(r, c, r, c + 1); }
      }
      if (r + 1 < N) {
        const d = Math.hypot(x - cx, y - (cy + cell / 2));
        if (d < bestD) { bestD = d; best = ekey(r, c, r + 1, c); }
      }
    }
    if (best) { if (edges.has(best)) edges.delete(best); else edges.add(best); draw(); }
  });

  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    pIdx = Number(btn.dataset.idx); edges.clear(); draw();
  }));
  document.getElementById("btnSolve").addEventListener("click", () => {
    edges.clear();
    const s = PUZZLES[pIdx].sol;
    for (let i = 0; i < s.length; i++) {
      const [r1, c1] = s[i], [r2, c2] = s[(i + 1) % s.length];
      edges.add(ekey(r1, c1, r2, c2));
    }
    draw();
  });
  document.getElementById("btnClear").addEventListener("click", () => { edges.clear(); draw(); });
  draw();
}
