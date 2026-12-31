const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const presetEl = document.getElementById("preset"), ptsEl = document.getElementById("pts");
const PRESETS = {
  barnsley_fern: [[0.01,0,0,0,0.16,0,0],[0.85,0.85,0.04,-0.04,0.85,0,1.6],[0.07,0.20,-0.26,0.23,0.22,0,1.6],[0.07,-0.15,0.28,0.26,0.24,0,0.44]],
  sierpinski: [[1/3,0.5,0,0,0.5,0,0],[1/3,0.5,0,0,0.5,0.5,0],[1/3,0.5,0,0,0.5,0.25,0.433]],
  heighway_dragon: [[0.5,0.5,-0.5,0.5,0.5,0,0],[0.5,-0.5,-0.5,0.5,-0.5,1,0]]
};
function render() {
  const dpr = window.devicePixelRatio || 1;
  const W = 480, H = 480;
  if (cv.width !== W * dpr || cv.height !== H * dpr) {
    cv.width = W * dpr; cv.height = H * dpr;
    cv.style.width = W + "px"; cv.style.height = H + "px";
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const rules = PRESETS[presetEl.value], n = +ptsEl.value;
  let x = 0, y = 0;
  const xs = new Float64Array(n), ys = new Float64Array(n);
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (let i = 0; i < n + 40; i++) {
    let u = Math.random(), acc = 0, r = rules[rules.length - 1];
    for (const rule of rules) { acc += rule[0]; if (u <= acc) { r = rule; break; } }
    const nx = r[1]*x + r[2]*y + r[5], ny = r[3]*x + r[4]*y + r[6];
    x = nx; y = ny;
    if (i >= 40) {
      const k = i - 40; xs[k] = x; ys[k] = y;
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
  }
  const spanX = Math.max(maxX - minX, 1e-6), spanY = Math.max(maxY - minY, 1e-6);
  const scale = 440 / Math.max(spanX, spanY);
  const offX = (W - spanX * scale) * 0.5, offY = (H - spanY * scale) * 0.5;
  ctx.fillStyle = "#0b1120"; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "#34d399";
  for (let i = 0; i < n; i++) {
    const px = offX + (xs[i] - minX) * scale;
    const py = H - offY - (ys[i] - minY) * scale;
    ctx.fillRect(px, py, 1.2, 1.2);
  }
}
presetEl.onchange = render; ptsEl.oninput = render; render();
