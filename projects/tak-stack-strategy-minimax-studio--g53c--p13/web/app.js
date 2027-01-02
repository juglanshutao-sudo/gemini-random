const c = document.getElementById("board"), ctx = c.getContext("2d");
const grid = Array.from({ length: 5 }, () => Array.from({ length: 5 }, () => []));
let turn = 0;
function draw() {
  ctx.clearRect(0, 0, 400, 400);
  for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) {
    ctx.strokeStyle = "#5c4028"; ctx.strokeRect(k * 80, r * 80, 80, 80);
    const st = grid[r][k];
    if (st.length) {
      ctx.fillStyle = st[st.length - 1] === 0 ? "#f5ede0" : "#3a2618";
      ctx.fillRect(k * 80 + 14, r * 80 + 14, 52, 52);
      ctx.fillStyle = st[st.length - 1] === 0 ? "#111" : "#fff";
      ctx.fillText("x" + st.length, k * 80 + 32, r * 80 + 44);
    }
  }
}
c.addEventListener("click", (e) => {
  const rect = c.getBoundingClientRect(), k = Math.floor((e.clientX - rect.left) / 80), r = Math.floor((e.clientY - rect.top) / 80);
  grid[r][k].push(turn); turn = 1 - turn; draw();
});
draw();
