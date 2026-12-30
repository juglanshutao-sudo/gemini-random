(function () {
  const GOLDEN = 180 * (3 - Math.sqrt(5));
  const canvas = document.getElementById("loomCanvas");
  const angEl = document.getElementById("angSlider");
  const nEl = document.getElementById("nSlider");
  const paraEl = document.getElementById("paraSelect");
  let animating = false;

  function draw() {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height, cx = W / 2, cy = H / 2;
    const angDeg = parseFloat(angEl.value);
    const N = parseInt(nEl.value, 10);
    const para = parseInt(paraEl.value, 10);
    document.getElementById("angVal").textContent = angDeg.toFixed(3);
    document.getElementById("nVal").textContent = String(N);

    ctx.clearRect(0, 0, W, H);
    const scale = (Math.min(W, H) * 0.45) / Math.sqrt(N);
    const rad = angDeg * Math.PI / 180;
    const pts = [];
    for (let k = 1; k <= N; k++) {
      const r = scale * Math.sqrt(k);
      const t = k * rad;
      pts.push({ x: cx + r * Math.cos(t), y: cy + r * Math.sin(t), k });
    }
    if (para > 0) {
      ctx.strokeStyle = "rgba(56, 189, 248, 0.28)";
      ctx.lineWidth = 1.2;
      for (let arm = 0; arm < para; arm++) {
        ctx.beginPath();
        let first = true;
        for (let i = arm; i < pts.length; i += para) {
          if (first) { ctx.moveTo(pts[i].x, pts[i].y); first = false; }
          else ctx.lineTo(pts[i].x, pts[i].y);
        }
        ctx.stroke();
      }
    }
    for (const p of pts) {
      const hue = (((p.k * 0.7 + (angDeg - 130) * 15) % 360) + 360) % 360;
      ctx.fillStyle = `hsl(${hue}, 82%, 62%)`;
      const rDot = 2.2 + 2.8 * Math.sqrt(p.k / N);
      ctx.beginPath(); ctx.arc(p.x, p.y, rDot, 0, Math.PI * 2); ctx.fill();
    }
  }

  function loop() {
    if (animating) {
      let v = parseFloat(angEl.value) + 0.015;
      if (v > 142) v = 134;
      angEl.value = v.toFixed(3);
      draw();
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(loop);
    }
  }

  if (canvas) {
    [angEl, nEl, paraEl].forEach((el) => el.addEventListener("input", draw));
    document.getElementById("goldenBtn").onclick = () => { angEl.value = GOLDEN.toFixed(3); draw(); };
    document.getElementById("animBtn").onclick = () => { animating = !animating; if (animating) loop(); };
    draw();
  }
})();
