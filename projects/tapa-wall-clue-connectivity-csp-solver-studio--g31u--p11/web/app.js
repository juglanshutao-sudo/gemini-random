const N = 5;
const CLUES = { "1,1": [1, 3], "3,3": [4], "1,3": [2] };
const RING = [[-1,-1],[-1,0],[-1,1],[0,1],[1,1],[1,0],[1,-1],[0,-1]];
const state = Array.from({ length: N }, () => Array(N).fill(-1));
Object.keys(CLUES).forEach((k) => { const [r, c] = k.split(",").map(Number); state[r][c] = 0; });

function cyclicRuns(bits) {
  if (bits.every((b) => b === 0)) return [0];
  if (bits.every((b) => b === 1)) return [bits.length];
  const s = bits.indexOf(0);
  const runs = [];
  let cur = 0;
  for (let i = 0; i < bits.length; i++) {
    if (bits[(s + i) % bits.length] === 1) cur++;
    else if (cur > 0) { runs.push(cur); cur = 0; }
  }
  if (cur > 0) runs.push(cur);
  return runs.sort((a, b) => a - b);
}

function isBlackConnected() {
  const blacks = [];
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (state[r][c] === 1) blacks.push([r, c]);
  if (blacks.length <= 1) return true;
  const seen = new Set([`${blacks[0][0]},${blacks[0][1]}`]);
  const q = [blacks[0]];
  while (q.length) {
    const [r, c] = q.shift();
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
      const nr = r + dr, nc = c + dc, key = `${nr},${nc}`;
      if (nr >= 0 && nr < N && nc >= 0 && nc < N && state[nr][nc] === 1 && !seen.has(key)) {
        seen.add(key); q.push([nr, nc]);
      }
    }
  }
  return seen.size === blacks.length;
}

function draw() {
  const el = document.getElementById("board");
  el.innerHTML = "";
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const d = document.createElement("div");
      const key = `${r},${c}`;
      d.className = "cell" + (CLUES[key] ? " clue" : state[r][c] === 1 ? " black" : state[r][c] === 0 ? " white" : "");
      if (CLUES[key]) d.textContent = CLUES[key].join(" ");
      else {
        d.addEventListener("click", () => {
          state[r][c] = state[r][c] === 1 ? 0 : state[r][c] === 0 ? -1 : 1;
          draw();
        });
      }
      el.appendChild(d);
    }
  }
}

function checkBoard() {
  let unk = 0;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (state[r][c] === -1) unk++;
  for (let r = 0; r < N - 1; r++) for (let c = 0; c < N - 1; c++) {
    if (state[r][c] === 1 && state[r][c+1] === 1 && state[r+1][c] === 1 && state[r+1][c+1] === 1) {
      document.getElementById("msg").textContent = "Violation: 2×2 black square detected."; return;
    }
  }
  if (unk > 0) {
    document.getElementById("msg").textContent = `${unk} cells remaining (no 2×2 violations so far).`; return;
  }
  for (const [key, expected] of Object.entries(CLUES)) {
    const [cr, cc] = key.split(",").map(Number);
    const ring = RING.map(([dr, dc]) => {
      const nr = cr + dr, nc = cc + dc;
      return (nr >= 0 && nr < N && nc >= 0 && nc < N && state[nr][nc] === 1) ? 1 : 0;
    });
    const got = cyclicRuns(ring);
    const exp = [...expected].sort((a, b) => a - b);
    if (got.length !== exp.length || got.some((v, i) => v !== exp[i])) {
      document.getElementById("msg").textContent = `Clue (${cr},${cc}) expects [${exp.join(" ")}], got [${got.join(" ")}].`; return;
    }
  }
  if (!isBlackConnected()) {
    document.getElementById("msg").textContent = "Violation: Black wall must form a single 4-connected region."; return;
  }
  document.getElementById("msg").textContent = "Solved! All clues, connectivity, and 2×2 constraints satisfied.";
}

document.getElementById("check").addEventListener("click", checkBoard);
document.getElementById("clear").addEventListener("click", () => {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (!CLUES[`${r},${c}`]) state[r][c] = -1;
  document.getElementById("msg").textContent = ""; draw();
});
draw();
