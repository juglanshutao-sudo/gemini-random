(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const pEl = document.getElementById("pEl");
  const qEl = document.getElementById("qEl");
  const evoEl = document.getElementById("evoEl");
  const pVal = document.getElementById("pVal");
  const qVal = document.getElementById("qVal");
  const stats = document.getElementById("stats");

  function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }

  function render() {
    let p = Number(pEl.value), q = Number(qEl.value);
    if (q >= p) { q = p - 1; qEl.value = String(q); }
    pVal.textContent = String(p);
    qVal.textContent = String(q);
    const g = gcd(p, q), pr = p / g, qr = q / g, k = pr / qr;
    const R = cv.width * 0.36, r = R / k;
    const cx = cv.width / 2, cy = cv.height / 2;
    const period = 2 * Math.PI * qr;
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.strokeStyle = "#1e293b";
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();

    const steps = 1600;
    if (evoEl.checked && k > 2) {
      const scale = k / (k - 2);
      ctx.beginPath();
      for (let i = 0; i <= steps; i++) {
        const t = period * (i / steps);
        const ex = scale * ((R - r) * Math.cos(t) - r * Math.cos((k - 1) * t));
        const ey = scale * ((R - r) * Math.sin(t) + r * Math.sin((k - 1) * t));
        const x = cx + ex * 0.55, y = cy - ey * 0.55;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = "rgba(245, 158, 11, 0.45)";
      ctx.lineWidth = 1.4;
      ctx.stroke();
    }
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const t = period * (i / steps);
      const x = cx + (R - r) * Math.cos(t) + r * Math.cos((k - 1) * t);
      const y = cy - ((R - r) * Math.sin(t) - r * Math.sin((k - 1) * t));
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.4;
    ctx.stroke();
    const arcNorm = (8 * (pr - qr) / pr).toFixed(4);
    stats.textContent = `Reduced k=${pr}/${qr} | Cusps=${pr} | Normalized Arc Length L/R = ${arcNorm}`;
  }

  pEl.addEventListener("input", render);
  qEl.addEventListener("input", render);
  evoEl.addEventListener("change", render);
  render();
})();
