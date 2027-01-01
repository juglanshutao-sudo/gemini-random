(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const modeEl = document.getElementById("modeEl");
  const nEl = document.getElementById("nEl");
  const nVal = document.getElementById("nVal");
  const info = document.getElementById("info");

  function sieve(limit) {
    const p = new Uint8Array(limit + 1);
    p.fill(1); p[0] = 0; p[1] = 0;
    for (let i = 2; i * i <= limit; i++) if (p[i]) for (let j = i * i; j <= limit; j += i) p[j] = 0;
    return p;
  }

  function render() {
    const N = Number(nEl.value);
    nVal.textContent = String(N);
    const isP = sieve(N);
    const euler = new Set();
    for (let k = 0; k * k + k + 41 <= N; k++) euler.add(k * k + k + 41);
    ctx.clearRect(0, 0, cv.width, cv.height);
    const cx = cv.width / 2, cy = cv.height / 2;
    let primes = 0;
    if (modeEl.value === "ulam") {
      const side = Math.ceil(Math.sqrt(N)) + 2;
      const step = Math.max(2, Math.floor((cv.width - 20) / side));
      let x = 0, y = 0, dx = 1, dy = 0, segLen = 1, segPassed = 0, turns = 0;
      for (let n = 1; n <= N; n++) {
        if (isP[n]) {
          primes++;
          ctx.fillStyle = euler.has(n) ? "#f59e0b" : "#38bdf8";
          ctx.fillRect(cx + x * step, cy - y * step, Math.max(2, step - 1), Math.max(2, step - 1));
        }
        x += dx; y += dy; segPassed++;
        if (segPassed === segLen) {
          segPassed = 0;
          [dx, dy] = [-dy, dx];
          turns++;
          if (turns % 2 === 0) segLen++;
        }
      }
    } else {
      const scale = (cv.width * 0.45) / Math.sqrt(N);
      for (let n = 2; n <= N; n++) {
        if (!isP[n]) continue;
        primes++;
        const r = Math.sqrt(n), th = 2 * Math.PI * r;
        ctx.fillStyle = euler.has(n) ? "#f59e0b" : "#38bdf8";
        ctx.fillRect(cx + r * Math.cos(th) * scale, cy - r * Math.sin(th) * scale, 2.5, 2.5);
      }
    }
    info.textContent = `N=${N} | Primes=${primes} (${(100 * primes / N).toFixed(2)}%) | Gold = Euler n^2+n+41`;
  }

  modeEl.addEventListener("change", render);
  nEl.addEventListener("input", render);
  render();
})();
