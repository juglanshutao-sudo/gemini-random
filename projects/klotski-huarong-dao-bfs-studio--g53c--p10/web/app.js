const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const CELL = 84;
const PAD = 12;
const INITIAL = [
  { id: "C", r: 0, c: 1, h: 2, w: 2, color: "#c0392b" },
  { id: "V1", r: 0, c: 0, h: 2, w: 1, color: "#2980b9" },
  { id: "V2", r: 0, c: 3, h: 2, w: 1, color: "#2980b9" },
  { id: "H1", r: 2, c: 1, h: 1, w: 2, color: "#d4ac0d" },
  { id: "S1", r: 3, c: 1, h: 1, w: 1, color: "#27ae60" },
  { id: "S2", r: 3, c: 2, h: 1, w: 1, color: "#27ae60" },
];
let blocks = INITIAL.map((b) => ({ ...b }));
let selected = null;
function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const b of blocks) {
    ctx.fillStyle = b.color;
    ctx.fillRect(PAD + b.c * CELL + 3, PAD + b.r * CELL + 3, b.w * CELL - 6, b.h * CELL - 6);
    if (selected === b.id) {
      ctx.strokeStyle = "#fff";
      ctx.lineWidth = 3;
      ctx.strokeRect(PAD + b.c * CELL + 3, PAD + b.r * CELL + 3, b.w * CELL - 6, b.h * CELL - 6);
    }
  }
}
document.getElementById("reset").onclick = () => { blocks = INITIAL.map((b) => ({ ...b })); draw(); };
draw();
