(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const ra = document.getElementById("ra");
  const rb = document.getElementById("rb");
  const rn = document.getElementById("rn");
  const va = document.getElementById("va");
  const vb = document.getElementById("vb");
  const vn = document.getElementById("vn");
  const stats = document.getElementById("stats");

  function sample(a, b, n, count = 400) {
    const exp = 2 / n;
    const pts = [];
    for (let i = 0; i < count; i++) {
      const t = (2 * Math.PI * i) / count;
      const ct = Math.cos(t), st = Math.sin(t);
      pts.push([
        a * Math.sign(ct) * Math.pow(Math.abs(ct), exp),
        b * Math.sign(st) * Math.pow(Math.abs(st), exp),
      ]);
    }
    return pts;
  }

  function render() {
    const a = Number(ra.value), b = Number(rb.value), n = Number(rn.value);
    va.textContent = String(a);
    vb.textContent = String(b);
    vn.textContent = n.toFixed(2);

    const w = cv.width, h = cv.height, cx = w / 2, cy = h / 2;
    ctx.clearRect(0, 0, w, h);

    // Grid & axes
    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 1;
    for (let g = -240; g <= 240; g += 40) {
      ctx.beginPath(); ctx.moveTo(cx + g, 0); ctx.lineTo(cx + g, h); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, cy + g); ctx.lineTo(w, cy + g); ctx.stroke();
    }
    ctx.strokeStyle = "#475569";
    ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(cx, h); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, cy); ctx.lineTo(w, cy); ctx.stroke();

    // Bounding box
    ctx.strokeStyle = "#334155";
    ctx.setLineDash([5, 5]);
    ctx.strokeRect(cx - a, cy - b, 2 * a, 2 * b);
    ctx.setLineDash([]);

    const pts = sample(a, b, n);
    let area2 = 0, perim = 0;
    ctx.beginPath();
    pts.forEach(([x, y], i) => {
      const px = cx + x, py = cy - y;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      const [nx, ny] = pts[(i + 1) % pts.length];
      area2 += x * ny - nx * y;
      perim += Math.hypot(nx - x, ny - y);
    });
    ctx.closePath();
    ctx.fillStyle = "rgba(56, 189, 248, 0.16)";
    ctx.fill();
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 3;
    ctx.stroke();

    const area = Math.abs(area2) * 0.5;
    const fillRatio = area / (4 * a * b);
    stats.innerHTML =
      `Area (px²): ${area.toFixed(1)}<br>` +
      `Box Fill Ratio: ${(fillRatio * 100).toFixed(2)}%<br>` +
      `Perimeter (px): ${perim.toFixed(1)}<br>` +
      `Shape Class: ${n < 1 ? "Hypoellipse (Star)" : n === 1 ? "Rhombus" : n < 2 ? "Subellipse" : n === 2 ? "Ellipse" : "Superellipse"}`;
  }

  [ra, rb, rn].forEach((el) => el.addEventListener("input", render));
  document.querySelectorAll("button[data-n]").forEach((btn) => {
    btn.addEventListener("click", () => { rn.value = btn.dataset.n; render(); });
  });
  render();
})();
