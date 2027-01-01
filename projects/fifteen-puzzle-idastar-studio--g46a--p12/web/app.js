(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const info = document.getElementById("info");
  let board = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];

  function manhattan(b) {
    let d = 0;
    for (let i = 0; i < 16; i++) {
      const v = b[i];
      if (!v) continue;
      d += Math.abs(Math.floor(i / 4) - Math.floor((v - 1) / 4)) + Math.abs((i % 4) - ((v - 1) % 4));
    }
    return d;
  }

  function draw() {
    const cell = cv.width / 4;
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.font = "bold 28px system-ui";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let i = 0; i < 16; i++) {
      const r = Math.floor(i / 4), c = i % 4, v = board[i];
      if (v === 0) continue;
      ctx.fillStyle = v === i + 1 ? "#0284c7" : "#334155";
      ctx.fillRect(c * cell + 4, r * cell + 4, cell - 8, cell - 8);
      ctx.fillStyle = "#f8fafc";
      ctx.fillText(String(v), (c + 0.5) * cell, (r + 0.5) * cell);
    }
    const h = manhattan(board);
    info.textContent = h === 0 ? "Solved!" : `Manhattan lower bound h = ${h}`;
  }

  cv.addEventListener("click", (e) => {
    const rect = cv.getBoundingClientRect();
    const c = Math.floor(((e.clientX - rect.left) * (cv.width / rect.width)) / (cv.width / 4));
    const r = Math.floor(((e.clientY - rect.top) * (cv.height / rect.height)) / (cv.height / 4));
    const idx = r * 4 + c, z = board.indexOf(0);
    const zr = Math.floor(z / 4), zc = z % 4;
    if (Math.abs(r - zr) + Math.abs(c - zc) === 1) {
      [board[idx], board[z]] = [board[z], board[idx]];
      draw();
    }
  });
  document.getElementById("resetBtn").addEventListener("click", () => { board = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0]; draw(); });
  document.getElementById("shufBtn").addEventListener("click", () => {
    board = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
    let z = 15;
    for (let k = 0; k < 40; k++) {
      const zr = Math.floor(z / 4), zc = z % 4;
      const nb = [];
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = zr + dr, nc = zc + dc;
        if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4) nb.push(nr * 4 + nc);
      }
      const pick = nb[Math.floor(Math.random() * nb.length)];
      [board[z], board[pick]] = [board[pick], board[z]];
      z = pick;
    }
    draw();
  });
  draw();
})();
