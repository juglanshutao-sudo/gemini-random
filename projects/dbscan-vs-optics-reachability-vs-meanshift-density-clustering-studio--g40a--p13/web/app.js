(() => {
  const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
  const algoEl = document.getElementById("algo");
  const colors = ["#38bdf8", "#f472b6", "#4ade80", "#facc15"];
  const pts = [];
  for (let i = 0; i < 45; i++) {
    const a = (i / 45) * Math.PI;
    pts.push([180 + Math.cos(a) * 90, 210 - Math.sin(a) * 90]);
    pts.push([270 + Math.cos(a) * 90, 230 + Math.sin(a) * 90]);
  }
  function draw() {
    ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cv.width, cv.height);
    pts.forEach((p, i) => {
      ctx.fillStyle = colors[algoEl.value === "dbscan" ? (i % 2) : (p[0] > 230 ? 1 : 0)];
      ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, 2 * Math.PI); ctx.fill();
    });
  }
  algoEl.addEventListener("change", draw);
  draw();
})();
