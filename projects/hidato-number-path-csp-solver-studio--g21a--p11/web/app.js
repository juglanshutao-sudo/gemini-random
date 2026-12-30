const GRID = [[1, 0, 0, 0], [8, 0, 0, 5], [0, 0, 0, 12], [16, 0, 0, 0]];
function render() {
  const el = typeof document !== "undefined" ? document.getElementById("grid") : null;
  if (!el) return;
  el.innerHTML = "";
  for (const row of GRID) {
    for (const v of row) {
      const d = document.createElement("div");
      d.className = v > 0 ? "cell clue" : "cell";
      d.textContent = v > 0 ? String(v) : "";
      el.appendChild(d);
    }
  }
}
render();
