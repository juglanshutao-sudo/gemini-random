const SUBJ = [[70, 60], [310, 85], [270, 270], [180, 175], [90, 250]];
const CLIP = [[120, 90], [320, 90], [320, 250], [120, 250]];
let stepIdx = CLIP.length;
const cv = document.getElementById("c"), ctx = cv.getContext("2d"), hud = document.getElementById("hud");

function area(p) {
  let a = 0; for (let i = 0; i < p.length; i++) { const q = p[(i+1)%p.length]; a += p[i][0]*q[1] - q[0]*p[i][1]; }
  return Math.abs(a) * 0.5;
}
function clipSteps(subj, clip, maxEdges) {
  let out = subj.slice();
  for (let i = 0; i < Math.min(maxEdges, clip.length); i++) {
    const a = clip[i], b = clip[(i+1)%clip.length], inp = out; out = [];
    if (!inp.length) break;
    const inside = p => (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]) >= 0;
    const inter = (s, e) => {
      const dc = [a[0]-b[0], a[1]-b[1]], dp = [s[0]-e[0], s[1]-e[1]];
      const d = dc[0]*dp[1] - dc[1]*dp[0];
      if (Math.abs(d) < 1e-9) return [(s[0]+e[0])/2, (s[1]+e[1])/2];
      const n1 = a[0]*b[1]-a[1]*b[0], n2 = s[0]*e[1]-s[1]*e[0];
      return [(n1*dp[0]-n2*dc[0])/d, (n1*dp[1]-n2*dc[1])/d];
    };
    let s = inp[inp.length - 1];
    for (const e of inp) {
      if (inside(e)) { if (!inside(s)) out.push(inter(s, e)); out.push(e); }
      else if (inside(s)) out.push(inter(s, e));
      s = e;
    }
  }
  return out;
}
function poly(pts, stroke, fill) {
  if (!pts.length) return;
  ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.strokeStyle = stroke; ctx.lineWidth = 2.5; ctx.stroke();
}
function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  poly(SUBJ, "#38bdf8", "rgba(56,189,248,0.12)");
  poly(CLIP, "#f59e0b", "rgba(245,158,11,0.08)");
  const clipped = clipSteps(SUBJ, CLIP, stepIdx);
  poly(clipped, "#34d399", "rgba(52,211,153,0.35)");
  hud.textContent = `Half-Plane Step: ${stepIdx}/${CLIP.length} | Output Vertices: ${clipped.length} | Area: ${area(clipped).toFixed(1)} px^2`;
}
document.getElementById("prevBtn").onclick = () => { stepIdx = Math.max(0, stepIdx - 1); draw(); };
document.getElementById("nextBtn").onclick = () => { stepIdx = Math.min(CLIP.length, stepIdx + 1); draw(); };
document.getElementById("allBtn").onclick = () => { stepIdx = CLIP.length; draw(); };
document.getElementById("resetBtn").onclick = () => { stepIdx = 0; draw(); };
draw();
