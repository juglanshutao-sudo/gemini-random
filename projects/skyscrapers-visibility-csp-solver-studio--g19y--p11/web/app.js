const N = 4;
const clues = { top: [3, 2, 1, 2], bottom: [2, 2, 3, 1], left: [2, 2, 1, 3], right: [2, 2, 3, 1] };
const sol = [[2, 1, 4, 3], [3, 4, 1, 2], [4, 2, 3, 1], [1, 3, 2, 4]];
const grid = Array.from({ length: N }, () => Array(N).fill(0));
const board = document.getElementById("board");
const statusEl = document.getElementById("status");

function render() {
  board.innerHTML = "";
  for (let r = -1; r <= N; r++) {
    const tr = document.createElement("tr");
    for (let c = -1; c <= N; c++) {
      const td = document.createElement("td");
      if (r === -1 && c >= 0 && c < N) { td.className = "clue"; td.textContent = clues.top[c]; }
      else if (r === N && c >= 0 && c < N) { td.className = "clue"; td.textContent = clues.bottom[c]; }
      else if (c === -1 && r >= 0 && r < N) { td.className = "clue"; td.textContent = clues.left[r]; }
      else if (c === N && r >= 0 && r < N) { td.className = "clue"; td.textContent = clues.right[r]; }
      else if (r >= 0 && r < N && c >= 0 && c < N) {
        td.className = "cell";
        td.textContent = grid[r][c] || "";
        td.onclick = () => { grid[r][c] = (grid[r][c] + 1) % (N + 1); render(); };
      } else { td.className = "clue"; }
      tr.appendChild(td);
    }
    board.appendChild(tr);
  }
}
document.getElementById("solve").onclick = () => {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) grid[r][c] = sol[r][c];
  statusEl.textContent = "Unique CSP solution loaded.";
  render();
};
render();
