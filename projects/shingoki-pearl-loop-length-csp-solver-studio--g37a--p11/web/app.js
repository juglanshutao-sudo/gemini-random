const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), statusEl = document.getElementById("status");
const N = 3, PAD = 60, STEP = 100;
const CLUES = {"0,1":["W",3],"0,3":["B",5],"2,2":["B",2],"3,0":["B",5]};
const SOL = ["0,0-0,1","0,1-0,2","0,2-0,3","0,3-1,3","1,3-2,3","2,3-2,2","2,2-3,2","3,2-3,1","3,1-3,0","3,0-2,0","2,0-1,0","1,0-0,0"];
let edges = new Set();
function draw() {
  ctx.clearRect(0,0,cv.width,cv.height);
  for (let r=0;r<=N;r++) for (let c=0;c<=N;c++) {
    ctx.fillStyle="#6b7280"; ctx.beginPath(); ctx.arc(PAD+c*STEP,PAD+r*STEP,4,0,Math.PI*2); ctx.fill();
  }
  ctx.strokeStyle="#38bdf8"; ctx.lineWidth=6;
  edges.forEach(k => {
    const [a,b]=k.split("-").map(p=>p.split(",").map(Number));
    ctx.beginPath(); ctx.moveTo(PAD+a[1]*STEP,PAD+a[0]*STEP); ctx.lineTo(PAD+b[1]*STEP,PAD+b[0]*STEP); ctx.stroke();
  });
  Object.entries(CLUES).forEach(([k,[col,val]]) => {
    const [r,c]=k.split(",").map(Number), x=PAD+c*STEP, y=PAD+r*STEP;
    ctx.beginPath(); ctx.arc(x,y,18,0,Math.PI*2);
    ctx.fillStyle = col==="W" ? "#f9fafb" : "#030712"; ctx.fill();
    ctx.strokeStyle="#e5e7eb"; ctx.lineWidth=2; ctx.stroke();
    ctx.fillStyle = col==="W" ? "#111827" : "#f9fafb";
    ctx.font="bold 16px system-ui"; ctx.textAlign="center"; ctx.textBaseline="middle"; ctx.fillText(String(val),x,y);
  });
  statusEl.textContent = `Edges: ${edges.size}`;
}
document.getElementById("solve").onclick = () => { edges = new Set(SOL); draw(); };
document.getElementById("clear").onclick = () => { edges = new Set(); draw(); };
draw();
