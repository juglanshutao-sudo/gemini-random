(() => {
  const PALETTES = {
    aurora: ["#1E3A5F", "#0F766E", "#2C5282", "#C2410C"],
    terracotta: ["#C2410C", "#B45309", "#9A3412", "#D97706"],
    ink: ["#1C1917", "#44403C", "#57534E", "#78716C"]
  };

  function makeNoise(seed) {
    let s = seed >>> 0;
    const rand = () => {
      s = (1664525 * s + 1013904223) >>> 0;
      return s / 4294967296;
    };
    const p = new Uint8Array(512);
    const base = Array.from({ length: 256 }, (_, i) => i);
    for (let i = 255; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1));
      [base[i], base[j]] = [base[j], base[i]];
    }
    for (let i = 0; i < 512; i++) p[i] = base[i & 255];
    const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    const grad = (h, x, y) => {
      const a = (h / 256) * Math.PI * 2;
      return Math.cos(a) * x + Math.sin(a) * y;
    };
    return function noise(x, y) {
      const xi = Math.floor(x) & 255;
      const yi = Math.floor(y) & 255;
      const xf = x - Math.floor(x);
      const yf = y - Math.floor(y);
      const u = fade(xf);
      const v = fade(yf);
      const aa = p[p[xi] + yi];
      const ab = p[p[xi] + yi + 1];
      const ba = p[p[xi + 1] + yi];
      const bb = p[p[xi + 1] + yi + 1];
      const x1 = grad(aa, xf, yf) + u * (grad(ba, xf - 1, yf) - grad(aa, xf, yf));
      const x2 = grad(ab, xf, yf - 1) + u * (grad(bb, xf - 1, yf - 1) - grad(ab, xf, yf - 1));
      return x1 + v * (x2 - x1);
    };
  }

  if (typeof document === "undefined") return;
  const canvas = document.getElementById("loom");
  const ctx = canvas.getContext("2d");
  const modeSel = document.getElementById("modeSel");
  const palSel = document.getElementById("palSel");
  const scSlider = document.getElementById("scSlider");
  const ptSlider = document.getElementById("ptSlider");
  const pauseBtn = document.getElementById("btnPause");
  const statusEl = document.getElementById("loomStatus");

  const prefersReduced = typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let seed = 1337;
  let noise = makeNoise(seed);
  let particles = [];
  let paused = Boolean(prefersReduced);
  let rafId = null;

  function updateStatus() {
    if (statusEl) {
      statusEl.textContent = paused ? "Loom paused" : "Weaving active";
    }
    if (pauseBtn) {
      pauseBtn.textContent = paused ? "Resume" : "Pause";
    }
  }

  function initParticles() {
    const count = Number(ptSlider.value);
    const pal = PALETTES[palSel.value] || PALETTES.aurora;
    particles = Array.from({ length: count }, (_, i) => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      color: pal[i % pal.length],
      life: 120 + Math.random() * 180
    }));
    ctx.fillStyle = "#FAF8F2";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    if (prefersReduced) {
      for (let step = 0; step < 36; step++) {
        stepParticles(0.0);
      }
    }
  }

  function vel(x, y) {
    const sc = Number(scSlider.value);
    if (modeSel.value === "curl") {
      const eps = 0.01;
      const ddy = (noise(x * sc, y * sc + eps) - noise(x * sc, y * sc - eps)) / (2 * eps);
      const ddx = (noise(x * sc + eps, y * sc) - noise(x * sc - eps, y * sc)) / (2 * eps);
      return [ddy * 2.4, -ddx * 2.4];
    }
    const ang = noise(x * sc, y * sc) * Math.PI * 4;
    return [Math.cos(ang) * 1.8, Math.sin(ang) * 1.8];
  }

  function stepParticles(fadeAlpha) {
    if (fadeAlpha > 0) {
      ctx.fillStyle = `rgba(250, 248, 242, ${fadeAlpha})`;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
    ctx.lineWidth = 1.25;
    for (const p of particles) {
      const [vx, vy] = vel(p.x, p.y);
      const nx = p.x + vx;
      const ny = p.y + vy;
      ctx.strokeStyle = p.color;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(nx, ny);
      ctx.stroke();
      p.x = nx;
      p.y = ny;
      p.life -= 1;
      if (p.life <= 0 || p.x < 0 || p.x > canvas.width || p.y < 0 || p.y > canvas.height) {
        p.x = Math.random() * canvas.width;
        p.y = Math.random() * canvas.height;
        p.life = 120 + Math.random() * 180;
      }
    }
  }

  function stopLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function startLoop() {
    stopLoop();
    const tick = () => {
      if (!paused) {
        stepParticles(0.032);
      }
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
  }

  scSlider.addEventListener("input", () => {
    document.getElementById("scVal").textContent = scSlider.value;
    if (prefersReduced) initParticles();
  });
  ptSlider.addEventListener("input", () => {
    document.getElementById("ptVal").textContent = ptSlider.value;
    initParticles();
  });
  modeSel.addEventListener("change", initParticles);
  palSel.addEventListener("change", initParticles);
  document.getElementById("btnReset").addEventListener("click", () => {
    seed += 17;
    noise = makeNoise(seed);
    initParticles();
  });
  pauseBtn.addEventListener("click", () => {
    paused = !paused;
    updateStatus();
    if (!paused && rafId === null) startLoop();
  });
  window.addEventListener("beforeunload", stopLoop);

  updateStatus();
  initParticles();
  if (!prefersReduced) {
    startLoop();
  }
})();
