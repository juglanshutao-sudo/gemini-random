const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const ordEl = document.getElementById("ord");
const ordVal = document.getElementById("ordVal");
const infoEl = document.getElementById("info");

let box = { x0: 2, y0: 2, x1: 7, y1: 7 };
let dragging = false;

function part1by1(n) {
  n = (n | (n << 8)) & 0x00FF00FF;
  n = (n | (n << 4)) & 0x0F0F0F0F;
  n = (n | (n << 2)) & 0x33333333;
  n = (n | (n << 1)) & 0x55555555;
  return n;
}
function mortonEncode(x, y) { return (part1by1(x) | (part1by1(y) << 1)) >>> 0; }

function countRuns(arr) {
  if (!arr.length) return 0;
  let r = 1;
  for (let i = 1; i < arr.length; i++) if (arr[i] !== arr[i - 1] + 1) r++;
  return r;
}

function render() {
  const k = parseInt(ordEl.value, 10);
  const side = 1 << k;
  ordVal.textContent = `${k} (${side}x${side})`;
  const pad = 28, cell = (cv.width - pad * 2) / side;

  ctx.clearRect(0, 0, cv.width, cv.height);
  const x0 = Math.min(box.x0, box.x1), x1 = Math.max(box.x0, box.x1);
  const y0 = Math.min(box.y0, box.y1), y1 = Math.max(box.y0, box.y1);

  // Highlight query box
  ctx.fillStyle = "rgba(88, 166, 255, 0.22)";
  ctx.fillRect(pad + x0 * cell, pad + y0 * cell, (x1 - x0 + 1) * cell, (y1 - y0 + 1) * cell);

  // Draw Z-order curve
  const pts = [];
  for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) pts.push({ x, y, z: mortonEncode(x, y) });
  pts.sort((a, b) => a.z - b.z);

  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    ctx.strokeStyle = `hsl(${(i / pts.length) * 260}, 85%, 60%)`;
    ctx.lineWidth = Math.max(1.2, 4 - k * 0.5);
    ctx.beginPath();
    ctx.moveTo(pad + (a.x + 0.5) * cell, pad + (a.y + 0.5) * cell);
    ctx.lineTo(pad + (b.x + 0.5) * cell, pad + (b.y + 0.5) * cell);
    ctx.stroke();
  }

  const zList = [], rList = [];
  for (let y = Math.max(0, y0); y <= Math.min(side - 1, y1); y++) {
    for (let x = Math.max(0, x0); x <= Math.min(side - 1, x1); x++) {
      zList.push(mortonEncode(x, y));
      rList.push(y * side + x);
    }
  }
  zList.sort((a, b) => a - b);
  rList.sort((a, b) => a - b);
  infoEl.textContent = `Box [${x0}..${x1}]x[${y0}..${y1}] (${zList.length} cells) -> Morton runs: ${countRuns(zList)} vs Row-Major runs: ${countRuns(rList)}`;
}

function cellFromEvt(e) {
  const rect = cv.getBoundingClientRect();
  const side = 1 << parseInt(ordEl.value, 10);
  const pad = 28, cell = (cv.width - pad * 2) / side;
  const sx = (e.clientX - rect.left) * (cv.width / rect.width);
  const sy = (e.clientY - rect.top) * (cv.height / rect.height);
  const x = Math.max(0, Math.min(side - 1, Math.floor((sx - pad) / cell)));
  const y = Math.max(0, Math.min(side - 1, Math.floor((sy - pad) / cell)));
  return [x, y];
}

cv.addEventListener("mousedown", (e) => { dragging = true; const [x, y] = cellFromEvt(e); box = { x0: x, y0: y, x1: x, y1: y }; render(); });
cv.addEventListener("mousemove", (e) => { if (!dragging) return; const [x, y] = cellFromEvt(e); box.x1 = x; box.y1 = y; render(); });
window.addEventListener("mouseup", () => { dragging = false; });
ordEl.addEventListener("input", () => {
  const side = 1 << parseInt(ordEl.value, 10);
  box = { x0: 0, y0: 0, x1: Math.min(side - 1, Math.floor(side / 2) - 1), y1: Math.min(side - 1, Math.floor(side / 2) - 1) };
  render();
});
render();
