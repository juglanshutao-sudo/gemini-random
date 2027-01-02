(function () {
  "use strict";

  let N = 8;
  let solutions = [];
  let solIdx = 0;
  let nodesVisited = 0;
  let queens = new Set(); // key = r * N + c
  let buttons = [];

  const gridEl = document.getElementById("board-grid");
  const nSelect = document.getElementById("n-select");
  const statusTag = document.getElementById("status-tag");
  const sPlaced = document.getElementById("s-placed");
  const sConflicts = document.getElementById("s-conflicts");
  const sSolIdx = document.getElementById("s-sol-idx");
  const sNodes = document.getElementById("s-nodes");

  function solveAllBitmask(n) {
    const sols = [];
    const cols = new Int32Array(n);
    const full = (1 << n) - 1;
    let nodes = 0;

    function dfs(row, colMask, d1, d2) {
      nodes++;
      if (row === n) {
        sols.push(Array.from(cols));
        return;
      }
      let avail = full & ~(colMask | d1 | d2);
      while (avail) {
        const bit = avail & -avail;
        avail ^= bit;
        cols[row] = Math.clz32(bit) ^ 31;
        dfs(row + 1, colMask | bit, (d1 | bit) << 1, (d2 | bit) >>> 1);
      }
    }

    dfs(0, 0, 0, 0);
    return { sols, nodes };
  }

  function buildBoard() {
    gridEl.innerHTML = "";
    gridEl.style.gridTemplateColumns = `repeat(${N}, 1fr)`;
    gridEl.style.gridTemplateRows = `repeat(${N}, 1fr)`;
    buttons = [];
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "cell-btn " + ((r + c) % 2 === 0 ? "light" : "dark");
        btn.setAttribute("aria-label", `Row ${r + 1}, Column ${c + 1}`);
        btn.addEventListener("click", () => {
          const k = r * N + c;
          if (queens.has(k)) queens.delete(k);
          else queens.add(k);
          renderBoard();
        });
        gridEl.appendChild(btn);
        buttons.push(btn);
      }
    }
  }

  function loadSolution(idx) {
    solIdx = ((idx % solutions.length) + solutions.length) % solutions.length;
    queens.clear();
    const sol = solutions[solIdx];
    for (let r = 0; r < N; r++) queens.add(r * N + sol[r]);
    renderBoard();
  }

  function renderBoard() {
    const qList = Array.from(queens).map(k => [Math.floor(k / N), k % N]);
    const conflictSet = new Set();
    let pairs = 0;

    for (let i = 0; i < qList.length; i++) {
      for (let j = i + 1; j < qList.length; j++) {
        const [r1, c1] = qList[i], [r2, c2] = qList[j];
        if (r1 === r2 || c1 === c2 || Math.abs(r1 - r2) === Math.abs(c1 - c2)) {
          pairs++;
          conflictSet.add(r1 * N + c1);
          conflictSet.add(r2 * N + c2);
        }
      }
    }

    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        const k = r * N + c;
        const btn = buttons[k];
        const hasQ = queens.has(k);
        const isConflict = conflictSet.has(k);
        let isAttacked = false;
        if (!hasQ && pairs > 0) {
          for (let i = 0; i < qList.length; i++) {
            const [qr, qc] = qList[i];
            if (conflictSet.has(qr * N + qc) && (qr === r || qc === c || Math.abs(qr - r) === Math.abs(qc - c))) {
              isAttacked = true;
              break;
            }
          }
        }
        btn.textContent = hasQ ? "♛" : "";
        btn.classList.toggle("conflict", isConflict);
        btn.classList.toggle("attacked", isAttacked);
        btn.setAttribute("aria-pressed", hasQ ? "true" : "false");
      }
    }

    sPlaced.textContent = `${qList.length} / ${N}`;
    sConflicts.textContent = String(pairs);
    sSolIdx.textContent = solutions.length ? `${solIdx + 1} / ${solutions.length}` : "0 / 0";
    sNodes.textContent = nodesVisited.toLocaleString();

    statusTag.classList.remove("is-conflict", "is-progress");
    if (pairs > 0) {
      statusTag.textContent = `${pairs} Attack Conflict${pairs > 1 ? "s" : ""}`;
      statusTag.classList.add("is-conflict");
    } else if (qList.length === N) {
      statusTag.textContent = "Valid N-Queens Solution";
    } else {
      statusTag.textContent = `Place ${N - qList.length} More Queen${N - qList.length > 1 ? "s" : ""}`;
      statusTag.classList.add("is-progress");
    }
  }

  function initN(n) {
    N = n;
    const res = solveAllBitmask(N);
    solutions = res.sols;
    nodesVisited = res.nodes;
    buildBoard();
    loadSolution(0);
  }

  nSelect.addEventListener("change", () => initN(parseInt(nSelect.value, 10)));
  document.getElementById("btn-prev").addEventListener("click", () => loadSolution(solIdx - 1));
  document.getElementById("btn-next").addEventListener("click", () => loadSolution(solIdx + 1));
  document.getElementById("btn-clear").addEventListener("click", () => {
    queens.clear();
    renderBoard();
  });

  initN(8);
})();
