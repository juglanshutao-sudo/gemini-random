const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const pits = Array(12).fill(4);
function draw() {
  ctx.fillStyle = "#451a03";
  ctx.fillRect(0, 0, 600, 240);
  for (let i = 0; i < 6; i++) {
    const x = 60 + i * 95;
    for (const [idx, y] of [[11 - i, 65], [i, 175]]) {
      ctx.fillStyle = "#78350f";
      ctx.beginPath(); ctx.arc(x, y, 34, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#fef3c7";
      ctx.font = "bold 20px system-ui";
      ctx.textAlign = "center";
      ctx.fillText(String(pits[idx]), x, y + 7);
    }
  }
}
draw();
