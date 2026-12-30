const cv = document.getElementById("cv");
const ctx = cv ? cv.getContext("2d") : null;
let state = { x: [0, 0, 0], v: [1, 0, 0.5], trail: [] };

function cross(a, b) {
  return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
}

function borisStep(x, v, E, B, qm, dt) {
  const h = 0.5 * qm * dt;
  const vm = [v[0]+h*E[0], v[1]+h*E[1], v[2]+h*E[2]];
  const t = [h*B[0], h*B[1], h*B[2]];
  const t2 = t[0]*t[0] + t[1]*t[1] + t[2]*t[2];
  const s = [2*t[0]/(1+t2), 2*t[1]/(1+t2), 2*t[2]/(1+t2)];
  const vxt = cross(vm, t);
  const vp = [vm[0]+vxt[0], vm[1]+vxt[1], vm[2]+vxt[2]];
  const vpxs = cross(vp, s);
  const vn = [vm[0]+vpxs[0]+h*E[0], vm[1]+vpxs[1]+h*E[1], vm[2]+vpxs[2]+h*E[2]];
  const xn = [x[0]+dt*vn[0], x[1]+dt*vn[1], x[2]+dt*vn[2]];
  return { x: xn, v: vn };
}

function resetSim() {
  const mode = document.getElementById("mode")?.value || "mirror";
  state = mode === "mirror"
    ? { x: [0.5, 0, 0], v: [0, 1.2, 0.55], trail: [] }
    : { x: [0, 0, 0], v: [0, 1.2, 0], trail: [] };
}

if (typeof document !== "undefined" && ctx) {
  document.getElementById("reset").onclick = resetSim;
  document.getElementById("mode").onchange = resetSim;
  resetSim();
  function loop() {
    const mode = document.getElementById("mode").value;
    const B0 = parseFloat(document.getElementById("b0").value);
    const Ey = mode === "exb" ? parseFloat(document.getElementById("ey").value) : 0;
    for (let k = 0; k < 4; k++) {
      const [rx, ry, z] = state.x;
      const B = mode === "mirror" ? [-B0*0.3*z*rx, -B0*0.3*z*ry, B0*(1+0.3*z*z)] : [0, 0, B0];
      const next = borisStep(state.x, state.v, [0, Ey, 0], B, 1.0, 0.02);
      state.x = next.x; state.v = next.v;
      state.trail.push([...state.x]);
      if (state.trail.length > 900) state.trail.shift();
    }
    ctx.fillStyle = "rgba(5,8,20,0.25)";
    ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.strokeStyle = "#38bdf8";
    ctx.beginPath();
    state.trail.forEach((p, i) => {
      const sx = mode === "mirror" ? cv.width/2 + p[2]*90 : cv.width/2 + p[0]*90;
      const sy = cv.height/2 - p[1]*90;
      if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.stroke();
    const ke = 0.5*(state.v[0]**2 + state.v[1]**2 + state.v[2]**2);
    document.getElementById("readout").textContent = `KE: ${ke.toFixed(5)} | z=${state.x[2].toFixed(2)}`;
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
