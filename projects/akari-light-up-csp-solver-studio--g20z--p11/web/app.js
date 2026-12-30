const BOARD = ["..1..", ".#...", "2...0", "...#.", "..2.."];
const bulbs = new Set();
function render() {
  const el = typeof document !== "undefined" ? document.getElementById("grid") : null;
  if (!el) return;
  el.innerHTML = "";
  for (let r = 0; r < BOARD.length; r++) {
    for (let c = 0; c < BOARD[0].length; c++) {
      const d = document.createElement("div");
      const k = `${r},${c}`;
      const ch = BOARD[r][c];
      d.className = ch === "." ? (bulbs.has(k) ? "cell bulb" : "cell") : "cell wall";
      d.textContent = ch === "." ? (bulbs.has(k) ? "O" : "") : (ch === "#" ? "" : ch);
      if (ch === ".") d.onclick = () => { bulbs.has(k) ? bulbs.delete(k) : bulbs.add(k); render(); };
      el.appendChild(d);
    }
  }
}
render();
