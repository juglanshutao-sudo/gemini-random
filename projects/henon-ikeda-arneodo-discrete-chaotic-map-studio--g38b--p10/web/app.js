const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const sel = document.getElementById("sys");

function render() {
  ctx.fillStyle = "#060a14";
  ctx.fillRect(0, 0, cv.width, cv.height);
  const mode = sel.value;
  if (mode === "henon") {
    let x = 0.1, y = 0.1;
    ctx.fillStyle = "rgba(86, 180, 233, 0.55)";
    for (let i = 0; i < 18000; i++) {
      const nx = 1 - 1.4 * x * x + y;
      const ny = 0.3 * x;
      x = nx; y = ny;
      if (i > 100) ctx.fillRect(cv.width * 0.5 + x * 280, cv.height * 0.5 - y * 680, 1.4, 1.4);
    }
  } else if (mode === "ikeda") {
    let x = 0.1, y = 0.1;
    ctx.fillStyle = "rgba(230, 159, 0, 0.55)";
    for (let i = 0; i < 18000; i++) {
      const t = 0.4 - 6 / (1 + x * x + y * y);
      const nx = 1 + 0.9 * (x * Math.cos(t) - y * Math.sin(t));
      const ny = 0.9 * (x * Math.sin(t) + y * Math.cos(t));
      x = nx; y = ny;
      if (i > 100) ctx.fillRect(cv.width * 0.42 + x * 140, cv.height * 0.55 - y * 140, 1.4, 1.4);
    }
  } else {
    let x = 0.1, y = 0.0, z = 0.0, dt = 0.01;
    ctx.strokeStyle = "#009E73";
    ctx.beginPath();
    for (let i = 0; i < 7000; i++) {
      const dx = y, dy = z, dz = 5.5 * x - 3.5 * y - z - x * x * x;
      x += dt * dx; y += dt * dy; z += dt * dz;
      const px = cv.width * 0.5 + (x * 0.85 + z * 0.25) * 95;
      const py = cv.height * 0.5 - (y * 0.85) * 95;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
  }
}
sel.addEventListener("change", render);
document.getElementById("redraw").addEventListener("click", render);
render();
