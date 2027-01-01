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
  const ctx = syncHiDPI(cv, 512, 512);
  let x = 0.1, y = 0.1;
  const a = -1.4, b = 1.6, c = 1.0, d = 0.7;
  ctx.fillStyle = "#090b10";
  ctx.fillRect(0, 0, 512, 512);
  ctx.fillStyle = "rgba(96, 180, 255, 0.08)";
  for (let i = 0; i < 60000; i++) {
    const nx = Math.sin(a * y) + c * Math.cos(a * x);
    const ny = Math.sin(b * x) + d * Math.cos(b * y);
    x = nx; y = ny;
    ctx.fillRect(256 + x * 110, 256 + y * 110, 1, 1);
  }
}
