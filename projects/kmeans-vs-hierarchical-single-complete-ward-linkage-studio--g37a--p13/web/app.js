const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const algSel = document.getElementById("alg"), out = document.getElementById("out");
const COLORS = ["#38bdf8", "#f472b6", "#34d399"];
function makeData() {
  const pts = [];
  for (let c = 0; c < 3; c++) for (let i = 0; i < 20; i++) {
    const x = -1.6 + (i / 19) * 3.2, y = c * 1.1 + Math.sin(i * 1.7 + c) * 0.08;
    pts.push([x, y]);
  }
  return pts;
}
function dist2(a, b) { return (a[0]-b[0])**2 + (a[1]-b[1])**2; }
function runAlg(pts, mode) {
  if (mode === "kmeans") {
    let C = [pts[0].slice(), pts[25].slice(), pts[50].slice()], lab = new Array(pts.length).fill(0);
    for (let it=0;it<25;it++) {
      lab = pts.map(p => { let b=0, bd=1e9; C.forEach((c,j)=>{ const d=dist2(p,c); if(d<bd){bd=d;b=j;} }); return b; });
      for (let j=0;j<3;j++) { const m = pts.filter((_,i)=>lab[i]===j); if(m.length) C[j]=[m.reduce((a,p)=>a+p[0],0)/m.length, m.reduce((a,p)=>a+p[1],0)/m.length]; }
    }
    return lab;
  }
  let cl = pts.map((_,i)=>[i]);
  while (cl.length > 3) {
    let bi=0, bj=1, bd=1e18;
    for (let i=0;i<cl.length;i++) for (let j=i+1;j<cl.length;j++) {
      let d = 0;
      if (mode === "single") { d = 1e18; cl[i].forEach(a=>cl[j].forEach(b=>{ d=Math.min(d, dist2(pts[a],pts[b])); })); }
      else if (mode === "complete") { d = 0; cl[i].forEach(a=>cl[j].forEach(b=>{ d=Math.max(d, dist2(pts[a],pts[b])); })); }
      else {
        const mi=[cl[i].reduce((s,a)=>s+pts[a][0],0)/cl[i].length, cl[i].reduce((s,a)=>s+pts[a][1],0)/cl[i].length];
        const mj=[cl[j].reduce((s,a)=>s+pts[a][0],0)/cl[j].length, cl[j].reduce((s,a)=>s+pts[a][1],0)/cl[j].length];
        d = (cl[i].length*cl[j].length)/(cl[i].length+cl[j].length) * dist2(mi, mj);
      }
      if (d < bd) { bd = d; bi = i; bj = j; }
    }
    cl[bi] = cl[bi].concat(cl[bj]); cl.splice(bj, 1);
  }
  const lab = new Array(pts.length).fill(0);
  cl.forEach((idxs, c)=>idxs.forEach(i=>lab[i]=c));
  return lab;
}
function render() {
  const pts = makeData(), lab = runAlg(pts, algSel.value);
  ctx.clearRect(0,0,cv.width,cv.height);
  pts.forEach(([x,y],i)=>{
    ctx.fillStyle = COLORS[lab[i]]; ctx.beginPath();
    ctx.arc(320 + x*140, 360 - y*110, 6, 0, Math.PI*2); ctx.fill();
  });
  out.textContent = `Algorithm: ${algSel.value} | Points: ${pts.length}`;
}
document.getElementById("run").onclick = render; algSel.onchange = render; render();
