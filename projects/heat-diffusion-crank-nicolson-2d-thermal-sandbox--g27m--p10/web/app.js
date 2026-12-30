const N = 48;
let grid = Array.from({length: N}, () => new Float64Array(N));
function resetGrid() {
  for (let y = 0; y < N; y++) grid[y].fill(0);
  for (let y = 18; y < 30; y++) for (let x = 18; x < 30; x++) grid[y][x] = 100.0;
}
function thomas(a, b, c, d) {
  const n = b.length, cp = new Float64Array(n), dp = new Float64Array(n), x = new Float64Array(n);
  cp[0] = n > 1 ? c[0] / b[0] : 0; dp[0] = d[0] / b[0];
  for (let i = 1; i < n; i++) {
    const den = b[i] - a[i] * cp[i - 1];
    cp[i] = i < n - 1 ? c[i] / den : 0;
    dp[i] = (d[i] - a[i] * dp[i - 1]) / den;
  }
  x[n - 1] = dp[n - 1];
  for (let i = n - 2; i >= 0; i--) x[i] = dp[i] - cp[i] * x[i + 1];
  return x;
}
function stepFTCS(alpha, dt) {
  const r = alpha * dt;
  const next = Array.from({length: N}, (_, y) => new Float64Array(grid[y]));
  for (let y = 1; y < N - 1; y++) {
    for (let x = 1; x < N - 1; x++) {
      next[y][x] = grid[y][x] + r * (grid[y + 1][x] + grid[y - 1][x] + grid[y][x + 1] + grid[y][x - 1] - 4 * grid[y][x]);
    }
  }
  grid = next;
}
function stepADI(alpha, dt) {
  const r = 0.5 * alpha * dt, m = N - 2;
  const a = new Float64Array(m).fill(-r), b = new Float64Array(m).fill(1 + 2 * r), c = new Float64Array(m).fill(-r);
  a[0] = 0; c[m - 1] = 0;
  const half = Array.from({length: N}, (_, y) => new Float64Array(grid[y]));
  for (let y = 1; y < N - 1; y++) {
    const rhs = new Float64Array(m);
    for (let i = 0; i < m; i++) rhs[i] = grid[y][i + 1] + r * (grid[y + 1][i + 1] - 2 * grid[y][i + 1] + grid[y - 1][i + 1]);
    rhs[0] += r * grid[y][0]; rhs[m - 1] += r * grid[y][N - 1];
    const sol = thomas(a, b, c, rhs);
    for (let i = 0; i < m; i++) half[y][i + 1] = sol[i];
  }
  const next = Array.from({length: N}, (_, y) => new Float64Array(half[y]));
  for (let x = 1; x < N - 1; x++) {
    const rhs = new Float64Array(m);
    for (let i = 0; i < m; i++) rhs[i] = half[i + 1][x] + r * (half[i + 1][x + 1] - 2 * half[i + 1][x] + half[i + 1][x - 1]);
    rhs[0] += r * half[0][x]; rhs[m - 1] += r * half[N - 1][x];
    const sol = thomas(a, b, c, rhs);
    for (let i = 0; i < m; i++) next[i + 1][x] = sol[i];
  }
  grid = next;
}
if (typeof document !== "undefined") {
  const canvas = document.getElementById("heatCanvas");
  const ctx = canvas.getContext("2d");
  const solverEl = document.getElementById("solver");
  const dtEl = document.getElementById("dt");
  const alphaEl = document.getElementById("alpha");
  const badge = document.getElementById("cflBadge");
  resetGrid();
  document.getElementById("resetBtn").onclick = resetGrid;
  canvas.addEventListener("pointermove", (e) => {
    if (e.buttons !== 1) return;
    const rect = canvas.getBoundingClientRect();
    const gx = Math.floor(((e.clientX - rect.left) / rect.width) * N);
    const gy = Math.floor(((e.clientY - rect.top) / rect.height) * N);
    if (gx > 0 && gx < N - 1 && gy > 0 && gy < N - 1) grid[gy][gx] = 100.0;
  });
  function loop() {
    const dt = parseFloat(dtEl.value), alpha = parseFloat(alphaEl.value);
    document.getElementById("dtVal").textContent = dt.toFixed(2);
    document.getElementById("alphaVal").textContent = alpha.toFixed(1);
    const r = alpha * dt;
    badge.textContent = `r = ${r.toFixed(2)} ${r > 0.25 && solverEl.value === "ftcs" ? "(CFL UNSTABLE!)" : "(Stable)"}`;
    if (solverEl.value === "adi") stepADI(alpha, dt); else stepFTCS(alpha, dt);
    const cell = canvas.width / N;
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const v = Math.max(0, Math.min(1, grid[y][x] / 100.0));
        ctx.fillStyle = `rgb(${Math.floor(255 * Math.min(1, v * 2))},${Math.floor(255 * Math.max(0, v * 2 - 0.5))},${Math.floor(80 + 175 * (1 - v))})`;
        ctx.fillRect(x * cell, y * cell, cell, cell);
      }
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
