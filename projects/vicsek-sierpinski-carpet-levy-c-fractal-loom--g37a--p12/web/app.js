const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const fam = document.getElementById("fam"), dep = document.getElementById("dep"), dim = document.getElementById("dim");
function draw() {
  ctx.clearRect(0,0,cv.width,cv.height);
  const f = fam.value, d = Number(dep.value);
  if (f === "levy") {
    let pts = [[180, 380], [420, 380]];
    for (let k=0;k<d*2;k++) {
      const nxt = [pts[0]];
      for (let i=0;i<pts.length-1;i++) {
        const [x1,y1]=pts[i], [x2,y2]=pts[i+1];
        nxt.push([(x1+x2-(y2-y1))/2, (y1+y2+(x2-x1))/2], [x2,y2]);
      }
      pts = nxt;
    }
    ctx.beginPath(); pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
    ctx.strokeStyle="#38bdf8"; ctx.lineWidth=1.5; ctx.stroke();
    dim.textContent = `Hausdorff dim = 2.0000 | Segments = ${pts.length-1}`;
  } else {
    let sqs = [[60, 60, 480]];
    const keep = f === "vicsek" ? [[1,1],[0,1],[2,1],[1,0],[1,2]] : [[0,0],[1,0],[2,0],[0,1],[2,1],[0,2],[1,2],[2,2]];
    for (let k=0;k<Math.min(d,4);k++) {
      const nxt = [];
      sqs.forEach(([x,y,s]) => { const ns=s/3; keep.forEach(([dx,dy])=>nxt.push([x+dx*ns,y+dy*ns,ns])); });
      sqs = nxt;
    }
    ctx.fillStyle = f === "vicsek" ? "#34d399" : "#f472b6";
    sqs.forEach(([x,y,s])=>ctx.fillRect(x,y,Math.max(1,s-0.5),Math.max(1,s-0.5)));
    dim.textContent = `Hausdorff dim = ${(Math.log(keep.length)/Math.log(3)).toFixed(4)} | Cells = ${sqs.length}`;
  }
}
fam.onchange = draw; dep.oninput = draw; draw();
