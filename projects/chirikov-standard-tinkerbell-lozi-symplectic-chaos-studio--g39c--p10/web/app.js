(function () {
  "use strict";

  const cv = document.getElementById("sym-cv");
  const ctx = cv.getContext("2d");
  const kSl = document.getElementById("k-sl");
  const kV = document.getElementById("k-v");
  const kamPill = document.getElementById("kam-pill");
  const atlasNote = document.getElementById("atlas-note");

  let curMap = "chirikov";
  const TWO_PI = Math.PI * 2;

  function render() {
    const K = parseFloat(kSl.value);
    kV.textContent = K.toFixed(2);
    const W = cv.width, H = cv.height;
    ctx.fillStyle = "#050810";
    ctx.fillRect(0, 0, W, H);

    if (curMap === "chirikov") {
      const regime = K < 0.95 ? "Bounded KAM Tori" : (K <= 1.05 ? "Critical KAM Breakup" : "Global Stochastic Sea");
      kamPill.textContent = `Chirikov K = ${K.toFixed(2)} · ${regime}`;
      atlasNote.textContent = "p_{n+1} = (p_n + K·sin(θ_n)) mod 2π, θ_{n+1} = (θ_n + p_{n+1}) mod 2π · Greene threshold K_c ≈ 0.9716.";

      const orbits = 28, iters = 340;
      for (let o = 0; o < orbits; o++) {
        let th = ((o * 0.6180339) % 1) * TWO_PI;
        let p = ((o + 0.5) / orbits) * TWO_PI;
        const hue = 195 + (o / orbits) * 165;
        ctx.fillStyle = `hsla(${hue % 360}, 85%, 64%, 0.85)`;
        for (let i = 0; i < iters; i++) {
          p = (p + K * Math.sin(th)) % TWO_PI;
          if (p < 0) p += TWO_PI;
          th = (th + p) % TWO_PI;
          if (th < 0) th += TWO_PI;
          ctx.fillRect((th / TWO_PI) * W, (1 - p / TWO_PI) * H, 1.5, 1.5);
        }
      }
    } else if (curMap === "tinkerbell") {
      kamPill.textContent = "Tinkerbell Strange Attractor";
      atlasNote.textContent = "x_{n+1} = x² − y² + 0.9x − 0.6013y, y_{n+1} = 2xy + 2x + 0.5y (25,000 iterates).";
      let x = -0.72, y = -0.64;
      ctx.fillStyle = "rgba(56, 189, 248, 0.72)";
      for (let i = 0; i < 25000; i++) {
        const nx = x * x - y * y + 0.9 * x - 0.6013 * y;
        const ny = 2 * x * y + 2.0 * x + 0.5 * y;
        x = nx; y = ny;
        if (i > 100) {
          const sx = ((x + 1.4) / 2.2) * W;
          const sy = (1 - (y + 1.7) / 2.5) * H;
          ctx.fillRect(sx, sy, 1.3, 1.3);
        }
      }
    } else {
      kamPill.textContent = "Lozi Piecewise-Linear Attractor";
      atlasNote.textContent = "x_{n+1} = 1 − 1.7|x_n| + y_n, y_{n+1} = 0.5·x_n (20,000 iterates).";
      let x = 0.1, y = 0.1;
      ctx.fillStyle = "rgba(251, 191, 36, 0.78)";
      for (let i = 0; i < 20000; i++) {
        const nx = 1 - 1.7 * Math.abs(x) + y;
        const ny = 0.5 * x;
        x = nx; y = ny;
        if (i > 100) {
          const sx = ((x + 1.6) / 3.0) * W;
          const sy = (1 - (y + 0.9) / 1.8) * H;
          ctx.fillRect(sx, sy, 1.3, 1.3);
        }
      }
    }
  }

  document.querySelectorAll(".m-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".m-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      curMap = btn.dataset.map;
      render();
    });
  });

  kSl.addEventListener("input", render);
  render();
})();
