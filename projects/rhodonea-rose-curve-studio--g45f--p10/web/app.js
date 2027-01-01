(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const pEl = document.getElementById("pSlider");
  const qEl = document.getElementById("qSlider");
  const pVal = document.getElementById("pVal");
  const qVal = document.getElementById("qVal");
  const stats = document.getElementById("stats");
  const btn = document.getElementById("toggleBtn");
  let running = true;
  let progress = 0;

  function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }

  function render() {
    const p = Number(pEl.value), q = Number(qEl.value);
    pVal.textContent = String(p);
    qVal.textContent = String(q);
    const g = gcd(p, q), pr = p / g, qr = q / g;
    const bothOdd = (pr % 2 === 1) && (qr % 2 === 1);
    const period = bothOdd ? qr * Math.PI : 2 * qr * Math.PI;
    const petals = bothOdd ? pr : 2 * pr;
    const k = pr / qr;
    const R = Math.min(cv.width, cv.height) * 0.41;
    const cx = cv.width / 2, cy = cv.height / 2;

    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.strokeStyle = "#1e293b";
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();

    const maxSteps = 1400;
    const drawSteps = Math.max(2, Math.floor(maxSteps * progress));
    ctx.beginPath();
    for (let i = 0; i <= drawSteps; i++) {
      const th = period * (i / maxSteps);
      const r = R * Math.cos(k * th);
      const x = cx + r * Math.cos(th);
      const y = cy - r * Math.sin(th);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.2;
    ctx.stroke();
    stats.textContent = `Reduced k = ${pr}/${qr} | Petals = ${petals} | Period = ${(period / Math.PI).toFixed(2)}π`;
  }

  function tick() {
    if (running) {
      progress = progress >= 1 ? 0.02 : Math.min(1, progress + 0.008);
      render();
      requestAnimationFrame(tick);
    }
  }
  function onSlider() {
    running = false;
    btn.textContent = "Replay";
    progress = 1;
    render();
  }
  pEl.addEventListener("input", onSlider);
  qEl.addEventListener("input", onSlider);
  btn.addEventListener("click", () => {
    running = !running;
    if (running && progress >= 1) progress = 0.02;
    btn.textContent = running ? "Pause" : "Resume";
    if (running) requestAnimationFrame(tick);
  });
  requestAnimationFrame(tick);
})();
