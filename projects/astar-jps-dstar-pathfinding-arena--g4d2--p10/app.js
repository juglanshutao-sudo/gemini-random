(function () {
  "use strict";

  const COLS = 30, ROWS = 21;
  const START = [2, 2], GOAL = [COLS - 3, ROWS - 3];
  const canvas = document.getElementById("grid-canvas");
  const ctx = canvas.getContext("2d");
  const algoSel = document.getElementById("algo-select");
  const benchBody = document.getElementById("bench-body");
  const statusPill = document.getElementById("status-pill");

  let grid = Array.from({ length: ROWS }, () => new Array(COLS).fill(0));
  let painting = false;
  let paintVal = 1;

  function loadSlalom() {
    grid = Array.from({ length: ROWS }, () => new Array(COLS).fill(0));
    for (let y = 0; y < ROWS - 4; y++) grid[y][8] = 1;
    for (let y = 4; y < ROWS; y++) grid[y][15] = 1;
    for (let y = 0; y < ROWS - 4; y++) grid[y][22] = 1;
    grid[START[1]][START[0]] = 0;
    grid[GOAL[1]][GOAL[0]] = 0;
  }

  function loadRooms() {
    grid = Array.from({ length: ROWS }, () => new Array(COLS).fill(0));
    for (let x = 0; x < COLS; x++) {
      if (x !== 5 && x !== 21) grid[10][x] = 1;
    }
    for (let y = 0; y < ROWS; y++) {
      if (y !== 4 && y !== 16) grid[y][14] = 1;
    }
    grid[START[1]][START[0]] = 0;
    grid[GOAL[1]][GOAL[0]] = 0;
  }

  function runAndRender() {
    const activeAlgo = algoSel.value;
    const algos = [
      { id: "astar", label: "A* (Octile)", w: 1.0 },
      { id: "jps", label: "JPS", w: 1.0 },
      { id: "weighted", label: "Weighted A*", w: 1.6 },
      { id: "dijkstra", label: "Dijkstra", w: 0.0 }
    ];

    let activeRes = null;
    let rowsHtml = "";
    for (const a of algos) {
      const res = searchGrid(grid, START, GOAL, a.id, a.w, false);
      if (a.id === activeAlgo) activeRes = res;
      const cls = a.id === activeAlgo ? ' class="is-active"' : "";
      const costStr = res.found ? res.cost.toFixed(2) : "—";
      rowsHtml += `<tr${cls}><td>${a.label}</td><td>${res.expanded}</td><td>${costStr}</td></tr>`;
    }
    benchBody.innerHTML = rowsHtml;

    if (activeRes && activeRes.found) {
      statusPill.textContent = `Path Cost ${activeRes.cost.toFixed(2)} · ${activeRes.expanded} Expanded`;
      statusPill.classList.remove("is-blocked");
    } else {
      statusPill.textContent = "No Path Found";
      statusPill.classList.add("is-blocked");
    }

    const cw = canvas.width / COLS;
    const ch = canvas.height / ROWS;
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Visited frontier
    if (activeRes && activeRes.visitedOrder) {
      ctx.fillStyle = "rgba(37, 99, 235, 0.22)";
      for (const [vx, vy] of activeRes.visitedOrder) {
        ctx.fillRect(vx * cw + 1, vy * ch + 1, cw - 2, ch - 2);
      }
    }

    // Obstacles & grid lines
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        if (grid[y][x] === 1) {
          ctx.fillStyle = "#1E293B";
          ctx.fillRect(x * cw, y * ch, cw, ch);
        }
        ctx.strokeStyle = "#E2E8F0";
        ctx.lineWidth = 0.8;
        ctx.strokeRect(x * cw, y * ch, cw, ch);
      }
    }

    // Optimal path polyline
    if (activeRes && activeRes.found && activeRes.path.length > 1) {
      ctx.strokeStyle = "#047857";
      ctx.lineWidth = 3.5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      activeRes.path.forEach(([px, py], i) => {
        const sx = (px + 0.5) * cw, sy = (py + 0.5) * ch;
        if (i === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      });
      ctx.stroke();
    }

    // Start & Goal markers
    const drawPin = ([px, py], color, chLbl) => {
      ctx.fillStyle = color;
      ctx.fillRect(px * cw + 2, py * ch + 2, cw - 4, ch - 4);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "700 12px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(chLbl, (px + 0.5) * cw, (py + 0.5) * ch);
    };
    drawPin(START, "#047857", "S");
    drawPin(GOAL, "#B45309", "G");
  }

  function cellFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    const x = Math.floor(((e.clientX - rect.left) / rect.width) * COLS);
    const y = Math.floor(((e.clientY - rect.top) / rect.height) * ROWS);
    return [Math.max(0, Math.min(COLS - 1, x)), Math.max(0, Math.min(ROWS - 1, y))];
  }

  function applyPaint(x, y) {
    if ((x === START[0] && y === START[1]) || (x === GOAL[0] && y === GOAL[1])) return;
    if (grid[y][x] !== paintVal) {
      grid[y][x] = paintVal;
      runAndRender();
    }
  }

  canvas.addEventListener("pointerdown", (e) => {
    const [x, y] = cellFromEvent(e);
    painting = true;
    paintVal = grid[y][x] ? 0 : 1;
    canvas.setPointerCapture(e.pointerId);
    applyPaint(x, y);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!painting) return;
    const [x, y] = cellFromEvent(e);
    applyPaint(x, y);
  });
  canvas.addEventListener("pointerup", () => { painting = false; });

  algoSel.addEventListener("change", runAndRender);
  document.getElementById("btn-slalom").addEventListener("click", () => { loadSlalom(); runAndRender(); });
  document.getElementById("btn-rooms").addEventListener("click", () => { loadRooms(); runAndRender(); });
  document.getElementById("btn-clear").addEventListener("click", () => {
    grid = Array.from({ length: ROWS }, () => new Array(COLS).fill(0));
    runAndRender();
  });

  loadSlalom();
  runAndRender();
})();
