const cv = document.getElementById("loom"), ctx = cv.getContext("2d");
const rbEl = document.getElementById("rb"), cbEl = document.getElementById("cb");
function draw() {
  const rb = rbEl.value.replace(/[^01]/g, "").split("").map(Number);
  const cb = cbEl.value.replace(/[^01]/g, "").split("").map(Number);
  ctx.clearRect(0, 0, cv.width, cv.height);
  if (rb.length < 2 || cb.length < 2) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "14px system-ui, sans-serif";
    ctx.fillText("Enter at least 2 binary digits (0/1) for both rows and columns.", 24, 40);
    return;
  }
  const cell = Math.min((cv.width - 40) / cb.length, (cv.height - 40) / rb.length);
  const rows = rb.length - 1, cols = cb.length - 1;
  const col = Array.from({length: rows}, () => Array(cols).fill(0));
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (c > 0) col[r][c] = col[r][c - 1] ^ ((r & 1) === (cb[c] & 1) ? 1 : 0);
    else if (r > 0) col[r][0] = col[r - 1][0] ^ ((0 & 1) === (rb[r] & 1) ? 1 : 0);
    ctx.fillStyle = col[r][c] ? "#1d4ed8" : "#0f172a";
    ctx.fillRect(20 + c * cell, 20 + r * cell, cell, cell);
  }
  ctx.strokeStyle = "#f8fafc"; ctx.lineWidth = 2.2; ctx.lineCap = "round";
  ctx.beginPath();
  for (let r = 0; r < rb.length; r++) for (let c = 0; c < cb.length; c++) {
    if ((c & 1) === (rb[r] & 1)) { ctx.moveTo(20 + c * cell, 20 + r * cell); ctx.lineTo(20 + (c + 1) * cell, 20 + r * cell); }
    if ((r & 1) === (cb[c] & 1)) { ctx.moveTo(20 + c * cell, 20 + r * cell); ctx.lineTo(20 + c * cell, 20 + (r + 1) * cell); }
  }
  ctx.stroke();
}
rbEl.oninput = draw; cbEl.oninput = draw;
document.getElementById("btnRand").onclick = () => {
  rbEl.value = Array.from({length: 20}, () => Math.random() < 0.5 ? "0" : "1").join("");
  cbEl.value = Array.from({length: 20}, () => Math.random() < 0.5 ? "0" : "1").join("");
  draw();
};
draw();
