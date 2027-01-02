// 15-Puzzle IDA* Solver Studio — Persistent Tile Tray + Exact Manhattan IDA* Hint + Keyboard Arrows
let tiles = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
let moves = 0, tileEls = [];

function manhattan(arr) {
  let h = 0;
  for (let i = 0; i < 16; i++) {
    const v = arr[i];
    if (v === 0) continue;
    const gr = ((v - 1) / 4) | 0, gc = (v - 1) % 4;
    h += Math.abs(((i / 4) | 0) - gr) + Math.abs((i % 4) - gc);
  }
  return h;
}

function idaStarFirstMove(start) {
  const h0 = manhattan(start);
  if (h0 === 0) return null;
  const arr = start.slice();
  let nodes = 0, bound = h0;
  const DIRS = [[-1,0],[1,0],[0,-1],[0,1]];

  function dfs(g, blank, prevBlank, firstMove) {
    const h = manhattan(arr);
    const f = g + h;
    if (f > bound) return f;
    if (h === 0) return { found: true, move: firstMove };
    if (++nodes > 80000) return Infinity;
    let minNext = Infinity;
    const br = (blank / 4) | 0, bc = blank % 4;
    for (const [dr, dc] of DIRS) {
      const nr = br + dr, nc = bc + dc;
      if (nr < 0 || nr >= 4 || nc < 0 || nc >= 4) continue;
      const nb = nr * 4 + nc;
      if (nb === prevBlank) continue;
      arr[blank] = arr[nb]; arr[nb] = 0;
      const res = dfs(g + 1, nb, blank, firstMove === null ? nb : firstMove);
      arr[nb] = arr[blank]; arr[blank] = 0;
      if (res && res.found) return res;
      if (res < minNext) minNext = res;
    }
    return minNext;
  }

  while (bound <= 32) {
    nodes = 0;
    const res = dfs(0, arr.indexOf(0), -1, null);
    if (res && res.found) return res.move;
    if (!isFinite(res)) break;
    bound = res;
  }
  return null;
}

function buildGrid() {
  const el = document.getElementById("grid");
  if (!el) return;
  el.innerHTML = ""; tileEls = [];
  for (let i = 0; i < 16; i++) {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "tile";
    btn.addEventListener("click", () => slideIndex(i));
    el.appendChild(btn); tileEls.push(btn);
  }
}

function syncGrid() {
  const h = manhattan(tiles);
  for (let i = 0; i < 16; i++) {
    const v = tiles[i], btn = tileEls[i];
    if (v === 0) {
      btn.textContent = ""; btn.className = "tile empty"; btn.disabled = true;
      btn.setAttribute("aria-label", `Slot ${i + 1}: empty`);
    } else {
      btn.textContent = String(v);
      btn.className = (v === i + 1) ? "tile ok" : "tile";
      btn.disabled = false;
      btn.setAttribute("aria-label", `Tile ${v}${v === i + 1 ? " in home position" : ""}`);
    }
  }
  document.getElementById("mMoves").textContent = String(moves);
  document.getElementById("mH").textContent = String(h);
  if (h === 0 && moves > 0) document.getElementById("status").textContent = `Solved in ${moves} moves!`;
}

function slideIndex(idx) {
  const blank = tiles.indexOf(0);
  const r1 = (idx / 4) | 0, c1 = idx % 4, r2 = (blank / 4) | 0, c2 = blank % 4;
  if (Math.abs(r1 - r2) + Math.abs(c1 - c2) !== 1) return;
  tiles[blank] = tiles[idx]; tiles[idx] = 0; moves++;
  document.getElementById("status").textContent = `Slid tile ${tiles[blank]}.`;
  syncGrid();
}

function scramble(steps) {
  tiles = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
  let blank = 15, prev = -1;
  for (let s = 0; s < steps; s++) {
    const br = (blank / 4) | 0, bc = blank % 4, opts = [];
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
      const nr = br + dr, nc = bc + dc;
      if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4) {
        const nb = nr * 4 + nc;
        if (nb !== prev) opts.push(nb);
      }
    }
    const pick = opts[Math.floor(Math.random() * opts.length)];
    tiles[blank] = tiles[pick]; tiles[pick] = 0; prev = blank; blank = pick;
  }
  moves = 0;
  document.getElementById("status").textContent = "Scrambled (guaranteed solvable). Slide tiles or ask IDA* for an optimal step.";
  syncGrid();
}

if (typeof document !== "undefined" && document.getElementById("grid")) {
  buildGrid();
  document.getElementById("btnScramble").addEventListener("click", () => scramble(18));
  document.getElementById("btnHint").addEventListener("click", () => {
    const m = idaStarFirstMove(tiles);
    if (m === null) { document.getElementById("status").textContent = manhattan(tiles) === 0 ? "Already solved!" : "IDA* search budget reached — try scrambling fewer steps."; return; }
    slideIndex(m);
  });
  document.getElementById("btnReset").addEventListener("click", () => {
    tiles = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0]; moves = 0;
    document.getElementById("status").textContent = "Board reset to solved state.";
    syncGrid();
  });
  window.addEventListener("keydown", e => {
    const blank = tiles.indexOf(0), br = (blank / 4) | 0, bc = blank % 4;
    const map = { ArrowUp: [1,0], ArrowDown: [-1,0], ArrowLeft: [0,1], ArrowRight: [0,-1] };
    const d = map[e.key];
    if (!d) return;
    const nr = br + d[0], nc = bc + d[1];
    if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4) { e.preventDefault(); slideIndex(nr * 4 + nc); }
  });
  scramble(14);
}
