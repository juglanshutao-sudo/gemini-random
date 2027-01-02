(function () {
  "use strict";

  const canvas = document.getElementById("eco-canvas");
  const ctx = canvas.getContext("2d");
  const preySl = document.getElementById("prey-sl");
  const predSl = document.getElementById("pred-sl");
  const preyV = document.getElementById("prey-v");
  const predV = document.getElementById("pred-v");
  const tickPill = document.getElementById("tick-pill");
  const mPolar = document.getElementById("m-polar");
  const mEnergy = document.getElementById("m-energy");
  const mCells = document.getElementById("m-cells");
  const btnPlay = document.getElementById("btn-play");

  let eco = null;
  let stepCount = 0;
  let seed = 42;
  let rafId = null;

  function initEco() {
    const nPrey = parseInt(preySl.value, 10);
    const nPred = parseInt(predSl.value, 10);
    preyV.textContent = String(nPrey);
    predV.textContent = String(nPred);
    eco = new BoidsEngine.Ecosystem(canvas.width, canvas.height, nPrey, nPred, seed);
    stepCount = 0;
    // Advance 12 frames so initial snapshot already shows organic schooling
    for (let i = 0; i < 12; i++) { eco.step(); stepCount++; }
    draw();
  }

  function draw() {
    ctx.fillStyle = "#05131B";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Subtle spatial-hash grid
    ctx.strokeStyle = "rgba(34, 211, 238, 0.08)";
    ctx.lineWidth = 1;
    for (let x = 0; x < canvas.width; x += eco.cellSize) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, canvas.height); ctx.stroke();
    }
    for (let y = 0; y < canvas.height; y += eco.cellSize) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(canvas.width, y); ctx.stroke();
    }

    // Draw prey boids + compute polarization
    let sx = 0, sy = 0;
    ctx.fillStyle = "#22D3EE";
    for (const b of eco.prey) {
      const ang = Math.atan2(b.vy, b.vx);
      sx += Math.cos(ang); sy += Math.sin(ang);
      ctx.save();
      ctx.translate(b.x, b.y);
      ctx.rotate(ang);
      ctx.beginPath();
      ctx.moveTo(7, 0);
      ctx.lineTo(-5, 3.5);
      ctx.lineTo(-3, 0);
      ctx.lineTo(-5, -3.5);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // Draw predators
    let eSum = 0;
    for (const p of eco.predators) {
      eSum += p.energy;
      const ang = Math.atan2(p.vy, p.vx);
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(ang);
      ctx.fillStyle = "#FB7185";
      ctx.beginPath();
      ctx.moveTo(11, 0);
      ctx.lineTo(-7, 5.5);
      ctx.lineTo(-4, 0);
      ctx.lineTo(-7, -5.5);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    const polar = eco.prey.length ? Math.hypot(sx, sy) / eco.prey.length : 0;
    const avgE = eco.predators.length ? eSum / eco.predators.length : 0;
    mPolar.textContent = polar.toFixed(2);
    mEnergy.textContent = avgE.toFixed(1);
    mCells.textContent = `${eco.cols} × ${eco.rows}`;
    tickPill.textContent = `Step ${stepCount} · ${rafId ? "Running" : "Paused"}`;
  }

  function stopAnim() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
      btnPlay.textContent = "Play";
      draw();
    }
  }

  function loop() {
    eco.step();
    stepCount++;
    draw();
    rafId = requestAnimationFrame(loop);
  }

  btnPlay.addEventListener("click", () => {
    if (rafId !== null) stopAnim();
    else {
      btnPlay.textContent = "Pause";
      rafId = requestAnimationFrame(loop);
    }
  });

  document.getElementById("btn-step").addEventListener("click", () => {
    stopAnim();
    for (let i = 0; i < 10; i++) { eco.step(); stepCount++; }
    draw();
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    stopAnim();
    seed = (seed * 1664525 + 1013904223) >>> 0;
    initEco();
  });

  preySl.addEventListener("input", () => { stopAnim(); initEco(); });
  predSl.addEventListener("input", () => { stopAnim(); initEco(); });

  initEco();
})();
