const N = 4, PEARLS = {"0,0":"B","0,2":"W","3,3":"B","2,0":"W"};
const LOOP = [[0,0],[0,1],[0,2],[0,3],[1,3],[2,3],[3,3],[3,2],[3,1],[3,0],[2,0],[1,0],[0,0]];
if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d"), s = 64, off = 32;
    ctx.strokeStyle = "#334155";
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) ctx.strokeRect(off + j * s, off + i * s, s, s);
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 4; ctx.beginPath();
    LOOP.forEach(([r, c], idx) => { const x = off + c * s + s / 2, y = off + r * s + s / 2; idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); });
    ctx.stroke();
    for (const [k, kind] of Object.entries(PEARLS)) {
      const [r, c] = k.split(",").map(Number);
      ctx.beginPath(); ctx.arc(off + c * s + s / 2, off + r * s + s / 2, 14, 0, Math.PI * 2);
      ctx.fillStyle = kind === "B" ? "#020617" : "#f8fafc"; ctx.fill();
      ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2; ctx.stroke();
    }
  }
}
