(() => {
  const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
  const gEl = document.getElementById("gen"), gVal = document.getElementById("gval");
  const PHI = (1 + Math.sqrt(5)) / 2;
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
  const sc = (a, s) => [a[0] * s, a[1] * s];

  function build(gens) {
    let tris = [];
    const r = 240;
    for (let i = 0; i < 10; i++) {
      let b = [r * Math.cos((2 * i - 1) * Math.PI / 10), r * Math.sin((2 * i - 1) * Math.PI / 10)];
      let c = [r * Math.cos((2 * i + 1) * Math.PI / 10), r * Math.sin((2 * i + 1) * Math.PI / 10)];
      if (i % 2 === 0) [b, c] = [c, b];
      tris.push([0, [0, 0], b, c]);
    }
    for (let g = 0; g < gens; g++) {
      const nxt = [];
      for (const [col, a, b, c] of tris) {
        if (col === 0) {
          const p = add(a, sc(sub(b, a), 1 / PHI));
          nxt.push([0, c, p, b], [1, p, c, a]);
        } else {
          const q = add(b, sc(sub(a, b), 1 / PHI));
          const rr = add(b, sc(sub(c, b), 1 / PHI));
          nxt.push([1, rr, c, a], [1, q, rr, b], [0, rr, q, a]);
        }
      }
      tris = nxt;
    }
    return tris;
  }

  function draw() {
    const gens = parseInt(gEl.value, 10);
    gVal.textContent = String(gens);
    ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cv.width, cv.height);
    const ox = cv.width / 2, oy = cv.height / 2;
    for (const [col, a, b, c] of build(gens)) {
      ctx.beginPath();
      ctx.moveTo(a[0] + ox, a[1] + oy); ctx.lineTo(b[0] + ox, b[1] + oy); ctx.lineTo(c[0] + ox, c[1] + oy);
      ctx.closePath();
      ctx.fillStyle = col === 0 ? "#38bdf8" : "#f472b6";
      ctx.fill(); ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 0.6; ctx.stroke();
    }
  }
  gEl.addEventListener("input", draw);
  draw();
})();
