const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const tel = document.getElementById("telemetry");
let charges = [];
let gaussLoop = { x: 0, y: 0, r: 1.6 };
let dragTarget = null;

const PLATE = {
  bg: "#FFFFFF",
  grid: "rgba(15, 23, 42, 0.06)",
  axis: "rgba(15, 23, 42, 0.16)",
  fieldLine: "rgba(15, 23, 42, 0.82)",
  eqDot: "rgba(71, 85, 105, 0.42)",
  gauss: "#0F766E",
  pos: "#DC2626",
  neg: "#2563EB",
  white: "#FFFFFF",
  navy: "#0F172A",
};

function loadPreset(name) {
  if (name === "dipole") {
    charges = [{ x: -1.4, y: 0, q: 1 }, { x: 1.4, y: 0, q: -1 }];
  } else if (name === "quadrupole") {
    charges = [
      { x: -1.2, y: -1.2, q: 1 },
      { x: 1.2, y: -1.2, q: -1 },
      { x: 1.2, y: 1.2, q: 1 },
      { x: -1.2, y: 1.2, q: -1 },
    ];
  } else {
    charges = [];
    for (let i = -2; i <= 2; i++) {
      charges.push({ x: -1.6, y: i * 0.65, q: 0.6 });
      charges.push({ x: 1.6, y: i * 0.65, q: -0.6 });
    }
  }
  draw();
}

function worldToScreen(wx, wy) {
  const s = Math.min(canvas.width, canvas.height) / 10;
  return [canvas.width / 2 + wx * s, canvas.height / 2 - wy * s];
}

function screenToWorld(sx, sy) {
  const s = Math.min(canvas.width, canvas.height) / 10;
  return [(sx - canvas.width / 2) / s, (canvas.height / 2 - sy) / s];
}

function eField(x, y, eps = 1e-4) {
  let ex = 0, ey = 0;
  for (const c of charges) {
    const dx = x - c.x, dy = y - c.y, r2 = dx * dx + dy * dy + eps;
    ex += (c.q * dx) / r2;
    ey += (c.q * dy) / r2;
  }
  return [ex, ey];
}

function potential(x, y) {
  let v = 0;
  for (const c of charges) {
    const dx = x - c.x, dy = y - c.y;
    v -= 0.5 * c.q * Math.log(dx * dx + dy * dy + 1e-4);
  }
  return v;
}

function traceLine(x0, y0, dir) {
  const pts = [[x0, y0]];
  let x = x0, y = y0, h = 0.06;
  for (let i = 0; i < 240; i++) {
    const [ex, ey] = eField(x, y);
    const m = Math.hypot(ex, ey);
    if (m < 1e-6) break;
    x += (dir * h * ex) / m;
    y += (dir * h * ey) / m;
    pts.push([x, y]);
    if (Math.abs(x) > 7 || Math.abs(y) > 7) break;
    if (charges.some((c) => Math.hypot(x - c.x, y - c.y) < 0.16)) break;
  }
  return pts;
}

function drawGrid() {
  const s = Math.min(canvas.width, canvas.height) / 10;
  ctx.strokeStyle = PLATE.grid;
  ctx.lineWidth = 1;
  for (let u = -8; u <= 8; u++) {
    const [vx] = worldToScreen(u, 0);
    if (vx >= 0 && vx <= canvas.width) {
      ctx.beginPath();
      ctx.moveTo(vx, 0);
      ctx.lineTo(vx, canvas.height);
      ctx.stroke();
    }
    const [, hy] = worldToScreen(0, u);
    if (hy >= 0 && hy <= canvas.height) {
      ctx.beginPath();
      ctx.moveTo(0, hy);
      ctx.lineTo(canvas.width, hy);
      ctx.stroke();
    }
  }
  const [ox, oy] = worldToScreen(0, 0);
  ctx.strokeStyle = PLATE.axis;
  ctx.beginPath();
  ctx.moveTo(0, oy);
  ctx.lineTo(canvas.width, oy);
  ctx.moveTo(ox, 0);
  ctx.lineTo(ox, canvas.height);
  ctx.stroke();
  return s;
}

function drawArrowHead(pts, dir) {
  if (pts.length < 28) return;
  const idx = Math.floor(pts.length * 0.45);
  const p0 = worldToScreen(pts[idx - 1][0], pts[idx - 1][1]);
  const p1 = worldToScreen(pts[idx][0], pts[idx][1]);
  const dx = dir * (p1[0] - p0[0]);
  const dy = dir * (p1[1] - p0[1]);
  const ang = Math.atan2(dy, dx);
  const len = 6;
  ctx.beginPath();
  ctx.moveTo(p1[0] - len * Math.cos(ang - 0.5), p1[1] - len * Math.sin(ang - 0.5));
  ctx.lineTo(p1[0], p1[1]);
  ctx.lineTo(p1[0] - len * Math.cos(ang + 0.5), p1[1] - len * Math.sin(ang + 0.5));
  ctx.stroke();
}

