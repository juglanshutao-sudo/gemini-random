// Electric Field Dipole & Equipotential Studio — Drag Charges + RK2 Streamlines + Live V/|E| Probe
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;

let charges = [{ x: 175, y: 230, q: 1 }, { x: 345, y: 230, q: -1 }];
let showPot = true, showLines = true, dragIdx = -1;

function field(x, y) {
  let ex = 0, ey = 0;
  for (const c of charges) {
    const dx = x - c.x, dy = y - c.y;
    const r2 = dx * dx + dy * dy + 64;
    const inv = c.q / (r2 * Math.sqrt(r2));
    ex += dx * inv; ey += dy * inv;
  }
  return [ex, ey];
}

function potential(x, y) {
  let v = 0;
  for (const c of charges) v += c.q / Math.sqrt((x - c.x) ** 2 + (y - c.y) ** 2 + 64);
  return v;
}

function draw() {
  if (!ctx) return;
  const W = 520, H = 460;
  ctx.fillStyle = "#fcfbf8";
  ctx.fillRect(0, 0, W, H);

  if (showPot) {
    const cell = 6;
    for (let y = 0; y < H; y += cell) {
      for (let x = 0; x < W; x += cell) {
        const v = potential(x + 3, y + 3) * 140;
        const band = Math.abs(((v % 1.0) + 1.0) % 1.0 - 0.5);
        if (band < 0.085) {
          ctx.fillStyle = v > 0 ? "rgba(220, 38, 38, 0.22)" : "rgba(37, 99, 235, 0.22)";
          ctx.fillRect(x, y, cell, cell);
        }
      }
    }
  }

  if (showLines) {
    ctx.strokeStyle = "rgba(30, 41, 59, 0.72)";
    ctx.lineWidth = 1.35;
    for (const c of charges) {
      const dir = c.q > 0 ? 1 : -1;
      for (let a = 0; a < 14; a++) {
        const ang = (a / 14) * Math.PI * 2;
        let x = c.x + Math.cos(ang) * 14, y = c.y + Math.sin(ang) * 14;
        ctx.beginPath(); ctx.moveTo(x, y);
        for (let s = 0; s < 160; s++) {
          const [ex1, ey1] = field(x, y);
          const m1 = Math.hypot(ex1, ey1);
          if (m1 < 1e-9) break;
          const mx = x + dir * 2.5 * ex1 / m1, my = y + dir * 2.5 * ey1 / m1;
          const [ex2, ey2] = field(mx, my);
          const m2 = Math.hypot(ex2, ey2);
          if (m2 < 1e-9) break;
          x += dir * 5 * ex2 / m2; y += dir * 5 * ey2 / m2;
          ctx.lineTo(x, y);
          if (x < 0 || x > W || y < 0 || y > H) break;
          if (charges.some(o => o !== c && Math.hypot(x - o.x, y - o.y) < 13)) break;
        }
        ctx.stroke();
      }
    }
  }

  for (const c of charges) {
    ctx.fillStyle = c.q > 0 ? "#dc2626" : "#2563eb";
    ctx.beginPath(); ctx.arc(c.x, c.y, 13, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2.2; ctx.stroke();
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 15px ui-monospace, monospace";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(c.q > 0 ? "+" : "−", c.x, c.y + 0.5);
  }
  document.getElementById("mCharges").textContent = String(charges.length);
}

function loadPreset(kind) {
  if (kind === "quad") {
    charges = [{ x: 185, y: 155, q: 1 }, { x: 335, y: 155, q: -1 }, { x: 335, y: 305, q: 1 }, { x: 185, y: 305, q: -1 }];
  } else if (kind === "like") {
    charges = [{ x: 175, y: 230, q: 1 }, { x: 345, y: 230, q: 1 }];
  } else {
    charges = [{ x: 175, y: 230, q: 1 }, { x: 345, y: 230, q: -1 }];
  }
  draw();
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 520 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const toCanvas = e => {
    const rect = cv.getBoundingClientRect();
    return [((e.clientX - rect.left) / rect.width) * 520, ((e.clientY - rect.top) / rect.height) * 460];
  };
  cv.addEventListener("pointerdown", e => {
    const [x, y] = toCanvas(e);
    dragIdx = charges.findIndex(c => Math.hypot(c.x - x, c.y - y) < 18);
    if (dragIdx === -1 && charges.length < 12) {
      charges.push({ x: Math.max(16, Math.min(504, x)), y: Math.max(16, Math.min(444, y)), q: Number(document.getElementById("sign").value) });
      dragIdx = charges.length - 1;
    }
    cv.setPointerCapture(e.pointerId);
    draw();
  });
  cv.addEventListener("pointermove", e => {
    const [x, y] = toCanvas(e);
    const v = potential(x, y) * 100;
    const [ex, ey] = field(x, y);
    document.getElementById("mV").textContent = v.toFixed(2);
    document.getElementById("mE").textContent = (Math.hypot(ex, ey) * 10000).toFixed(2);
    if (dragIdx >= 0) {
      charges[dragIdx].x = Math.max(16, Math.min(504, x));
      charges[dragIdx].y = Math.max(16, Math.min(444, y));
      draw();
    }
  });
  cv.addEventListener("pointerup", () => { dragIdx = -1; });
  cv.addEventListener("pointercancel", () => { dragIdx = -1; });

  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPreset(btn.dataset.preset);
  }));
  document.getElementById("chkPot").addEventListener("change", e => { showPot = e.target.checked; draw(); });
  document.getElementById("chkLines").addEventListener("change", e => { showLines = e.target.checked; draw(); });
  document.getElementById("reset").addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", b.dataset.preset === "dipole" ? "true" : "false"));
    loadPreset("dipole");
  });
  draw();
}
