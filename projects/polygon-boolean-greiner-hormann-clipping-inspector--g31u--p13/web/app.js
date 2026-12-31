const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const polyA = [[120, 90], [340, 110], [310, 300], [100, 270]];
let polyB = [[220, 140], [450, 120], [430, 320], [210, 310]];
let dragging = false, last = null;

function polyArea(pts) {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return 0.5 * Math.abs(a);
}

function pointInPoly(pt, poly) {
  const [x, y] = pt;
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function segIx(a1, a2, b1, b2) {
  const dx1 = a2[0] - a1[0], dy1 = a2[1] - a1[1];
  const dx2 = b2[0] - b1[0], dy2 = b2[1] - b1[1];
  const d = dx1 * dy2 - dy1 * dx2;
  if (Math.abs(d) < 1e-9) return null;
  const t = ((b1[0] - a1[0]) * dy2 - (b1[1] - a1[1]) * dx2) / d;
  const u = ((b1[0] - a1[0]) * dy1 - (b1[1] - a1[1]) * dx1) / d;
  if (t > 1e-7 && t < 1 - 1e-7 && u > 1e-7 && u < 1 - 1e-7) return [a1[0] + t * dx1, a1[1] + t * dy1, t, u];
  return null;
}

function clipGH(subj, clip, op) {
  const mk = (pts) => {
    const vs = pts.map(([x, y]) => ({ x, y, ix: false, entry: false, alpha: 0, nb: null, next: null, prev: null, vis: false }));
    for (let i = 0; i < vs.length; i++) { vs[i].next = vs[(i + 1) % vs.length]; vs[i].prev = vs[(i - 1 + vs.length) % vs.length]; }
    return vs;
  };
  const ins = (s, e, n) => {
    let c = s;
    while (c.next !== e && c.next && c.next.ix && c.next.alpha < n.alpha) c = c.next;
    const nxt = c.next; c.next = n; n.prev = c; n.next = nxt; if (nxt) nxt.prev = n;
  };
  const cp = clip.map(([x, y], i) => [x + 1e-4 * (i + 1), y - 1.3e-4 * (i + 1)]);
  const sv = mk(subj), cv2 = mk(cp);
  let hasIx = false;
  for (let i = 0; i < sv.length; i++) {
    const a1 = sv[i], a2 = sv[(i + 1) % sv.length];
    for (let j = 0; j < cv2.length; j++) {
      const b1 = cv2[j], b2 = cv2[(j + 1) % cv2.length];
      const r = segIx([a1.x, a1.y], [a2.x, a2.y], [b1.x, b1.y], [b2.x, b2.y]);
      if (r) {
        hasIx = true;
        const i1 = { x: r[0], y: r[1], ix: true, entry: false, alpha: r[2], nb: null, next: null, prev: null, vis: false };
        const i2 = { x: r[0], y: r[1], ix: true, entry: false, alpha: r[3], nb: null, next: null, prev: null, vis: false };
        i1.nb = i2; i2.nb = i1;
        ins(a1, a2, i1); ins(b1, b2, i2);
      }
    }
  }
  if (!hasIx) {
    const sIn = pointInPoly(subj[0], cp), cIn = pointInPoly(cp[0], subj);
    if (op === "intersection") return sIn ? [subj] : (cIn ? [clip] : []);
    if (op === "union") return sIn ? [clip] : (cIn ? [subj] : [subj, clip]);
    return sIn ? [] : [subj];
  }
  const mark = (head, other, inv) => {
    let st = pointInPoly([head.x, head.y], other);
    if (inv) st = !st;
    let c = head;
    do { if (c.ix) { c.entry = !st; st = !st; } c = c.next; } while (c !== head);
  };
  mark(sv[0], cp, op === "union");
  mark(cv2[0], subj, op === "union" || op === "difference");
  const out = [];
  let c = sv[0];
  do {
    if (c.ix && !c.vis) {
      const poly = [];
      let n = c;
      while (!n.vis) {
        n.vis = true; if (n.nb) n.nb.vis = true;
        poly.push([n.x, n.y]);
        const fwd = n.entry;
        n = fwd ? n.next : n.prev;
        while (!n.ix) { poly.push([n.x, n.y]); n = fwd ? n.next : n.prev; }
        n = n.nb;
      }
      if (poly.length >= 3) out.push(poly);
    }
    c = c.next;
  } while (c !== sv[0]);
  return out;
}

function drawPoly(pts, stroke, fill, lw = 2) {
  ctx.beginPath();
  pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke();
}

function render() {
  const op = document.getElementById("op").value;
  ctx.fillStyle = "#0b1220"; ctx.fillRect(0, 0, 560, 400);
  drawPoly(polyA, "#38bdf8", "rgba(56,189,248,0.18)");
  drawPoly(polyB, "#f59e0b", "rgba(245,158,11,0.18)");
  const res = clipGH(polyA, polyB, op);
  let totalArea = 0;
  for (const p of res) {
    drawPoly(p, "#34d399", "rgba(52,211,153,0.42)", 3);
    totalArea += polyArea(p);
  }
  const el = document.getElementById("area");
  if (el) el.textContent = `Result polygons: ${res.length} | Total Area: ${totalArea.toFixed(1)} px²`;
}

document.getElementById("op").addEventListener("change", render);
cv.addEventListener("mousedown", (e) => { dragging = true; last = [e.offsetX, e.offsetY]; });
cv.addEventListener("mouseup", () => { dragging = false; });
cv.addEventListener("mousemove", (e) => {
  if (!dragging) return;
  const dx = e.offsetX - last[0], dy = e.offsetY - last[1];
  last = [e.offsetX, e.offsetY];
  polyB = polyB.map(([x, y]) => [x + dx, y + dy]);
  render();
});
render();
