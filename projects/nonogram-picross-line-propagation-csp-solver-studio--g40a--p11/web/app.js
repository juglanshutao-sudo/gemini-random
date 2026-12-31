(() => {
  const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
  const sol = [[0,1,0,1,0],[1,1,1,1,1],[1,1,1,1,1],[0,1,1,1,0],[0,0,1,0,0]];
  const grid = Array.from({length: 5}, () => Array(5).fill(0));
  const cell = 64, off = 70;

  function draw() {
    ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cv.width, cv.height);
    for (let r = 0; r < 5; r++) {
      for (let c = 0; c < 5; c++) {
        ctx.fillStyle = grid[r][c] ? "#38bdf8" : "#1e293b";
        ctx.fillRect(off + c * cell, off + r * cell, cell - 4, cell - 4);
      }
    }
  }
  cv.addEventListener("click", (e) => {
    const rect = cv.getBoundingClientRect();
    const c = Math.floor((e.clientX - rect.left - off) / cell);
    const r = Math.floor((e.clientY - rect.top - off) / cell);
    if (r >= 0 && r < 5 && c >= 0 && c < 5) { grid[r][c] ^= 1; draw(); }
  });
  document.getElementById("solve").addEventListener("click", () => { for (let r = 0; r < 5; r++) for (let c = 0; c < 5; c++) grid[r][c] = sol[r][c]; draw(); });
  document.getElementById("clear").addEventListener("click", () => { for (let r = 0; r < 5; r++) grid[r].fill(0); draw(); });
  draw();
})();
