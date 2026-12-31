const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const depthEl = document.getElementById("depth"), critEl = document.getElementById("crit");
const data = [];
for (let i = 0; i < 60; i++) {
  const x = (i * 37 % 380) + 20, y = (i * 61 % 320) + 20;
  const lbl = ((x > 210) ^ (y > 180)) ? 1 : 0;
  data.push([x, y, lbl]);
}
function imp(arr, crit) {
  if (!arr.length) return 0;
  const c1 = arr.filter(p => p[2] === 1).length, p1 = c1 / arr.length, p0 = 1 - p1;
  if (crit === "gini") return 1 - p0 * p0 - p1 * p1;
  return -(p0 > 0 ? p0 * Math.log2(p0) : 0) - (p1 > 0 ? p1 * Math.log2(p1) : 0);
}
function build(arr, depth, crit) {
  const c1 = arr.filter(p => p[2] === 1).length, maj = c1 >= arr.length - c1 ? 1 : 0;
  if (depth <= 0 || c1 === 0 || c1 === arr.length) return { leaf: true, label: maj };
  let bestG = -1, bf = 0, bt = 0, base = imp(arr, crit);
  for (let f = 0; f < 2; f++) {
    const vals = [...new Set(arr.map(p => p[f]))].sort((a, b) => a - b);
    for (let i = 1; i < vals.length; i++) {
      const thr = 0.5 * (vals[i - 1] + vals[i]);
      const L = arr.filter(p => p[f] <= thr), R = arr.filter(p => p[f] > thr);
      const g = base - (L.length * imp(L, crit) + R.length * imp(R, crit)) / arr.length;
      if (g > bestG) { bestG = g; bf = f; bt = thr; }
    }
  }
  if (bestG <= 1e-9) return { leaf: true, label: maj };
  return { leaf: false, f: bf, t: bt, left: build(arr.filter(p => p[bf] <= bt), depth - 1, crit), right: build(arr.filter(p => p[bf] > bt), depth - 1, crit) };
}
function pred(node, x, y) { while (!node.leaf) node = (node.f === 0 ? x : y) <= node.t ? node.left : node.right; return node.label; }
function draw() {
  const tree = build(data, +depthEl.value, critEl.value);
  const step = 6;
  for (let y = 0; y < cv.height; y += step) for (let x = 0; x < cv.width; x += step) {
    ctx.fillStyle = pred(tree, x, y) ? "rgba(245,158,11,0.22)" : "rgba(56,189,248,0.22)";
    ctx.fillRect(x, y, step, step);
  }
  for (const [x, y, l] of data) {
    ctx.fillStyle = l ? "#f59e0b" : "#38bdf8"; ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
  }
}
depthEl.addEventListener("input", draw); critEl.addEventListener("change", draw); draw();
