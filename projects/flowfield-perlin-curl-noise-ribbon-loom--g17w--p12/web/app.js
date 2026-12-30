(() => {
  const PALETTES = {
    aurora: ["#38bdf8", "#818cf8", "#34d399", "#c084fc"],
    terracotta: ["#f97316", "#f59e0b", "#ef4444", "#fde68a"],
    ink: ["#f8fafc", "#cbd5e1", "#94a3b8", "#64748b"]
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

  let seed = 1337;
  let noise = makeNoise(seed);
  let particles = [];
  let paused = false;

  function initParticles() {
    const count = Number(ptSlider.value);
    const pal = PALETTES[palSel.value];
    particles = Array.from({ length: count }, (_, i) => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      color: pal[i % pal.length],
      life: 120 + Math.random() * 180
    }));
    ctx.fillStyle = "#070a0f";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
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

  function frame() {
    if (!paused) {
      ctx.fillStyle = "rgba(7,10,15,0.035)";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.lineWidth = 1.15;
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
    requestAnimationFrame(frame);
  }

  scSlider.addEventListener("input", () => { document.getElementById("scVal").textContent = scSlider.value; });
  ptSlider.addEventListener("input", () => { document.getElementById("ptVal").textContent = ptSlider.value; initParticles(); });
  modeSel.addEventListener("change", initParticles);
  palSel.addEventListener("change", initParticles);
  document.getElementById("btnReset").addEventListener("click", () => { seed += 17; noise = makeNoise(seed); initParticles(); });
  document.getElementById("btnPause").addEventListener("click", (e) => { paused = !paused; e.target.textContent = paused ? "Resume" : "Pause"; });

  initParticles();
  requestAnimationFrame(frame);
})();
