(() => {
  // Harmonious muted star-chart washes tuned for dark indigo #0D1321
  const COLORS = [
    "#2A5E7A", // cerulean nebula
    "#246E6A", // deep teal
    "#5E4B7A", // twilight indigo-violet
    "#7A5E2A", // antique gold wash
    "#366B5A", // sea-glass green
    "#784359", // dusk rose
    "#445E85", // slate zenith
    "#6B5140", // bronze dust
  ];
  const SWATCH_COLORS = [
    "#7DD3FC",
    "#2DD4BF",
    "#C4B5FD",
    "#FBBF24",
    "#6EE7B7",
    "#FDA4AF",
    "#93C5FD",
    "#FDBA74",
  ];
  const PUZZLES = [
    { name: "4x4 Starter Quartet", rows: 4, cols: 4, centers: [[1, 1], [1, 5], [5, 1], [5, 5]] },
    { name: "5x5 Spiral Cross", rows: 5, cols: 5, centers: [[4, 4], [0, 3], [3, 8], [8, 5], [5, 0]] },
    { name: "6x6 Nebulae", rows: 6, cols: 6, centers: [[1, 2], [2, 7], [3, 10], [5, 2], [9, 1], [8, 7], [9, 10], [9, 4]] },
  ];

  const boardEl = document.getElementById("board");
  const selectEl = document.getElementById("puzzle-select");
  const paletteEl = document.getElementById("star-palette");
  const logEl = document.getElementById("validation-log");
  const pillEl = document.getElementById("status-pill");
  const chartLabelEl = document.getElementById("chart-label");
  const coverageEl = document.getElementById("coverage-readout");
  const activeStarEl = document.getElementById("active-star-readout");

  let puzzle = PUZZLES[0];
  let activeG = 0;
  let grid = [];
  let locked = new Set();

  function centerCells(cr2, cc2) {
    const rs = cr2 % 2 === 0 ? [cr2 / 2] : [Math.floor(cr2 / 2), Math.floor(cr2 / 2) + 1];
    const cs = cc2 % 2 === 0 ? [cc2 / 2] : [Math.floor(cc2 / 2), Math.floor(cc2 / 2) + 1];
    const out = [];
    rs.forEach((r) => cs.forEach((c) => out.push([r, c])));
    return out;
  }

  function setPill(text, tone) {
    pillEl.textContent = text;
    pillEl.classList.remove("ok", "err");
    if (tone === "ok" || tone === "err") pillEl.classList.add(tone);
  }

  function updateMeta() {
    const total = puzzle.rows * puzzle.cols;
    let assigned = 0;
    for (let r = 0; r < puzzle.rows; r++) {
      for (let c = 0; c < puzzle.cols; c++) {
        if (grid[r][c] >= 0) assigned++;
      }
    }
    chartLabelEl.textContent = `${puzzle.rows} × ${puzzle.cols} Chart · ${puzzle.centers.length} Galaxies`;
    coverageEl.textContent = `Assigned: ${assigned} / ${total}`;
    activeStarEl.textContent = `Star ${activeG + 1}`;
  }

  function initGrid() {
    grid = Array.from({ length: puzzle.rows }, () => Array(puzzle.cols).fill(-1));
    locked = new Set();
    puzzle.centers.forEach(([cr2, cc2], g) => {
      centerCells(cr2, cc2).forEach(([r, c]) => {
        grid[r][c] = g;
        locked.add(`${r},${c}`);
      });
    });
  }

  function renderPalette() {
    paletteEl.innerHTML = "";
    puzzle.centers.forEach((_, g) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "swatch" + (g === activeG ? " active" : "");
      btn.style.background = SWATCH_COLORS[g % SWATCH_COLORS.length];
      btn.textContent = String(g + 1);
      btn.setAttribute("aria-label", `Select Galaxy Star ${g + 1}`);
      btn.setAttribute("aria-pressed", g === activeG ? "true" : "false");
      btn.addEventListener("click", () => {
        activeG = g;
        renderPalette();
        updateMeta();
      });
      paletteEl.appendChild(btn);
    });
  }

  function renderBoard() {
    boardEl.innerHTML = "";
    boardEl.style.gridTemplateColumns = `repeat(${puzzle.cols}, 1fr)`;
    boardEl.style.gridTemplateRows = `repeat(${puzzle.rows}, 1fr)`;

    for (let r = 0; r < puzzle.rows; r++) {
      for (let c = 0; c < puzzle.cols; c++) {
        const cell = document.createElement("button");
        cell.type = "button";
        cell.className = "cell";
        cell.setAttribute("role", "gridcell");

        const g = grid[r][c];
        const isLocked = locked.has(`${r},${c}`);
        if (isLocked) cell.classList.add("locked");
        if (g >= 0) {
          cell.style.background = COLORS[g % COLORS.length];
          if (r > 0 && grid[r - 1][c] !== g) cell.classList.add("border-top");
          if (r < puzzle.rows - 1 && grid[r + 1][c] !== g) cell.classList.add("border-bottom");
          if (c > 0 && grid[r][c - 1] !== g) cell.classList.add("border-left");
          if (c < puzzle.cols - 1 && grid[r][c + 1] !== g) cell.classList.add("border-right");
        }

        const ownerLabel = g >= 0 ? `Galaxy ${g + 1}` : "unassigned";
        cell.setAttribute(
          "aria-label",
          `Row ${r + 1}, Column ${c + 1}, ${ownerLabel}${isLocked ? " (fixed star center)" : ""}`
        );

        cell.addEventListener("click", () => {
          if (isLocked) {
            logEl.textContent = `Cell (${r + 1},${c + 1}) is a fixed galaxy center cell.`;
            return;
          }
          const [cr2, cc2] = puzzle.centers[activeG];
          const pr = cr2 - r;
          const pc = cc2 - c;
          if (pr >= 0 && pr < puzzle.rows && pc >= 0 && pc < puzzle.cols && !locked.has(`${pr},${pc}`)) {
            grid[r][c] = activeG;
            grid[pr][pc] = activeG;
            logEl.textContent = `Assigned (${r + 1},${c + 1}) and mirror (${pr + 1},${pc + 1}) to Star ${activeG + 1}.`;
            renderBoard();
          } else {
            logEl.textContent = `Cell (${r + 1},${c + 1}) cannot pair symmetrically for Star ${activeG + 1}.`;
          }
        });
        boardEl.appendChild(cell);
      }
    }

    puzzle.centers.forEach(([cr2, cc2], g) => {
      const star = document.createElement("div");
      star.className = "star";
      star.style.left = `${((cc2 / 2 + 0.5) / puzzle.cols) * 100}%`;
      star.style.top = `${((cr2 / 2 + 0.5) / puzzle.rows) * 100}%`;
      star.title = `Galaxy ${g + 1} center`;
      star.setAttribute("aria-hidden", "true");
      boardEl.appendChild(star);
    });

    updateMeta();
  }

  function validate() {
    const { rows, cols, centers } = puzzle;
    const byG = Array.from({ length: centers.length }, () => []);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const g = grid[r][c];
        if (g < 0 || g >= centers.length) return { ok: false, msg: `Cell (${r + 1},${c + 1}) is unassigned.` };
        byG[g].push([r, c]);
        const [cr2, cc2] = centers[g];
        const pr = cr2 - r;
        const pc = cc2 - c;
        if (pr < 0 || pr >= rows || pc < 0 || pc >= cols || grid[pr][pc] !== g) {
          return { ok: false, msg: `Symmetry broken at (${r + 1},${c + 1}) for Galaxy ${g + 1}.` };
        }
      }
    }
    for (let g = 0; g < centers.length; g++) {
      for (const [r0, c0] of centerCells(centers[g][0], centers[g][1])) {
        if (grid[r0][c0] !== g) return { ok: false, msg: `Center cell (${r0 + 1},${c0 + 1}) not owned by Galaxy ${g + 1}.` };
      }
      const cells = byG[g];
      if (cells.length === 0) return { ok: false, msg: `Galaxy ${g + 1} is empty.` };
      const cellSet = new Set(cells.map(([r, c]) => `${r},${c}`));
      const q = [cells[0]];
      const seen = new Set([`${cells[0][0]},${cells[0][1]}`]);
      while (q.length > 0) {
        const [cr, cc] = q.shift();
        for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const k = `${cr + dr},${cc + dc}`;
          if (cellSet.has(k) && !seen.has(k)) {
            seen.add(k);
            q.push([cr + dr, cc + dc]);
          }
        }
      }
      if (seen.size !== cells.length) return { ok: false, msg: `Galaxy ${g + 1} is disconnected.` };
    }
    return { ok: true, msg: "Valid! Full coverage, 180° symmetry, and orthogonal connectivity verified." };
  }

  function solveCSP() {
    initGrid();
    const { rows, cols, centers } = puzzle;
    function dfs() {
      let pick = null;
      let best = null;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          if (grid[r][c] !== -1) continue;
          const opts = [];
          for (let g = 0; g < centers.length; g++) {
            const pr = centers[g][0] - r;
            const pc = centers[g][1] - c;
            if (pr >= 0 && pr < rows && pc >= 0 && pc < cols && (grid[pr][pc] === -1 || (pr === r && pc === c))) {
              opts.push(g);
            }
          }
          if (opts.length === 0) return false;
          if (!best || opts.length < best.length) {
            best = opts;
            pick = [r, c];
          }
        }
      }
      if (!pick) return validate().ok;
      const [r, c] = pick;
      for (const g of best) {
        const pr = centers[g][0] - r;
        const pc = centers[g][1] - c;
        grid[r][c] = g;
        grid[pr][pc] = g;
        if (dfs()) return true;
        grid[r][c] = -1;
        grid[pr][pc] = -1;
      }
      return false;
    }
    const solved = dfs();
    renderBoard();
    setPill(solved ? "Solved by CSP" : "No solution found", solved ? "ok" : "err");
    logEl.textContent = solved ? "Exact 180° symmetric connected partition found." : "Backtracker exhausted.";
  }

  PUZZLES.forEach((p, idx) => {
    const opt = document.createElement("option");
    opt.value = String(idx);
    opt.textContent = p.name;
    selectEl.appendChild(opt);
  });

  selectEl.addEventListener("change", () => {
    puzzle = PUZZLES[Number(selectEl.value)];
    activeG = 0;
    initGrid();
    renderPalette();
    renderBoard();
    setPill("Select a star, then paint cells");
    logEl.textContent = `Loaded chart: ${puzzle.name}.`;
  });

  document.getElementById("btn-solve").addEventListener("click", solveCSP);
  document.getElementById("btn-check").addEventListener("click", () => {
    const res = validate();
    setPill(res.ok ? "Valid Solution" : "Incomplete / Invalid", res.ok ? "ok" : "err");
    logEl.textContent = res.msg;
  });
  document.getElementById("btn-clear").addEventListener("click", () => {
    initGrid();
    renderBoard();
    setPill("Board Reset");
    logEl.textContent = "Reset to forced star centers.";
  });

  initGrid();
  renderPalette();
  renderBoard();
})();
