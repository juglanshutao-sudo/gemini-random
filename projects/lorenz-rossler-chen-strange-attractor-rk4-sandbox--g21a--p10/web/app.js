// 3D Chaotic Attractors RK4 Phase-Portrait Sandbox — Lorenz, Rossler & Chen with Dual-Orbit Divergence
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;

const CFG = {
  lorenz: { name: "Lorenz", dt: 0.008, scale: 6.4, zOff: 25, color: "#38bdf8", init: [1, 1, 1] },
  rossler: { name: "Rössler", dt: 0.015, scale: 11.2, zOff: 8, color: "#34d399", init: [1, 1, 1] },
  chen: { name: "Chen", dt: 0.0022, scale: 4.6, zOff: 24, color: "#c084fc", init: [-0.1, 0.5, -0.6] }
};

function deriv(s, sys) {
  const [x, y, z] = s;
  if (sys === "lorenz") return [10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z];
  if (sys === "rossler") return [-y - z, x + 0.2 * y, 0.2 + z * (x - 5.7)];
  return [35 * (y - x), -7 * x - x * z + 28 * y, x * y - 3 * z];
}

function rk4(s, dt, sys) {
  const k1 = deriv(s, sys);
  const k2 = deriv([s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]], sys);
  const k3 = deriv([s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]], sys);
  const k4 = deriv([s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]], sys);
  return [0, 1, 2].map(i => s[i] + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}

let activeSys = "lorenz", steps = 4500, twin = true, spin = false;
let yaw = 0.45, pitch = 0.35, dragging = false, lx = 0, ly = 0;
let trajA = [], trajB = [], finalDiv = 0;

function computeTraj() {
  const cfg = CFG[activeSys];
  let a = [...cfg.init], b = [cfg.init[0] + 1e-4, cfg.init[1], cfg.init[2]];
  trajA = [a]; trajB = [b];
  for (let i = 0; i < steps; i++) {
    a = rk4(a, cfg.dt, activeSys);
    b = rk4(b, cfg.dt, activeSys);
    trajA.push(a); trajB.push(b);
  }
  finalDiv = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  if (typeof document !== "undefined") {
    document.getElementById("mSys").textContent = cfg.name;
    document.getElementById("mSteps").textContent = String(steps);
    document.getElementById("mDiv").textContent = finalDiv.toFixed(2);
  }
  draw();
}

function draw() {
  if (!ctx) return;
  const W = 640, H = 460, cfg = CFG[activeSys];
  ctx.fillStyle = "#070a0f";
  ctx.fillRect(0, 0, W, H);
  // Subtle graticule
  ctx.strokeStyle = "rgba(148, 163, 184, 0.08)";
  ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(W / 2, 0); ctx.lineTo(W / 2, H); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();

  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const project = ([x, y, z]) => {
    const zc = z - cfg.zOff;
    const x1 = x * cy - y * sy, y1 = x * sy + y * cy;
    const z2 = zc * cp - y1 * sp;
    return [W / 2 + x1 * cfg.scale, H / 2 - z2 * cfg.scale];
  };

  ctx.strokeStyle = cfg.color;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  trajA.forEach((p, i) => { const [px, py] = project(p); if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py); });
  ctx.stroke();

  if (twin) {
    ctx.strokeStyle = "rgba(245, 158, 11, 0.72)";
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    trajB.forEach((p, i) => { const [px, py] = project(p); if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py); });
    ctx.stroke();
  }
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 640 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  cv.addEventListener("pointerdown", e => { dragging = true; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", e => {
    if (!dragging) return;
    yaw += (e.clientX - lx) * 0.01;
    pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - ly) * 0.01));
    lx = e.clientX; ly = e.clientY;
    draw();
  });
  cv.addEventListener("pointerup", () => { dragging = false; });
  cv.addEventListener("pointercancel", () => { dragging = false; });

  document.querySelectorAll("#sysGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#sysGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    activeSys = btn.dataset.sys;
    computeTraj();
  }));
  document.getElementById("slSteps").addEventListener("input", e => {
    steps = Number(e.target.value);
    document.getElementById("vSteps").textContent = String(steps);
    computeTraj();
  });
  document.getElementById("chkTwin").addEventListener("change", e => { twin = e.target.checked; draw(); });
  let rafId = null;
  function spinStep() {
    if (!spin) { rafId = null; return; }
    if (!dragging) { yaw += 0.006; draw(); }
    rafId = requestAnimationFrame(spinStep);
  }
  document.getElementById("chkSpin").addEventListener("change", e => {
    spin = e.target.checked;
    if (spin && !rafId) rafId = requestAnimationFrame(spinStep);
  });
  document.getElementById("btnReset").addEventListener("click", () => { yaw = 0.45; pitch = 0.35; draw(); });

  window.setSystem = sys => {
    if (CFG[sys]) {
      activeSys = sys;
      document.querySelectorAll("#sysGroup button").forEach(b => b.setAttribute("aria-pressed", b.dataset.sys === sys ? "true" : "false"));
      computeTraj();
    }
  };
  computeTraj();
}
