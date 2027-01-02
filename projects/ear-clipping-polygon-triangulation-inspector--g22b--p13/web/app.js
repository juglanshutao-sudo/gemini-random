// Ear-Clipping Polygon Triangulation Inspector (HiDPI + Draggable Vertices + Step Playback)
const PRESETS = [
  { name: "Chevron", pts: [[110,90],[340,170],[570,90],[510,370],[340,265],[170,370]] },
  { name: "Five-Point Star", pts: [[340,55],[400,175],[535,190],[435,280],[465,405],[340,340],[215,405],[245,280],[145,190],[280,175]] },
  { name: "Concave Comb", pts: [[90,90],[590,90],[590,370],[490,370],[490,190],[410,190],[410,370],[300,370],[300,190],[220,190],[220,370],[90,370]] },
  { name: "Spiral Hook", pts: [[110,80],[570,80],[570,380],[150,380],[150,170],[460,170],[460,300],[260,300],[260,240],[390,240],[390,220],[210,220],[210,330],[510,330],[510,130],[110,130]] }
];

function signedArea(pts) {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return 0.5 * a;
}

function cross(o, a, b) {
  return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
}

function pointInTri(p, a, b, c) {
  const c1 = cross(a, b, p), c2 = cross(b, c, p), c3 = cross(c, a, p);
  return c1 >= -1e-9 && c2 >= -1e-9 && c3 >= -1e-9;
}

function triangulateEarClipping(pts) {
  if (pts.length < 3) return [];
  const area = signedArea(pts);
  let idx = pts.map((_, i) => i);
  if (area < 0) idx.reverse();
  const tris = [];
  let guard = 0;
  while (idx.length > 3 && guard < pts.length * pts.length) {
    guard++;
    let clipped = false;
    for (let i = 0; i < idx.length; i++) {
      const ia = idx[(i - 1 + idx.length) % idx.length];
      const ib = idx[i];
      const ic = idx[(i + 1) % idx.length];
      const a = pts[ia], b = pts[ib], c = pts[ic];
      if (cross(a, b, c) <= 1e-9) continue;
      let hasInside = false;
      for (const j of idx) {
        if (j === ia || j === ib || j === ic) continue;
        if (pointInTri(pts[j], a, b, c)) { hasInside = true; break; }
      }
      if (!hasInside) {
        tris.push([ia, ib, ic]);
        idx.splice(i, 1);
        clipped = true;
        break;
      }
    }
    if (!clipped) break;
  }
  if (idx.length === 3) tris.push([idx[0], idx[1], idx[2]]);
  return tris;
}

const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
let presetIdx = 0;
let poly = PRESETS[0].pts.map(p => [...p]);
let tris = [];
let showSteps = 0;
let dragIdx = -1;
let animTimer = null;

