const H = 5, W = 5;
const CLUES = { "1,1": [1, 3], "3,3": [4], "1,3": [2] };
let state = Array.from({ length: H }, () => Array(W).fill(-1));

function render() {
  const board = document.getElementById("board");
  board.innerHTML = "";
  for (let r = 0; r < H; r++) {
    for (let c = 0; c < W; c++) {
      const div = document.createElement("div");
      const key = `${r},${c}`;
      if (CLUES[key]) {
        div.className = "cell clue";
        div.textContent = CLUES[key].join(" ");
        state[r][c] = 0;
      } else {
        const v = state[r][c];
        div.className = "cell " + (v === 1 ? "wall" : v === 0 ? "white" : "unk");
        div.textContent = v === 0 ? "·" : "";
        div.addEventListener("click", () => {
          state[r][c] = v === -1 ? 1 : v === 1 ? 0 : -1;
          render();
        });
      }
      board.appendChild(div);
    }
  }
}

function checkBoard() {
  let has2x2 = false;
  for (let r = 0; r < H - 1; r++) {
    for (let c = 0; c < W - 1; c++) {
      if (state[r][c] === 1 && state[r + 1][c] === 1 && state[r][c + 1] === 1 && state[r + 1][c + 1] === 1) {
        has2x2 = true;
      }
    }
  }
  const unk = state.flat().filter(v => v === -1).length;
  document.getElementById("status").textContent = has2x2
    ? "Violation: 2×2 black square detected!"
    : unk > 0 ? `No 2×2 violations yet (${unk} unknown cells remaining).` : "Board filled with zero 2×2 violations!";
}

if (typeof document !== "undefined") {
  document.getElementById("checkBtn").addEventListener("click", checkBoard);
  document.getElementById("resetBtn").addEventListener("click", () => {
    state = Array.from({ length: H }, () => Array(W).fill(-1));
    render();
  });
  render();
}
