(function () {
  "use strict";

  const cv = document.getElementById("cas-cv");
  const ctx = cv.getContext("2d");
  const ratioSl = document.getElementById("ratio-sl");
  const ratioV = document.getElementById("ratio-v");
  const topoBadge = document.getElementById("topo-badge");
  const mB2 = document.getElementById("m-b2");
  const mComp = document.getElementById("m-comp");

  function drawContour(a, b, stroke, lw) {
    // Marching squares on implicit f(x,y) = ((x-a)^2+y^2)((x+a)^2+y^2) - b^4
    const W = cv.width, H = cv.height;
    const scale = 155;
    const cx = W / 2, cy = H / 2;
    const b4 = Math.pow(b, 4);
    const f = (x, y) => ((x - a) * (x - a) + y * y) * ((x + a) * (x + a) + y * y) - b4;

    const nx = 140, ny = 84;
    const dx = W / nx, dy = H / ny;
    ctx.strokeStyle = stroke;
    ctx.lineWidth = lw;
    ctx.beginPath();

    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const x0 = (i * dx - cx) / scale, y0 = (cy - j * dy) / scale;
        const x1 = ((i + 1) * dx - cx) / scale, y1 = (cy - (j + 1) * dy) / scale;
        const v00 = f(x0, y0), v10 = f(x1, y0), v11 = f(x1, y1), v01 = f(x0, y1);
        const pts = [];
        const interp = (va, vb, ax, ay, bx, by) => {
          if ((va <= 0 && vb > 0) || (va > 0 && vb <= 0)) {
            const t = va / (va - vb);
            pts.push([ax + t * (bx - ax), ay + t * (by - ay)]);
          }
        };
        const px0 = i * dx, py0 = j * dy, px1 = (i + 1) * dx, py1 = (j + 1) * dy;
        interp(v00, v10, px0, py0, px1, py0);
        interp(v10, v11, px1, py0, px1, py1);
        interp(v11, v01, px1, py1, px0, py1);
        interp(v01, v00, px0, py1, px0, py0);
        if (pts.length >= 2) {
          ctx.moveTo(pts[0][0], pts[0][1]);
          ctx.lineTo(pts[1][0], pts[1][1]);
        }
        if (pts.length === 4) {
          ctx.moveTo(pts[2][0], pts[2][1]);
          ctx.lineTo(pts[3][0], pts[3][1]);
        }
      }
    }
    ctx.stroke();
  }

  function render() {
    const a = 1.0;
    const b = parseFloat(ratioSl.value);
    ratioV.textContent = b.toFixed(2);
    mB2.textContent = (b * b).toFixed(2);

    if (b < 0.995) {
      topoBadge.textContent = "Disconnected Twin Ovals (b < a)";
      mComp.textContent = "2 Disjoint Loops";
    } else if (b <= 1.005) {
      topoBadge.textContent = "Bernoulli Lemniscate (b = a)";
      mComp.textContent = "1 (Figure-8 Saddle)";
    } else if (b < Math.SQRT2) {
      topoBadge.textContent = "Concave Peanut Oval (a < b < √2·a)";
      mComp.textContent = "1 Concave Loop";
    } else {
      topoBadge.textContent = "Convex Cassini Oval (b ≥ √2·a)";
      mComp.textContent = "1 Convex Loop";
    }

    const W = cv.width, H = cv.height;
    const cx = W / 2, cy = H / 2, scale = 155;
    ctx.fillStyle = "#FCF9F1";
    ctx.fillRect(0, 0, W, H);

    // Axes
    ctx.strokeStyle = "#CBD5E1";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(0, cy); ctx.lineTo(W, cy);
    ctx.moveTo(cx, 0); ctx.lineTo(cx, H);
    ctx.stroke();

    // Background family contours
    [0.75, 1.0, 1.25, 1.55].forEach(bk => drawContour(a, bk, "rgba(51, 65, 85, 0.22)", 1.0));
    // Active burgundy curve
    drawContour(a, b, "#881337", 3.0);

    // Foci at (-a, 0) and (+a, 0)
    [-a, a].forEach((fx, idx) => {
      const px = cx + fx * scale;
      ctx.fillStyle = "#8A5A12";
      ctx.beginPath();
      ctx.arc(px, cy, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#1F1A17";
      ctx.font = "700 12px Georgia, serif";
      ctx.fillText(idx === 0 ? "F₁ (−a, 0)" : "F₂ (+a, 0)", px - 28, cy + 20);
    });
  }

  document.querySelectorAll(".p-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".p-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      ratioSl.value = btn.dataset.e;
      render();
    });
  });
  ratioSl.addEventListener("input", render);
  render();
})();
