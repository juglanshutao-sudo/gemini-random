(function () {
  "use strict";

  const canvas = document.getElementById("gasket-canvas");
  const ctx = canvas.getContext("2d");
  const maxkSlider = document.getElementById("maxk-slider");
  const maxkVal = document.getElementById("maxk-val");
  const chkLabels = document.getElementById("chk-labels");
  const quadPill = document.getElementById("quad-pill");
  const mCount = document.getElementById("m-count");
  const mMaxk = document.getElementById("m-maxk");

  // Complex arithmetic helpers
  const cAdd = (a, b) => [a[0] + b[0], a[1] + b[1]];
  const cSub = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const cMul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
  const cScale = (a, s) => [a[0] * s, a[1] * s];
  const cSqrt = (a) => {
    const r = Math.hypot(a[0], a[1]);
    const th = Math.atan2(a[1], a[0]) / 2;
    const sr = Math.sqrt(r);
    return [sr * Math.cos(th), sr * Math.sin(th)];
  };

  function makeSeed(k0, k1, k2) {
    // Outer circle k0 < 0 centered at (0,0) with radius R = -1/k0
    const r0 = -1 / k0;
    const r1 = 1 / k1;
    const r2 = 1 / k2;
    // Place c1 on negative real axis internally tangent to c0
    const c0 = { k: k0, z: [0, 0] };
    const c1 = { k: k1, z: [-(r0 - r1), 0] };
    // Place c2 tangent to c0 (dist = r0 - r2) and c1 (dist = r1 + r2)
    const d01 = r0 - r1;
    const d02 = r0 - r2;
    const d12 = r1 + r2;
    const x2 = (d12 * d12 - d02 * d02 - d01 * d01) / (2 * d01);
    const y2 = Math.sqrt(Math.max(0, d02 * d02 - x2 * x2));
    const c2 = { k: k2, z: [x2, y2] };

    // Solve Complex Descartes for 4th circle
    const k3 = k0 + k1 + k2 + 2 * Math.sqrt(k0 * k1 + k1 * k2 + k2 * k0);
    const kz0 = cScale(c0.z, k0), kz1 = cScale(c1.z, k1), kz2 = cScale(c2.z, k2);
    const sumKz = cAdd(cAdd(kz0, kz1), kz2);
    const sqTerm = cScale(cSqrt(cAdd(cAdd(cMul(kz0, kz1), cMul(kz1, kz2)), cMul(kz2, kz0))), 2);
    const z3a = cScale(cAdd(sumKz, sqTerm), 1 / k3);
    const z3b = cScale(cSub(sumKz, sqTerm), 1 / k3);
    // Pick the solution whose distance to c1 matches r1 + 1/k3
    const target = r1 + 1 / k3;
    const errA = Math.abs(Math.hypot(z3a[0] - c1.z[0], z3a[1] - c1.z[1]) - target);
    const errB = Math.abs(Math.hypot(z3b[0] - c1.z[0], z3b[1] - c1.z[1]) - target);
    const c3 = { k: k3, z: errA < errB ? z3a : z3b };
    return [c0, c1, c2, c3];
  }

  const SEEDS = [
    { label: "(-1, 2, 2, 3)", init: [-1, 2, 2] },
    { label: "(-6, 11, 14, 23)", init: [-6, 11, 14] },
    { label: "(-2, 3, 6, 7)", init: [-2, 3, 6] }
  ];
  let seedIdx = 0;

  function generateGasket(seedArr, maxK) {
    const [c0, c1, c2, c3] = makeSeed(seedArr[0], seedArr[1], seedArr[2]);
    const circles = [c0, c1, c2, c3];
    const seen = new Set();
    const keyOf = (c) => `${Math.round(c.k)}:${Math.round(c.z[0] * 1000)}:${Math.round(c.z[1] * 1000)}`;
    circles.forEach(c => seen.add(keyOf(c)));

    const queue = [[c0, c1, c2, c3]];
    while (queue.length && circles.length < 1800) {
      const quad = queue.shift();
      for (let i = 0; i < 4; i++) {
        const old = quad[i];
        const others = quad.filter((_, idx) => idx !== i);
        const nk = 2 * (others[0].k + others[1].k + others[2].k) - old.k;
        if (nk <= 0 || nk > maxK) continue;
        const nkz = cSub(
          cScale(
            cAdd(cAdd(cScale(others[0].z, others[0].k), cScale(others[1].z, others[1].k)), cScale(others[2].z, others[2].k)),
            2
          ),
          cScale(old.z, old.k)
        );
        const nc = { k: nk, z: cScale(nkz, 1 / nk) };
        const key = keyOf(nc);
        if (!seen.has(key)) {
          seen.add(key);
          circles.push(nc);
          queue.push([others[0], others[1], others[2], nc]);
        }
      }
    }
    return circles;
  }

  function render() {
    const s = SEEDS[seedIdx];
    const maxK = parseInt(maxkSlider.value, 10);
    maxkVal.textContent = String(maxK);
    quadPill.textContent = `Seed ${s.label}`;

    const circles = generateGasket(s.init, maxK);
    const outerR = -1 / circles[0].k;

    const W = canvas.width, H = canvas.height;
    const cx = W / 2, cy = H / 2;
    const scale = (W * 0.46) / outerR;

    ctx.fillStyle = "#FFFDF9";
    ctx.fillRect(0, 0, W, H);

    let peakK = 0;
    const showLbl = chkLabels.checked;

    for (let i = 0; i < circles.length; i++) {
      const c = circles[i];
      if (c.k > peakK) peakK = c.k;
      const r = Math.abs(1 / c.k) * scale;
      const px = cx + c.z[0] * scale;
      const py = cy - c.z[1] * scale;

      ctx.beginPath();
      ctx.arc(px, py, r, 0, Math.PI * 2);
      if (i === 0) {
        ctx.fillStyle = "#F5EFE2";
        ctx.fill();
        ctx.strokeStyle = "#1B3B6F";
        ctx.lineWidth = 2.4;
      } else {
        ctx.fillStyle = i % 2 === 0 ? "rgba(27, 59, 111, 0.05)" : "rgba(138, 90, 18, 0.05)";
        ctx.fill();
        ctx.strokeStyle = c.k < 30 ? "#1B3B6F" : "#4E6A94";
        ctx.lineWidth = c.k < 25 ? 1.5 : 0.9;
      }
      ctx.stroke();

      if (showLbl && i > 0 && r >= 14) {
        ctx.fillStyle = "#1B2432";
        ctx.font = `600 ${Math.min(18, Math.max(9, Math.floor(r * 0.52)))}px Georgia, serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(String(Math.round(c.k)), px, py);
      }
    }

    mCount.textContent = String(circles.length);
    mMaxk.textContent = String(Math.round(peakK));
  }

  document.querySelectorAll(".q-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".q-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      seedIdx = parseInt(btn.dataset.seed, 10);
      render();
    });
  });

  maxkSlider.addEventListener("input", render);
  chkLabels.addEventListener("change", render);

  render();
})();
