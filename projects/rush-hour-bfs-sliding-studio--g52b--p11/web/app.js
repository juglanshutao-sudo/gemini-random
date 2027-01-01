const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const vehicles = [
  { id: "X", r: 2, c: 1, len: 2, ori: "H", color: "#ef4444" },
  { id: "A", r: 1, c: 3, len: 3, ori: "V", color: "#3b82f6" },
  { id: "B", r: 4, c: 2, len: 2, ori: "H", color: "#10b981" }
];
function draw() {
  ctx.fillStyle = "#1f2937";
  ctx.fillRect(0, 0, 420, 420);
  ctx.strokeStyle = "#374151";
  for (let i = 0; i <= 6; i++) {
    ctx.beginPath(); ctx.moveTo(i * 70, 0); ctx.lineTo(i * 70, 420); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, i * 70); ctx.lineTo(420, i * 70); ctx.stroke();
  }
  for (const v of vehicles) {
    ctx.fillStyle = v.color;
    const w = v.ori === "H" ? v.len * 70 - 8 : 62;
    const h = v.ori === "V" ? v.len * 70 - 8 : 62;
    ctx.fillRect(v.c * 70 + 4, v.r * 70 + 4, w, h);
  }
}
draw();
