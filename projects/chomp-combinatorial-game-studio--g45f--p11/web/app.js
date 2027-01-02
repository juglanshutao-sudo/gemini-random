(function () {
  "use strict";

  let R = 4, C = 6;
  // State represented as array of row widths from bottom (r=0) to top (r=R-1)
  let widths = [];
  let history = [];
  let gameOver = false;
  let aiBusy = false;
  let memo = new Map();
  let tileButtons = [];

  const gridEl = document.getElementById("choc-grid");
  const sizeSel = document.getElementById("bar-size");
  const turnPill = document.getElementById("turn-pill");
  const mRem = document.getElementById("m-rem");
  const mPos = document.getElementById("m-pos");
  const mAi = document.getElementById("m-ai");

  function stateKey(w) { return w.join(","); }

  function applyBite(w, br, bc) {
    const nxt = w.slice();
    for (let r = br; r < nxt.length; r++) {
      if (nxt[r] > bc) nxt[r] = bc;
    }
    return nxt;
  }

  // Exact memoized Grundy/P-N solver: returns winning move [r,c] or null if P-position
  function findWinningMove(w) {
    const key = stateKey(w);
    if (memo.has(key)) return memo.get(key);
    // If only (0,0) remains, current player must eat poison -> losing (P-position)
    let rem = 0;
    for (let r = 0; r < w.length; r++) rem += w[r];
    if (rem <= 1) {
      memo.set(key, null);
      return null;
    }
    for (let r = 0; r < w.length; r++) {
      for (let c = 0; c < w[r]; c++) {
        if (r === 0 && c === 0) continue;
        const nxt = applyBite(w, r, c);
        if (findWinningMove(nxt) === null) {
          const mv = [r, c];
          memo.set(key, mv);
          return mv;
        }
      }
    }
    memo.set(key, null);
    return null;
  }

  function buildBoard() {
    gridEl.innerHTML = "";
    gridEl.style.gridTemplateColumns = `repeat(${C}, minmax(0, 1fr))`;
    tileButtons = Array.from({ length: R }, () => new Array(C));
    // Display top row (R-1) down to bottom row (0) so poison is bottom-left (0,0)
    for (let r = R - 1; r >= 0; r--) {
      for (let c = 0; c < C; c++) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "choc-tile" + (r === 0 && c === 0 ? " is-poison" : "");
        btn.setAttribute("aria-label", r === 0 && c === 0 ? "Poison chili square (bottom-left)" : `Row ${r + 1}, Column ${c + 1}`);
        btn.textContent = r === 0 && c === 0 ? "✕" : "";
        btn.addEventListener("mouseenter", () => setPreview(r, c));
        btn.addEventListener("mouseleave", clearPreview);
        btn.addEventListener("click", () => handlePlayerClick(r, c));
        gridEl.appendChild(btn);
        tileButtons[r][c] = btn;
      }
    }
  }

  function setPreview(br, bc) {
    if (gameOver || aiBusy || bc >= widths[br]) return;
    for (let r = 0; r < R; r++) {
      for (let c = 0; c < C; c++) {
        const affected = c < widths[r] && r >= br && c >= bc;
        tileButtons[r][c].classList.toggle("is-preview", affected);
      }
    }
  }

  function clearPreview() {
    for (let r = 0; r < R; r++) {
      for (let c = 0; c < C; c++) tileButtons[r][c].classList.remove("is-preview");
    }
  }

  function render() {
    let rem = 0;
    for (let r = 0; r < R; r++) {
      rem += widths[r];
      for (let c = 0; c < C; c++) {
        const eaten = c >= widths[r];
        const btn = tileButtons[r][c];
        btn.classList.toggle("is-eaten", eaten);
        btn.disabled = eaten || gameOver;
      }
    }
    mRem.textContent = String(rem);
    if (!gameOver) {
      const winMv = findWinningMove(widths);
      mPos.textContent = winMv ? "N-Position (Winning)" : "P-Position (Losing)";
    }
  }

  function handlePlayerClick(r, c) {
    if (gameOver || aiBusy || c >= widths[r]) return;
    clearPreview();
    history.push(widths.slice());
    widths = applyBite(widths, r, c);
    if (r === 0 && c === 0) {
      gameOver = true;
      turnPill.textContent = "You ate the poison — AI Wins";
      turnPill.className = "turn-pill is-lose";
      mAi.textContent = "Game Over";
      render();
      return;
    }
    render();
    aiBusy = true;
    turnPill.textContent = "AI Thinking...";
    turnPill.className = "turn-pill";
    setTimeout(() => {
      const mv = findWinningMove(widths);
      let chosen = mv;
      if (!chosen) {
        // P-position: stall by eating topmost rightmost non-poison square
        for (let rr = R - 1; rr >= 0 && !chosen; rr--) {
          if (widths[rr] > 0) {
            const cc = widths[rr] - 1;
            if (!(rr === 0 && cc === 0)) chosen = [rr, cc];
          }
        }
        if (!chosen) chosen = [0, 0];
      }
      widths = applyBite(widths, chosen[0], chosen[1]);
      aiBusy = false;
      if (chosen[0] === 0 && chosen[1] === 0) {
        gameOver = true;
        turnPill.textContent = "AI forced to eat poison — You Win!";
        turnPill.className = "turn-pill is-win";
        mAi.textContent = "Poison (1, 1)";
      } else {
        turnPill.textContent = "Your Turn";
        turnPill.className = "turn-pill";
        mAi.textContent = `Row ${chosen[0] + 1}, Col ${chosen[1] + 1}`;
      }
      render();
    }, 220);
  }

  function startNew() {
    const [r, c] = sizeSel.value.split("x").map(Number);
    R = r; C = c;
    widths = new Array(R).fill(C);
    history = [];
    gameOver = false;
    aiBusy = false;
    memo.clear();
    turnPill.textContent = "Your Turn";
    turnPill.className = "turn-pill";
    mAi.textContent = "Waiting";
    buildBoard();
    render();
  }

  sizeSel.addEventListener("change", startNew);
  document.getElementById("btn-new").addEventListener("click", startNew);
  document.getElementById("btn-undo").addEventListener("click", () => {
    if (!history.length || aiBusy) return;
    widths = history.pop();
    gameOver = false;
    turnPill.textContent = "Your Turn";
    turnPill.className = "turn-pill";
    render();
  });

  startNew();
})();
