const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const modeEl = document.getElementById("mode");
const nIn = document.getElementById("nIn");
const nVal = document.getElementById("nVal");
const stats = document.getElementById("stats");
const SIZE = 520;

function setupHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = SIZE + "px";
  cv.style.height = SIZE + "px";
  cv.width = Math.round(SIZE * dpr);
  cv.height = Math.round(SIZE * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
setupHiDPI();

function sieve(limit) {
  const p = new Uint8Array(limit + 1); p.fill(1); p[0] = 0; p[1] = 0;
  for (let i = 2; i * i <= limit; i++) if (p[i]) for (let j = i * i; j <= limit; j += i) p[j] = 0;
  return p;
}
function ulamCoord(n) {
  if (n === 1) return [0, 0];
  const k = Math.ceil((Math.sqrt(n) - 1) / 2);
  let t = 2 * k + 1, m = t * t; t -= 1;
  if (n >= m - t) return [k - (m - n), -k];
  m -= t; if (n >= m - t) return [-k, -k + (m - n)];
  m -= t; if (n >= m - t) return [-k + (m - n), k];
  return [k, k - (m - n - t)];
}
function draw() {
  const N = parseInt(nIn.value, 10);
  nVal.textContent = N;
  const isP = sieve(N);
  const eulerSet = new Set();
  for (let k = 0; k * k + k + 41 <= N; k++) eulerSet.add(k * k + k + 41);
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, SIZE, SIZE);
  const cx = SIZE / 2, cy = SIZE / 2;
  let primes = 0;
  if (modeEl.value === "ulam") {
    const maxK = Math.ceil((Math.sqrt(N) - 1) / 2);
    const step = (SIZE * 0.46) / Math.max(1, maxK);
    for (let n = 2; n <= N; n++) {
      if (!isP[n]) continue;
      primes++;
      const [x, y] = ulamCoord(n);
      ctx.fillStyle = eulerSet.has(n) ? "#f59e0b" : "#38bdf8";
      ctx.fillRect(cx + x * step, cy - y * step, Math.max(1.6, step * 0.85), Math.max(1.6, step * 0.85));
    }
  } else {
    const scale = (SIZE * 0.46) / Math.sqrt(N);
    for (let n = 2; n <= N; n++) {
      if (!isP[n]) continue;
      primes++;
      const r = Math.sqrt(n), th = 2 * Math.PI * r;
      ctx.fillStyle = eulerSet.has(n) ? "#f59e0b" : "#38bdf8";
      ctx.fillRect(cx + r * Math.cos(th) * scale, cy - r * Math.sin(th) * scale, 2.2, 2.2);
    }
  }
  stats.textContent = `N = ${N} | Primes: ${primes} (${((primes / N) * 100).toFixed(2)}%) | Euler n^2+n+41 highlighted in amber`;
}
modeEl.addEventListener("change", draw);
nIn.addEventListener("input", draw);
draw();