function draw() {
  canvas.width = canvas.clientWidth;
  canvas.height = canvas.clientHeight;
  ctx.fillStyle = PLATE.bg;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  drawGrid();

  if (document.getElementById("showEq").checked) {
    const step = 10;
    ctx.fillStyle = PLATE.eqDot;
    for (let sx = 0; sx < canvas.width; sx += step) {
      for (let sy = 0; sy < canvas.height; sy += step) {
        const [wx, wy] = screenToWorld(sx, sy);
        const v = potential(wx, wy);
        if (Math.abs((((v * 2.5) % 1) + 1) % 1 - 0.5) < 0.045) {
          ctx.fillRect(sx, sy, 2, 2);
        }
      }
    }
  }

  ctx.strokeStyle = PLATE.fieldLine;
  ctx.lineWidth = 1.25;
  for (const c of charges) {
    const nLines = Math.max(8, Math.round(Math.abs(c.q) * 14));
    const dir = c.q >= 0 ? 1 : -1;
    for (let i = 0; i < nLines; i++) {
      const a = (2 * Math.PI * i) / nLines;
      const pts = traceLine(c.x + 0.18 * Math.cos(a), c.y + 0.18 * Math.sin(a), dir);
      ctx.beginPath();
      pts.forEach(([wx, wy], idx) => {
        const [sx, sy] = worldToScreen(wx, wy);
        if (idx === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      });
      ctx.stroke();
      drawArrowHead(pts, dir);
    }
  }

  if (document.getElementById("showGauss").checked) {
    const [gx, gy] = worldToScreen(gaussLoop.x, gaussLoop.y);
    const s = Math.min(canvas.width, canvas.height) / 10;
    ctx.strokeStyle = PLATE.gauss;
    ctx.setLineDash([7, 5]);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(gx, gy, gaussLoop.r * s, 0, 2 * Math.PI);
    ctx.stroke();
    ctx.setLineDash([]);

    let flux = 0, N = 360, dth = (2 * Math.PI) / N, ds = gaussLoop.r * dth;
    for (let i = 0; i < N; i++) {
      const th = (i + 0.5) * dth, nx = Math.cos(th), ny = Math.sin(th);
      const [ex, ey] = eField(gaussLoop.x + gaussLoop.r * nx, gaussLoop.y + gaussLoop.r * ny, 1e-8);
      flux += (ex * nx + ey * ny) * ds;
    }
    const qEnc = charges
      .filter((c) => Math.hypot(c.x - gaussLoop.x, c.y - gaussLoop.y) < gaussLoop.r)
      .reduce((a, b) => a + b.q, 0);
    tel.textContent = `Gauss Flux: ${flux.toFixed(2)} | 2\u03C0\u00B7Q_enc: ${(2 * Math.PI * qEnc).toFixed(2)}`;
  } else {
    tel.textContent = `Gauss Loop hidden | Charges: ${charges.length}`;
  }

  for (const c of charges) {
    const [sx, sy] = worldToScreen(c.x, c.y);
    ctx.fillStyle = c.q >= 0 ? PLATE.pos : PLATE.neg;
    ctx.beginPath();
    ctx.arc(sx, sy, 13, 0, 2 * Math.PI);
    ctx.fill();
    ctx.strokeStyle = PLATE.white;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.strokeStyle = PLATE.navy;
    ctx.lineWidth = 0.9;
    ctx.stroke();
    ctx.fillStyle = PLATE.white;
    ctx.font = 'bold 14px "Georgia", serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(c.q >= 0 ? "+" : "\u2212", sx, sy + 0.5);
  }
}

function getWorldFromEvent(e) {
  const rect = canvas.getBoundingClientRect();
  return screenToWorld(e.clientX - rect.left, e.clientY - rect.top);
}

canvas.addEventListener("pointerdown", (e) => {
  const [wx, wy] = getWorldFromEvent(e);
  dragTarget = charges.find((c) => Math.hypot(c.x - wx, c.y - wy) < 0.35) || null;
  if (!dragTarget && Math.abs(Math.hypot(wx - gaussLoop.x, wy - gaussLoop.y) - gaussLoop.r) < 0.35) {
    dragTarget = gaussLoop;
  }
  if (dragTarget && canvas.setPointerCapture) {
    canvas.setPointerCapture(e.pointerId);
  }
});

canvas.addEventListener("pointermove", (e) => {
  if (!dragTarget) return;
  const [wx, wy] = getWorldFromEvent(e);
  dragTarget.x = wx;
  dragTarget.y = wy;
  draw();
});

window.addEventListener("pointerup", () => {
  dragTarget = null;
});

document.getElementById("preset").onchange = (e) => loadPreset(e.target.value);
document.getElementById("addPos").onclick = () => {
  charges.push({ x: (Math.random() - 0.5) * 3, y: (Math.random() - 0.5) * 3, q: 1 });
  draw();
};
document.getElementById("addNeg").onclick = () => {
  charges.push({ x: (Math.random() - 0.5) * 3, y: (Math.random() - 0.5) * 3, q: -1 });
  draw();
};
document.getElementById("showEq").onchange = draw;
document.getElementById("showGauss").onchange = draw;
window.addEventListener("resize", draw);
loadPreset("dipole");
