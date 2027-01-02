(function () {
  "use strict";

  const reInput = document.getElementById("regex-input");
  const strInput = document.getElementById("test-input");
  const chkMin = document.getElementById("chk-min");
  const matchPill = document.getElementById("match-pill");
  const redosBanner = document.getElementById("redos-banner");
  const graphTitle = document.getElementById("graph-title");
  const stateCounts = document.getElementById("state-counts");
  const svgEl = document.getElementById("dfa-svg");
  const traceBar = document.getElementById("trace-bar");

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function traceDFA(dfa, str) {
    let cur = dfa.start;
    const steps = [{ state: cur, ch: null }];
    let dead = false;
    for (const ch of str) {
      const nxt = dfa.states[cur].trans[ch];
      if (nxt === undefined) {
        dead = true;
        steps.push({ state: null, ch });
        break;
      }
      cur = nxt;
      steps.push({ state: cur, ch });
    }
    const accepted = !dead && dfa.states[cur].accept;
    return { accepted, steps, endState: dead ? null : cur };
  }

  function renderSVG(dfa, visitedSet, endState) {
    const n = dfa.states.length;
    const W = 720, H = 320;
    const pos = [];
    if (n <= 6) {
      const stepX = (W - 140) / Math.max(1, n - 1);
      for (let i = 0; i < n; i++) {
        const x = n === 1 ? W / 2 : 75 + i * stepX;
        const y = H / 2 + (i % 2 === 0 ? -18 : 22);
        pos.push([x, y]);
      }
    } else {
      const rx = 270, ry = 105;
      for (let i = 0; i < n; i++) {
        const ang = Math.PI + (i / n) * Math.PI * 2;
        pos.push([W / 2 + Math.cos(ang) * rx, H / 2 + Math.sin(ang) * ry]);
      }
    }

    // Group edges by (from, to)
    const edges = new Map();
    for (const st of dfa.states) {
      for (const [sym, dst] of Object.entries(st.trans)) {
        const k = `${st.id}->${dst}`;
        if (!edges.has(k)) edges.set(k, { from: st.id, to: dst, syms: [] });
        edges.get(k).syms.push(sym);
      }
    }

    let out = `<defs>
      <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
      </marker>
    </defs>`;

    // Start arrow
    const [sx, sy] = pos[dfa.start];
    out += `<line x1="${sx - 48}" y1="${sy}" x2="${sx - 26}" y2="${sy}" stroke="#1D4ED8" stroke-width="2.5" marker-end="url(#arr)"/>`;

    // Draw edges
    for (const e of edges.values()) {
      const label = esc(e.syms.join(","));
      const [x1, y1] = pos[e.from];
      const [x2, y2] = pos[e.to];
      if (e.from === e.to) {
        out += `<path d="M ${x1 - 10} ${y1 - 21} C ${x1 - 26} ${y1 - 62}, ${x1 + 26} ${y1 - 62}, ${x1 + 10} ${y1 - 21}" fill="none" stroke="#64748B" stroke-width="1.8" marker-end="url(#arr)"/>`;
        out += `<text x="${x1}" y="${y1 - 54}" text-anchor="middle" font-size="12" font-family="monospace" font-weight="700" fill="#1E293B">${label}</text>`;
      } else {
        const dx = x2 - x1, dy = y2 - y1;
        const dist = Math.hypot(dx, dy) || 1;
        const ux = dx / dist, uy = dy / dist;
        const hasRev = edges.has(`${e.to}->${e.from}`);
        const bend = hasRev ? 26 : 10;
        const mx = (x1 + x2) / 2 - uy * bend;
        const my = (y1 + y2) / 2 + ux * bend;
        const sx1 = x1 + ux * 23, sy1 = y1 + uy * 23;
        const ex2 = x2 - ux * 25, ey2 = y2 - uy * 25;
        out += `<path d="M ${sx1} ${sy1} Q ${mx} ${my} ${ex2} ${ey2}" fill="none" stroke="#64748B" stroke-width="1.8" marker-end="url(#arr)"/>`;
        out += `<text x="${mx}" y="${my - 4}" text-anchor="middle" font-size="12" font-family="monospace" font-weight="700" fill="#1D4ED8">${label}</text>`;
      }
    }

    // Draw nodes
    for (const st of dfa.states) {
      const [x, y] = pos[st.id];
      const isEnd = st.id === endState;
      const isVis = visitedSet.has(st.id);
      const fill = isEnd ? (st.accept ? "#ECFDF5" : "#FEF2F2") : (isVis ? "#EFF6FF" : "#FFFFFF");
      const stroke = isEnd ? (st.accept ? "#065F46" : "#B91C1C") : (isVis ? "#1D4ED8" : "#334155");
      out += `<circle cx="${x}" cy="${y}" r="22" fill="${fill}" stroke="${stroke}" stroke-width="${isEnd ? 3 : 2}"/>`;
      if (st.accept) {
        out += `<circle cx="${x}" cy="${y}" r="17" fill="none" stroke="${stroke}" stroke-width="1.6"/>`;
      }
      out += `<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="13" font-family="monospace" font-weight="700" fill="#0F172A">q${st.id}</text>`;
    }

    svgEl.innerHTML = out;
  }

  function compileAndRender() {
    const pat = reInput.value.trim();
    const str = strInput.value;

    if (!pat) {
      matchPill.textContent = "EMPTY PATTERN";
      matchPill.className = "match-pill is-reject";
      svgEl.innerHTML = "";
      traceBar.textContent = "Enter a regular expression (supports |, *, +, ?, parentheses, and escapes).";
      return;
    }

    const risk = detectReDoSRisk(pat);
    redosBanner.textContent = (risk.vulnerable ? "ReDoS Hazard: " : "Linear-Time Safe: ") + risk.reason + " (DFA execution is always O(n)).";
    redosBanner.classList.toggle("is-warn", risk.vulnerable);

    try {
      const nfa = buildThompsonNFA(pat);
      const rawDfa = subsetConstructionDFA(nfa);
      const dfa = chkMin.checked ? minimizeDFA(rawDfa) : rawDfa;
      const trace = traceDFA(dfa, str);
      const visited = new Set(trace.steps.filter(s => s.state !== null).map(s => s.state));

      graphTitle.textContent = chkMin.checked ? "Minimized DFA State Graph" : "Subset-Construction DFA State Graph";
      stateCounts.textContent = `NFA: ${nfa.stateCount} states → Subset DFA: ${rawDfa.states.length} → Active: ${dfa.states.length}`;

      matchPill.textContent = trace.accepted ? "ACCEPT" : "REJECT";
      matchPill.classList.toggle("is-reject", !trace.accepted);

      renderSVG(dfa, visited, trace.endState);

      const parts = trace.steps.map(s => s.ch === null ? `q${s.state}` : `--(${s.ch})--> ${s.state === null ? "DEAD" : "q" + s.state}`);
      traceBar.textContent = `Trace on "${str}": ${parts.join(" ")}`;
    } catch (err) {
      matchPill.textContent = "SYNTAX ERROR";
      matchPill.className = "match-pill is-reject";
      svgEl.innerHTML = "";
      traceBar.textContent = `Parse error: ${err.message}`;
    }
  }

  document.querySelectorAll(".chip").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".chip").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      reInput.value = btn.dataset.re;
      strInput.value = btn.dataset.str;
      compileAndRender();
    });
  });

  reInput.addEventListener("input", compileAndRender);
  strInput.addEventListener("input", compileAndRender);
  chkMin.addEventListener("change", compileAndRender);

  compileAndRender();
})();