function setupCanvas() {
  if (!canvas || !ctx) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = 680 * dpr;
  canvas.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function recompute(snapToMax = true) {
  tris = triangulateEarClipping(poly);
  const slider = document.getElementById("stepSlider");
  if (slider) {
    slider.max = String(tris.length);
    if (snapToMax) showSteps = tris.length;
    showSteps = Math.min(showSteps, tris.length);
    slider.value = String(showSteps);
  }
  draw();
}

function draw() {
  if (!ctx) return;
  const W = 680, H = 460;
  ctx.fillStyle = "#fafaf7";
  ctx.fillRect(0, 0, W, H);

  // Quad-ruled notebook grid
  ctx.strokeStyle = "#e6ebe3";
  ctx.lineWidth = 1;
  for (let x = 20; x < W; x += 20) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = 20; y < H; y += 20) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

  const area = signedArea(poly);
  const sign = area >= 0 ? 1 : -1;

  // Draw clipped triangles
  for (let k = 0; k < showSteps && k < tris.length; k++) {
    const [ia, ib, ic] = tris[k];
    const isLatest = k === showSteps - 1 && showSteps < tris.length;
    ctx.beginPath();
    ctx.moveTo(poly[ia][0], poly[ia][1]);
    ctx.lineTo(poly[ib][0], poly[ib][1]);
    ctx.lineTo(poly[ic][0], poly[ic][1]);
    ctx.closePath();
    ctx.fillStyle = isLatest ? "rgba(217, 119, 6, 0.28)" : `rgba(3, 105, 161, ${0.07 + (k % 3) * 0.04})`;
    ctx.fill();
    ctx.strokeStyle = isLatest ? "#b45309" : "rgba(3, 105, 161, 0.48)";
    ctx.lineWidth = isLatest ? 2 : 1.25;
    ctx.setLineDash(isLatest ? [] : [4, 3]);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Polygon perimeter
  ctx.beginPath();
  poly.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
  ctx.closePath();
  ctx.strokeStyle = "#0369a1";
  ctx.lineWidth = 2.4;
  ctx.stroke();

  // Vertices (convex vs reflex)
  for (let i = 0; i < poly.length; i++) {
    const prev = poly[(i - 1 + poly.length) % poly.length];
    const cur = poly[i];
    const next = poly[(i + 1) % poly.length];
    const isConvex = cross(prev, cur, next) * sign > 0;
    ctx.beginPath();
    ctx.arc(cur[0], cur[1], i === dragIdx ? 8 : 6, 0, Math.PI * 2);
    ctx.fillStyle = isConvex ? "#047857" : "#be123c";
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#1e293b";
    ctx.font = "600 11px ui-monospace, Menlo, monospace";
    ctx.fillText(`v${i}`, cur[0] + 9, cur[1] - 6);
  }

  document.getElementById("mVerts").textContent = String(poly.length);
  document.getElementById("mTris").textContent = `${showSteps}/${tris.length}`;
  document.getElementById("mArea").textContent = `${Math.abs(Math.round(area))} px²`;
  document.getElementById("mWind").textContent = area >= 0 ? "CW (screen)" : "CCW (screen)";
  document.getElementById("stepLabel").textContent = showSteps === tris.length ? `All (${tris.length})` : `${showSteps}/${tris.length}`;
  const warn = tris.length < Math.max(0, poly.length - 2)
    ? `<div style="color:#be123c;font-weight:600;margin-bottom:4px;">Warning: self-intersecting or degenerate polygon (${tris.length}/${Math.max(0, poly.length - 2)} ears). Drag vertices apart to restore simple boundary.</div>`
    : "";
  document.getElementById("triList").innerHTML = warn + (tris.length
    ? tris.slice(0, showSteps).map((t, i) => `T${i + 1}: (v${t[0]}, v${t[1]}, v${t[2]})`).join("<br>")
    : "No ears clipped yet — drag slider or click Animate.");
}

if (canvas) {
  setupCanvas();
  const btnPlayEl = document.getElementById("btnPlay");
  function stopAnim() {
    if (animTimer) { clearInterval(animTimer); animTimer = null; }
    if (btnPlayEl) { btnPlayEl.textContent = "Animate"; btnPlayEl.setAttribute("aria-pressed", "false"); }
  }
  const presetGrid = document.getElementById("presetGrid");
  PRESETS.forEach((p, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn";
    btn.setAttribute("aria-pressed", idx === 0 ? "true" : "false");
    btn.textContent = p.name;
    btn.addEventListener("click", () => {
      stopAnim();
      presetIdx = idx;
      for (const b of presetGrid.querySelectorAll("button")) b.setAttribute("aria-pressed", "false");
      btn.setAttribute("aria-pressed", "true");
      poly = p.pts.map(pt => [...pt]);
      recompute(true);
    });
    presetGrid.appendChild(btn);
  });

  function getPos(e) {
    const rect = canvas.getBoundingClientRect();
    return [(e.clientX - rect.left) * (680 / rect.width), (e.clientY - rect.top) * (460 / rect.height)];
  }
  canvas.addEventListener("pointerdown", e => {
    const [x, y] = getPos(e);
    dragIdx = poly.findIndex(([px, py]) => Math.hypot(px - x, py - y) < 16);
    if (dragIdx !== -1) canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", e => {
    if (dragIdx === -1) return;
    const [x, y] = getPos(e);
    poly[dragIdx] = [Math.max(20, Math.min(660, Math.round(x))), Math.max(20, Math.min(440, Math.round(y)))];
    recompute(true);
  });
  canvas.addEventListener("pointerup", () => { dragIdx = -1; draw(); });
  canvas.addEventListener("pointercancel", () => { dragIdx = -1; draw(); });

  document.getElementById("stepSlider").addEventListener("input", e => {
    stopAnim();
    showSteps = Number(e.target.value);
    draw();
  });
  btnPlayEl.addEventListener("click", () => {
    if (animTimer) { stopAnim(); return; }
    showSteps = 0;
    btnPlayEl.textContent = "Pause";
    btnPlayEl.setAttribute("aria-pressed", "true");
    draw();
    animTimer = setInterval(() => {
      showSteps++;
      document.getElementById("stepSlider").value = String(showSteps);
      draw();
      if (showSteps >= tris.length) { stopAnim(); }
    }, 320);
  });
  document.getElementById("btnAdd").addEventListener("click", () => {
    stopAnim();
    if (poly.length >= 20) return;
    const a = poly[0], b = poly[1];
    poly.splice(1, 0, [Math.round((a[0] + b[0]) / 2), Math.round((a[1] + b[1]) / 2 + 18)]);
    recompute(true);
  });
  document.getElementById("btnReset").addEventListener("click", () => {
    stopAnim();
    poly = PRESETS[presetIdx].pts.map(pt => [...pt]);
    recompute(true);
  });

  recompute(true);
}
