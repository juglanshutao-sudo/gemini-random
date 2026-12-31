(() => {
  const PHI = (1 + Math.sqrt(5)) / 2;
  const N = 18;
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const showCold = document.getElementById("showCold");
  const statusEl = document.getElementById("status");
  let qx = 12, qy = 9;

  function isCold(a, b) {
    const lo = Math.min(a, b), hi = Math.max(a, b);
    return lo === Math.floor((hi - lo) * PHI);
  }

  function findBest(a, b) {
    for (let x = 0; x < a; x++) if (isCold(x, b)) return [x, b];
    for (let y = 0; y < b; y++) if (isCold(a, y)) return [a, y];
    for (let d = 1; d <= Math.min(a, b); d++) if (isCold(a - d, b - d)) return [a - d, b - d];
    return null;
  }

  function draw() {
    const cell = cv.width / N;
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let x = 0; x < N; x++) {
      for (let y = 0; y < N; y++) {
        const px = x * cell, py = (N - 1 - y) * cell;
        const cold = isCold(x, y);
        ctx.fillStyle = (showCold.checked && cold) ? "#854d0e" : ((x + y) % 2 === 0 ? "#0f172a" : "#1e293b");
        ctx.fillRect(px, py, cell, cell);
        ctx.strokeStyle = "#334155";
        ctx.strokeRect(px, py, cell, cell);
      }
    }
    // Draw Queen
    const cx = (qx + 0.5) * cell, cy = (N - 1 - qy + 0.5) * cell;
    ctx.fillStyle = "#38bdf8";
    ctx.beginPath(); ctx.arc(cx, cy, cell * 0.34, 0, Math.PI * 2); ctx.fill();
    const coldNow = isCold(qx, qy);
    statusEl.innerHTML =
      `Queen: (${qx}, ${qy})<br>` +
      `State: ${qx === 0 && qy === 0 ? "GAME OVER" : (coldNow ? "P-Position (Cold)" : "N-Position (Winning)")}<br>` +
      `Phi: ${PHI.toFixed(6)}`;
  }

  cv.addEventListener("click", (ev) => {
    const rect = cv.getBoundingClientRect();
    const sx = (ev.clientX - rect.left) * (cv.width / rect.width);
    const sy = (ev.clientY - rect.top) * (cv.height / rect.height);
    const cell = cv.width / N;
    const tx = Math.floor(sx / cell);
    const ty = N - 1 - Math.floor(sy / cell);
    const valid =
      (ty === qy && tx < qx) ||
      (tx === qx && ty < qy) ||
      (tx < qx && ty < qy && qx - tx === qy - ty);
    if (valid && tx >= 0 && ty >= 0) {
      qx = tx; qy = ty;
      draw();
    }
  });

  document.getElementById("aiBtn").addEventListener("click", () => {
    const mv = findBest(qx, qy);
    if (mv) { qx = mv[0]; qy = mv[1]; draw(); }
  });
  document.getElementById("resetBtn").addEventListener("click", () => {
    qx = 4 + Math.floor(Math.random() * (N - 5));
    qy = 4 + Math.floor(Math.random() * (N - 5));
    draw();
  });
  showCold.addEventListener("change", draw);
  draw();
})();
