function syncHiDPI(canvas, w, h) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const ctx = syncHiDPI(cv, 480, 480);
  const S = 60;
  for (let r = 0; r < 8; r++) {
    for (let c = 0; c < 8; c++) {
      ctx.fillStyle = (r + c) % 2 ? "#4a5568" : "#cbd5e0";
      ctx.fillRect(c * S, r * S, S, S);
      if ((r + c) % 2 === 1 && (r < 3 || r > 4)) {
        ctx.beginPath();
        ctx.arc(c * S + S / 2, r * S + S / 2, 22, 0, Math.PI * 2);
        ctx.fillStyle = r < 3 ? "#1a202c" : "#e53e3e";
        ctx.fill();
      }
    }
  }
}
