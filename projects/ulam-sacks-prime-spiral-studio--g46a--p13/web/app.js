(function () {
  "use strict";

  const MAX_LIMIT = 25000;
  const isPrime = new Uint8Array(MAX_LIMIT + 1);
  isPrime.fill(1);
  isPrime[0] = 0; isPrime[1] = 0;
  for (let i = 2; i * i <= MAX_LIMIT; i++) {
    if (isPrime[i]) {
      for (let j = i * i; j <= MAX_LIMIT; j += i) isPrime[j] = 0;
    }
  }

  const eulerSet = new Set();
  for (let n = 0; n * n + n + 41 <= MAX_LIMIT; n++) {
    const val = n * n + n + 41;
    if (isPrime[val]) eulerSet.add(val);
  }

  let mode = "sacks";
  const canvas = document.getElementById("spiral-canvas");
  const ctx = canvas.getContext("2d");
  const maxNSlider = document.getElementById("max-n");
  const maxNVal = document.getElementById("max-n-val");
  const chkEuler = document.getElementById("chk-euler");
  const modeBadge = document.getElementById("mode-badge");
  const stPrimes = document.getElementById("st-primes");
  const stPnt = document.getElementById("st-pnt");
  const stDensity = document.getElementById("st-density");
  const stEuler = document.getElementById("st-euler");

  function ulamCoord(n) {
    if (n === 1) return [0, 0];
    const k = Math.ceil((Math.sqrt(n) - 1) / 2);
    let t = 2 * k + 1;
    let m = t * t;
    t -= 1;
    if (n >= m - t) return [k - (m - n), -k];
    m -= t;
    if (n >= m - t) return [-k, -k + (m - n)];
    m -= t;
    if (n >= m - t) return [-k + (m - n), k];
    return [k, k - (m - n - t)];
  }

  function render() {
    const N = parseInt(maxNSlider.value, 10);
    const showEuler = chkEuler.checked;
    maxNVal.textContent = N.toLocaleString();
    modeBadge.textContent = mode === "sacks" ? "Sacks Archimedean Spiral" : "Ulam Square Spiral";

    const W = canvas.width, H = canvas.height;
    const cx = W / 2, cy = H / 2;
    ctx.fillStyle = "#060B16";
    ctx.fillRect(0, 0, W, H);

    // Subtle astrolabe rings
    ctx.strokeStyle = "rgba(56, 189, 248, 0.12)";
    ctx.lineWidth = 1;
    for (let r = 1; r <= 4; r++) {
      ctx.beginPath();
      ctx.arc(cx, cy, (W * 0.45 * r) / 4, 0, Math.PI * 2);
      ctx.stroke();
    }

    const maxR = Math.sqrt(N);
    const halfGrid = Math.ceil((maxR - 1) / 2) + 1;
    const dotSize = N > 12000 ? 1.8 : (N > 4000 ? 2.4 : 3.2);

    let primeCount = 0;
    let eulerCount = 0;

    for (let n = 2; n <= N; n++) {
      if (!isPrime[n]) continue;
      primeCount++;
      const isEu = eulerSet.has(n);
      if (isEu) eulerCount++;

      let px, py;
      if (mode === "sacks") {
        const r = Math.sqrt(n);
        const theta = 2 * Math.PI * r;
        const scale = (W * 0.46) / maxR;
        px = cx + r * Math.cos(theta) * scale;
        py = cy - r * Math.sin(theta) * scale;
      } else {
        const [gx, gy] = ulamCoord(n);
        const scale = (W * 0.46) / halfGrid;
        px = cx + gx * scale;
        py = cy - gy * scale;
      }

      if (showEuler && isEu) {
        ctx.fillStyle = "#F5B942";
        ctx.beginPath();
        ctx.arc(px, py, dotSize + 1.4, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = "rgba(226, 238, 255, 0.88)";
        ctx.fillRect(px - dotSize / 2, py - dotSize / 2, dotSize, dotSize);
      }
    }

    stPrimes.textContent = primeCount.toLocaleString();
    stPnt.textContent = Math.round(N / Math.log(N)).toLocaleString();
    stDensity.textContent = ((primeCount / N) * 100).toFixed(2) + "%";
    stEuler.textContent = String(eulerCount);
  }

  document.querySelectorAll(".m-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".m-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      mode = btn.dataset.mode;
      render();
    });
  });

  maxNSlider.addEventListener("input", render);
  chkEuler.addEventListener("change", render);

  render();
})();
