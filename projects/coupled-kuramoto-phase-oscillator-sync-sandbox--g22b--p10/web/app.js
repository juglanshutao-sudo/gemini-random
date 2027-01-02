const TWO_PI = Math.PI * 2;
const posMod = (x, m) => ((x % m) + m) % m;

function rhs(th, omega, K) {
  const n = th.length;
  return th.map((ti, i) => {
    let s = 0;
    for (let j = 0; j < n; j++) s += Math.sin(th[j] - ti);
    return omega[i] + (K / n) * s;
  });
}

function rk4Step(th, omega, K, dt) {
  const k1 = rhs(th, omega, K);
  const k2 = rhs(th.map((v, i) => v + 0.5 * dt * k1[i]), omega, K);
  const k3 = rhs(th.map((v, i) => v + 0.5 * dt * k2[i]), omega, K);
  const k4 = rhs(th.map((v, i) => v + dt * k3[i]), omega, K);
  return th.map((v, i) => posMod(v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]), TWO_PI));
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d");
    const n = 36;
    const dt = 0.05;
    let K = 2.5;
    let running = true;

    const kSlider = document.getElementById("kSlider");
    const kLabelVal = document.getElementById("kLabelVal");
    const readR = document.getElementById("readR");
    const readPsi = document.getElementById("readPsi");
    const readK = document.getElementById("readK");
    const meterR = document.getElementById("meterR");
    const toggleBtn = document.getElementById("toggleBtn");
    const resetBtn = document.getElementById("resetBtn");

    const omega = Array.from({ length: n }, (_, i) => ((i % 7) - 3) * 0.18);
    let theta = Array.from({ length: n }, (_, i) => (i / n) * TWO_PI);

    function resetPhases() {
      theta = Array.from({ length: n }, (_, i) => (i / n) * TWO_PI);
      renderFrame();
    }

    function drawReticle(cx, cy, rad) {
      ctx.strokeStyle = "#202D4C";
      ctx.lineWidth = 1;

      // Crosshair axes
      ctx.beginPath();
      ctx.moveTo(cx - rad - 26, cy);
      ctx.lineTo(cx + rad + 26, cy);
      ctx.moveTo(cx, cy - rad - 26);
      ctx.lineTo(cx, cy + rad + 26);
      ctx.stroke();

      // Inner half-coherence dashed ring (r = 0.5)
      ctx.save();
      ctx.setLineDash([4, 6]);
      ctx.strokeStyle = "#28375A";
      ctx.beginPath();
      ctx.arc(cx, cy, rad * 0.5, 0, TWO_PI);
      ctx.stroke();
      ctx.restore();

      // Outer unit phase circle
      ctx.strokeStyle = "#3A4E7A";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(cx, cy, rad, 0, TWO_PI);
      ctx.stroke();

      // 30-degree minor ticks
      ctx.strokeStyle = "#3A4E7A";
      ctx.lineWidth = 1;
      for (let deg = 0; deg < 360; deg += 30) {
        const ang = (deg * Math.PI) / 180;
        const inner = deg % 90 === 0 ? rad - 8 : rad - 4;
        const outer = deg % 90 === 0 ? rad + 8 : rad + 4;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ang) * inner, cy + Math.sin(ang) * inner);
        ctx.lineTo(cx + Math.cos(ang) * outer, cy + Math.sin(ang) * outer);
        ctx.stroke();
      }

      // Cardinal degree labels
      ctx.fillStyle = "#9AA8C7";
      ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("0°", cx + rad + 28, cy);
      ctx.fillText("90°", cx, cy + rad + 24);
      ctx.fillText("180°", cx - rad - 30, cy);
      ctx.fillText("270°", cx, cy - rad - 24);
    }

    function renderFrame() {
      ctx.clearRect(0, 0, cv.width, cv.height);
      const cx = cv.width / 2;
      const cy = cv.height / 2;
      const rad = 172;

      drawReticle(cx, cy, rad);

      let sx = 0;
      let sy = 0;
      for (const th of theta) {
        const cosT = Math.cos(th);
        const sinT = Math.sin(th);
        sx += cosT;
        sy += sinT;
        const x = cx + cosT * rad;
        const y = cy + sinT * rad;

        // Subtle firefly phase marker (flat ring + bright core, no heavy blur glow)
        ctx.fillStyle = "rgba(212, 242, 89, 0.22)";
        ctx.beginPath();
        ctx.arc(x, y, 8, 0, TWO_PI);
        ctx.fill();

        ctx.fillStyle = "#D4F259";
        ctx.beginPath();
        ctx.arc(x, y, 4.5, 0, TWO_PI);
        ctx.fill();
      }

      const mx = sx / n;
      const my = sy / n;
      const r = Math.hypot(mx, my);
      const psiDeg = Math.round(posMod((Math.atan2(my, mx) * 180) / Math.PI, 360));
      const tipX = cx + mx * rad;
      const tipY = cy + my * rad;

      // Order parameter vector
      ctx.strokeStyle = "#F97316";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(tipX, tipY);
      ctx.stroke();

      ctx.fillStyle = "#F97316";
      ctx.beginPath();
      ctx.arc(tipX, tipY, 5.5, 0, TWO_PI);
      ctx.fill();

      ctx.fillStyle = "#E8EEF8";
      ctx.beginPath();
      ctx.arc(cx, cy, 3, 0, TWO_PI);
      ctx.fill();

      if (readR) readR.textContent = r.toFixed(3);
      if (readPsi) readPsi.textContent = `${psiDeg}°`;
      if (readK) readK.textContent = K.toFixed(2);
      if (meterR) meterR.style.width = `${Math.min(100, Math.max(0, r * 100)).toFixed(1)}%`;
    }

    function draw() {
      if (running) {
        theta = rk4Step(theta, omega, K, dt);
      }
      renderFrame();
      requestAnimationFrame(draw);
    }

    if (kSlider) {
      kSlider.addEventListener("input", () => {
        K = Number(kSlider.value);
        if (kLabelVal) kLabelVal.textContent = K.toFixed(2);
        if (readK) readK.textContent = K.toFixed(2);
      });
    }

    if (toggleBtn) {
      toggleBtn.addEventListener("click", () => {
        running = !running;
        toggleBtn.textContent = running ? "Pause" : "Resume";
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", resetPhases);
    }

    document.addEventListener("keydown", (e) => {
      if (e.target.tagName === "INPUT") return;
      if (e.code === "Space") {
        e.preventDefault();
        running = !running;
        if (toggleBtn) toggleBtn.textContent = running ? "Pause" : "Resume";
      } else if (e.key === "r" || e.key === "R") {
        resetPhases();
      }
    });

    requestAnimationFrame(draw);
  }
}
