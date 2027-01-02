const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
ctx.fillStyle = "#1e293b";
ctx.fillRect(0, 0, 500, 300);
ctx.strokeStyle = "#334155";
for (let r = 0; r <= 6; r++) { ctx.beginPath(); ctx.moveTo(0, r * 50); ctx.lineTo(500, r * 50); ctx.stroke(); }
for (let c = 0; c <= 10; c++) { ctx.beginPath(); ctx.moveTo(c * 50, 0); ctx.lineTo(c * 50, 300); ctx.stroke(); }
