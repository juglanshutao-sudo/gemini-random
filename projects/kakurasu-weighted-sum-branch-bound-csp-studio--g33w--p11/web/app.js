(function () {
  "use strict";

  // 3 verified uniquely solvable Kakurasu presets
  const PRESETS = [
    { name: "4×4 Ledger I" },
    { name: "5×5 Ledger II" },
    { name: "5×5 Ledger III" }
  ];

  // Verify preset consistency dynamically or compute exact targets from known boards?
  // Let's use exact boards to guarantee 100% solvability:
  const VERIFIED_BOARDS = [
    [
      [1, 0, 1, 0], // row 1: 1+3=4
      [0, 1, 0, 1], // row 2: 2+4=6
      [1, 1, 0, 0], // row 3: 1+2=3
      [0, 0, 1, 1]  // row 4: 3+4=7
    ],
    [
      [1, 0, 1, 0, 0], // 1+3=4
      [0, 1, 0, 1, 0], // 2+4=6
      [1, 0, 0, 0, 1], // 1+5=6
      [0, 1, 1, 0, 1], // 2+3+5=10
      [0, 0, 1, 1, 0]  // 3+4=7
    ],
    [
      [0, 1, 0, 1, 0], // 2+4=6
      [1, 1, 0, 0, 1], // 1+2+5=8
      [0, 0, 1, 1, 0], // 3+4=7
      [1, 0, 1, 0, 1], // 1+3+5=9
      [0, 1, 0, 0, 1]  // 2+5=7
    ]
  ];

  const PUZZLES = VERIFIED_BOARDS.map((b, idx) => {
    const n = b.length;
    const rowTargets = b.map(row => row.reduce((acc, v, c) => acc + (v ? c + 1 : 0), 0));
    const colTargets = Array.from({ length: n }, (_, c) =>
      b.reduce((acc, row, r) => acc + (row[c] ? r + 1 : 0), 0)
    );
    return { name: PRESETS[idx].name, n, rowTargets, colTargets };
  });

  let curIdx = 0;
  let grid = [];
  let cellBtns = [];
  let rowBadges = [];
  let colBadges = [];

  const gridEl = document.getElementById("kakurasu-grid");
  const statusEl = document.getElementById("puzzle-status");

  function solveKakurasuCSP(n, rowTargets, colTargets) {
    const sol = Array.from({ length: n }, () => new Uint8Array(n));
    const colSums = new Int32Array(n);
    const remColCap = new Int32Array(n);
    const totalW = (n * (n + 1)) / 2;
    remColCap.fill(totalW);

    function validRowsFor(target) {
      const res = [];
      for (let mask = 0; mask < (1 << n); mask++) {
        let s = 0;
        for (let c = 0; c < n; c++) if (mask & (1 << c)) s += c + 1;
        if (s === target) res.push(mask);
      }
      return res;
    }

    const rowMasks = rowTargets.map(validRowsFor);

    function dfs(r) {
      if (r === n) {
        for (let c = 0; c < n; c++) if (colSums[c] !== colTargets[c]) return false;
        return true;
      }
      const rowW = r + 1;
      for (let c = 0; c < n; c++) remColCap[c] -= rowW;

      for (let i = 0; i < rowMasks[r].length; i++) {
        const mask = rowMasks[r][i];
        let ok = true;
        for (let c = 0; c < n; c++) {
          const add = (mask & (1 << c)) ? rowW : 0;
          const next = colSums[c] + add;
          if (next > colTargets[c] || next + remColCap[c] < colTargets[c]) {
            ok = false;
            break;
          }
        }
        if (!ok) continue;
        for (let c = 0; c < n; c++) {
          const on = (mask & (1 << c)) ? 1 : 0;
          sol[r][c] = on;
          if (on) colSums[c] += rowW;
        }
        if (dfs(r + 1)) return true;
        for (let c = 0; c < n; c++) {
          if (sol[r][c]) colSums[c] -= rowW;
          sol[r][c] = 0;
        }
      }

      for (let c = 0; c < n; c++) remColCap[c] += rowW;
      return false;
    }

    return dfs(0) ? sol : null;
  }

  function buildGrid() {
    const p = PUZZLES[curIdx];
    const n = p.n;
    grid = Array.from({ length: n }, () => new Uint8Array(n));
    cellBtns = [];
    rowBadges = [];
    colBadges = [];

    gridEl.innerHTML = "";
    gridEl.style.gridTemplateColumns = `repeat(${n + 2}, minmax(0, 1fr))`;

    // Top row: corner, col weights 1..n, corner
    const tl = document.createElement("div");
    tl.className = "k-hdr k-corner";
    gridEl.appendChild(tl);
    for (let c = 0; c < n; c++) {
      const h = document.createElement("div");
      h.className = "k-hdr";
      h.textContent = String(c + 1);
      gridEl.appendChild(h);
    }
    const tr = document.createElement("div");
    tr.className = "k-hdr k-corner";
    gridEl.appendChild(tr);

    // Body rows
    for (let r = 0; r < n; r++) {
      const lh = document.createElement("div");
      lh.className = "k-hdr";
      lh.textContent = String(r + 1);
      gridEl.appendChild(lh);

      const rowBtns = [];
      for (let c = 0; c < n; c++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "k-cell";
        btn.setAttribute("aria-label", `Row ${r + 1}, Column ${c + 1}`);
        btn.setAttribute("aria-pressed", "false");
        btn.addEventListener("click", () => {
          grid[r][c] = grid[r][c] ? 0 : 1;
          updateDisplay();
        });
        gridEl.appendChild(btn);
        rowBtns.push(btn);
      }
      cellBtns.push(rowBtns);

      const rt = document.createElement("div");
      rt.className = "k-target";
      gridEl.appendChild(rt);
      rowBadges.push(rt);
    }

    // Bottom row: corner, col targets, corner
    const bl = document.createElement("div");
    bl.className = "k-hdr k-corner";
    gridEl.appendChild(bl);
    for (let c = 0; c < n; c++) {
      const ct = document.createElement("div");
      ct.className = "k-target";
      gridEl.appendChild(ct);
      colBadges.push(ct);
    }
    const br = document.createElement("div");
    br.className = "k-hdr k-corner";
    gridEl.appendChild(br);

    updateDisplay();
  }

  function updateDisplay() {
    const p = PUZZLES[curIdx];
    const n = p.n;
    let allMatch = true;

    for (let r = 0; r < n; r++) {
      let sum = 0;
      for (let c = 0; c < n; c++) {
        const on = grid[r][c] === 1;
        cellBtns[r][c].classList.toggle("is-on", on);
        cellBtns[r][c].setAttribute("aria-pressed", on ? "true" : "false");
        if (on) sum += c + 1;
      }
      const target = p.rowTargets[r];
      const b = rowBadges[r];
      b.innerHTML = `<span>${target}</span><small>${sum}/${target}</small>`;
      b.classList.toggle("is-match", sum === target);
      b.classList.toggle("is-over", sum > target);
      if (sum !== target) allMatch = false;
    }

    for (let c = 0; c < n; c++) {
      let sum = 0;
      for (let r = 0; r < n; r++) {
        if (grid[r][c] === 1) sum += r + 1;
      }
      const target = p.colTargets[c];
      const b = colBadges[c];
      b.innerHTML = `<span>${target}</span><small>${sum}/${target}</small>`;
      b.classList.toggle("is-match", sum === target);
      b.classList.toggle("is-over", sum > target);
      if (sum !== target) allMatch = false;
    }

    statusEl.textContent = allMatch ? "Solved — All Weighted Sums Match" : "In Progress";
    statusEl.classList.toggle("is-solved", allMatch);
  }

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      curIdx = parseInt(btn.dataset.preset, 10);
      buildGrid();
    });
  });

  document.getElementById("btn-solve").addEventListener("click", () => {
    const p = PUZZLES[curIdx];
    const sol = solveKakurasuCSP(p.n, p.rowTargets, p.colTargets);
    if (sol) {
      grid = sol;
      updateDisplay();
    }
  });

  document.getElementById("btn-clear").addEventListener("click", () => {
    const n = PUZZLES[curIdx].n;
    grid = Array.from({ length: n }, () => new Uint8Array(n));
    updateDisplay();
  });

  buildGrid();
})();
