const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const sCols = document.getElementById("sCols");
const sRows = document.getElementById("sRows");
const sW = document.getElementById("sW");
const stat = document.getElementById("stat");

let cols = 5, rows = 3;
let hWalls = new Set(), vWalls = new Set();
const palette = ["#f59e0b", "#10b981", "#38bdf8", "#a855f7", "#f43f5e", "#eab308"];

function key(a, b) { return `${a},${b}`; }

function traceStrands() {
  const W = 2 * cols, H = 2 * rows;
  const visited = new Set();
  const strands = [];
  function bounce(x, y, dx, dy) {
    const nx = x + dx, ny = y + dy;
    let ndx = dx, ndy = dy;
    if (nx <= 0 || nx >= W) ndx = -ndx;
    else if (nx % 2 === 0 && ny % 2 === 1 && vWalls.has(key(nx / 2, (ny - 1) / 2))) ndx = -ndx;
    if (ny <= 0 || ny >= H) ndy = -ndy;
    else if (ny % 2 === 0 && nx % 2 === 1 && hWalls.has(key((nx - 1) / 2, ny / 2))) ndy = -ndy;
    return [nx, ny, ndx, ndy];
  }
  for (let c = 0; c < cols; c++) {
    for (let r = 0; r <= rows; r++) {
      const sx = 2 * c + 1, sy = 2 * r;
      for (const dx of [-1, 1]) for (const dy of [-1, 1]) {
        if ((sy === 0 && dy < 0) || (sy === H && dy > 0)) continue;
        const sk = `${sx},${sy},${dx},${dy}`;
        if (visited.has(sk)) continue;
        let cur = [sx, sy, dx, dy];
        const local = new Set();
        const cycle = [];
        const path = [];
        while (!local.has(cur.join(","))) {
          local.add(cur.join(","));
          cycle.push(cur);
          path.push({ x: cur[0] * 0.5, y: cur[1] * 0.5, over: (path.length % 2) === 0 });
          cur = bounce(cur[0], cur[1], cur[2], cur[3]);
        }
        cycle.forEach(st => {
          visited.add(st.join(","));
          const nb = bounce(st[0], st[1], st[2], st[3]);
          visited.add(`${nb[0]},${nb[1]},${-st[2]},${-st[3]}`);
        });
        if (path.length >= 4) strands.push(path);
      }
    }
  }
  return strands;
}

function render() {
  cols = parseInt(sCols.value, 10); rows = parseInt(sRows.value, 10);
  const rw = parseInt(sW.value, 10);
  document.getElementById("vCols").textContent = cols;
  document.getElementById("vRows").textContent = rows;
  document.getElementById("vW").textContent = rw;

  const pad = 50;
  const cell = Math.min((cv.width - 2 * pad) / cols, (cv.height - 2 * pad) / rows);
  const ox = (cv.width - cell * cols) / 2, oy = (cv.height - cell * rows) / 2;

  ctx.clearRect(0, 0, cv.width, cv.height);
  // Subtle grid & active break-walls
  ctx.strokeStyle = "#1e293b"; ctx.lineWidth = 1;
  for (let c = 0; c <= cols; c++) { ctx.beginPath(); ctx.moveTo(ox + c * cell, oy); ctx.lineTo(ox + c * cell, oy + rows * cell); ctx.stroke(); }
  for (let r = 0; r <= rows; r++) { ctx.beginPath(); ctx.moveTo(ox, oy + r * cell); ctx.lineTo(ox + cols * cell, oy + r * cell); ctx.stroke(); }

  const strands = traceStrands();
  stat.textContent = `Closed Strands: ${strands.length} (Break-walls: ${hWalls.size + vWalls.size})`;

  // Draw under-pass segments then over-pass segments with dark casing for crisp interlace
  for (const pass of [false, true]) {
    strands.forEach((st, idx) => {
      const color = palette[idx % palette.length];
      for (let i = 0; i < st.length; i++) {
        const a = st[i], b = st[(i + 1) % st.length];
        if (a.over !== pass) continue;
        const ax = ox + a.x * cell, ay = oy + a.y * cell, bx = ox + b.x * cell, by = oy + b.y * cell;
        ctx.lineCap = "round";
        ctx.strokeStyle = "#0c1018"; ctx.lineWidth = rw + 7;
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        ctx.strokeStyle = color; ctx.lineWidth = rw;
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
      }
    });
  }

  // Highlight break-walls
  ctx.strokeStyle = "#f43f5e"; ctx.lineWidth = 3;
  hWalls.forEach(w => { const [c, r] = w.split(",").map(Number); ctx.beginPath(); ctx.moveTo(ox + c * cell + 6, oy + r * cell); ctx.lineTo(ox + (c + 1) * cell - 6, oy + r * cell); ctx.stroke(); });
  vWalls.forEach(w => { const [c, r] = w.split(",").map(Number); ctx.beginPath(); ctx.moveTo(ox + c * cell, oy + r * cell + 6); ctx.lineTo(ox + c * cell, oy + (r + 1) * cell - 6); ctx.stroke(); });
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const mx = (e.clientX - rect.left) * (cv.width / rect.width);
  const my = (e.clientY - rect.top) * (cv.height / rect.height);
  const pad = 50;
  const cell = Math.min((cv.width - 2 * pad) / cols, (cv.height - 2 * pad) / rows);
  const ox = (cv.width - cell * cols) / 2, oy = (cv.height - cell * rows) / 2;
  let best = null, bestD = cell * 0.35;
  for (let c = 1; c < cols; c++) for (let r = 0; r < rows; r++) {
    const d = Math.hypot(mx - (ox + c * cell), my - (oy + (r + 0.5) * cell));
    if (d < bestD) { bestD = d; best = ["v", key(c, r)]; }
  }
  for (let c = 0; c < cols; c++) for (let r = 1; r < rows; r++) {
    const d = Math.hypot(mx - (ox + (c + 0.5) * cell), my - (oy + r * cell));
    if (d < bestD) { bestD = d; best = ["h", key(c, r)]; }
  }
  if (!best) return;
  const target = best[0] === "v" ? vWalls : hWalls;
  if (target.has(best[1])) target.delete(best[1]); else target.add(best[1]);
  render();
});

[sCols, sRows].forEach(el => el.addEventListener("input", () => { hWalls.clear(); vWalls.clear(); render(); }));
sW.addEventListener("input", render);
document.getElementById("btnClear").addEventListener("click", () => { hWalls.clear(); vWalls.clear(); render(); });
document.getElementById("btnSym").addEventListener("click", () => {
  hWalls.clear(); vWalls.clear();
  if (cols >= 4 && rows >= 3) { vWalls.add(key(1, 1)); vWalls.add(key(cols - 1, 1)); hWalls.add(key(Math.floor(cols/2), 1)); }
  render();
});
render();
