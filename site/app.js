// PMI Design Intelligence: interactive presentation page.
// Numbers come from the toolkit runs on the sample frame and the duplex (same as V05 and V06).
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const frame = (i) => `frames/f${String(i).padStart(3, "0")}.webp`;
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, k) => a + k);
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const NS = "http://www.w3.org/2000/svg";
function svg(tag, attrs, parent) {
  const el = document.createElementNS(NS, tag);
  for (const k in attrs) el.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(el);
  return el;
}

// Preload every frame so sliders and drags stay smooth.
const ALL = [...range(26, 36), ...range(40, 65), ...range(67, 72), ...range(75, 93), 97];
ALL.forEach((i) => { const im = new Image(); im.src = frame(i); });

/* ---------- navigation ---------- */
const slides = $$(".slide");
const dots = $("#dots");
slides.forEach((s, i) => {
  const b = document.createElement("button");
  b.dataset.t = s.dataset.title; b.setAttribute("aria-label", s.dataset.title);
  b.onclick = () => go(i);
  dots.appendChild(b);
});
let current = 0;
function go(i) { i = Math.max(0, Math.min(slides.length - 1, i)); slides[i].scrollIntoView({ behavior: "smooth" }); }
const io = new IntersectionObserver((entries) => {
  entries.forEach((e) => {
    if (e.isIntersecting && e.intersectionRatio > 0.55) {
      e.target.classList.add("in");
      current = slides.indexOf(e.target);
      $$("#dots button").forEach((b, k) => b.classList.toggle("on", k === current));
      $("#progress").style.width = (100 * current / (slides.length - 1)) + "%";
      onEnter(e.target.id);
    }
  });
}, { threshold: [0.55] });
slides.forEach((s) => io.observe(s));
$$("[data-go]").forEach((b) => b.addEventListener("click", () => go(+b.dataset.go)));
document.addEventListener("keydown", (e) => {
  if (["INPUT", "VIDEO"].includes(document.activeElement.tagName) && !["PageDown", "PageUp"].includes(e.key)) return;
  if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key)) { e.preventDefault(); go(current + 1); }
  if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { e.preventDefault(); go(current - 1); }
  if (e.key === "f" || e.key === "F") document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
});
setTimeout(() => { $("#hint").style.opacity = 0; }, 7000);

/* ---------- floating brand squares ---------- */
$$(".floaters").forEach((cv) => {
  const ctx = cv.getContext("2d");
  const cols = cv.closest(".blue") ? ["#EF382D", "#C8D6FF", "#FAF9F5"] : ["#EF382D", "#C8D6FF", "#FFC6BF", "#173CCB"];
  const sq = Array.from({ length: 22 }, (_, k) => ({
    x: Math.random(), y: Math.random(), s: 8 + Math.random() * 26, v: 0.00012 + Math.random() * 0.00035,
    r: Math.random() * 6, c: cols[k % cols.length], a: 0.35 + Math.random() * 0.5,
  }));
  let mx = 0.5, my = 0.5;
  cv.parentElement.addEventListener("mousemove", (e) => { mx = e.clientX / innerWidth; my = e.clientY / innerHeight; });
  (function tick(t) {
    const w = cv.width = cv.offsetWidth, h = cv.height = cv.offsetHeight;
    ctx.clearRect(0, 0, w, h);
    sq.forEach((q, k) => {
      const y = ((q.y - t * q.v) % 1 + 1) % 1;
      const px = q.x * w + (mx - 0.5) * q.s * 3, py = y * h + (my - 0.5) * q.s * 3;
      ctx.save(); ctx.globalAlpha = q.a; ctx.translate(px, py); ctx.rotate(q.r + t * 0.0003 * (k % 2 ? 1 : -1));
      ctx.fillStyle = q.c; ctx.fillRect(-q.s / 2, -q.s / 2, q.s, q.s); ctx.restore();
    });
    requestAnimationFrame(tick);
  })(0);
});

/* ---------- 1 · problem: clickable plan ---------- */
(function plan() {
  const P = $("#plan");
  const xs = [80, 310, 540], ys = [70, 290];
  const cols = [], beams = [];
  // beams between neighbouring columns
  const link = (a, b) => beams.push({ a, b });
  for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) {
    const id = r * 3 + c;
    if (c < 2) link(id, id + 1);
    if (r === 0) link(id, id + 3);
  }
  svg("rect", { x: 60, y: 50, width: 500, height: 260, rx: 6, fill: "#e9edf8", stroke: "#c9d1ea" }, P);
  svg("text", { x: 310, y: 186, "text-anchor": "middle", fill: "#8a93b5", "font-size": 16, "font-family": "Segoe UI" }, P).textContent = "Slab";
  beams.forEach((bm) => {
    const a = bm.a, b = bm.b;
    const [x1, y1, x2, y2] = [xs[a % 3], ys[(a / 3) | 0], xs[b % 3], ys[(b / 3) | 0]];
    bm.el = svg("line", { x1, y1, x2, y2, stroke: css("--green"), "stroke-width": 14, "stroke-linecap": "round", class: "beam" }, P);
  });
  for (let id = 0; id < 6; id++) {
    const g = svg("rect", { x: xs[id % 3] - 18, y: ys[(id / 3) | 0] - 18, width: 36, height: 36, rx: 4, fill: css("--green"), class: "col" }, P);
    g.addEventListener("click", () => pick(id));
    cols.push(g);
  }
  const note = svg("text", { x: 310, y: 345, "text-anchor": "middle", fill: css("--ink"), "font-size": 17, "font-family": "Bahnschrift, Segoe UI", "font-weight": 600 }, P);
  note.textContent = "Click any column";
  function pick(id) {
    cols.forEach((c, k) => { c.setAttribute("fill", k === id ? css("--red") : css("--green")); c.setAttribute("width", k === id ? 46 : 36); c.setAttribute("height", k === id ? 46 : 36); c.setAttribute("x", xs[k % 3] - (k === id ? 23 : 18)); c.setAttribute("y", ys[(k / 3) | 0] - (k === id ? 23 : 18)); });
    let n = 0;
    beams.forEach((bm) => { const hit = bm.a === id || bm.b === id; if (hit) n++; bm.el.setAttribute("stroke", hit ? css("--amber") : css("--green")); });
    note.textContent = `1 column widened → ${n} beams lose volume where they meet it`;
  }
})();

/* ---------- 3 · engine ---------- */
(function engine() {
  const s = $("#eng-slider");
  const col = (g) => ((0.4 + 2 * g) ** 2 - 0.16) * 3.3;       // one column, g in metres per side
  const beam = (g) => 2 * g * 0.3 * 0.5;                         // one beam end pair
  function update() {
    const mm = +s.value, g = mm / 1000;
    s.style.setProperty("--p", mm + "%");
    $("#eng-mm").textContent = `+${mm} mm`;
    $("#eng-img").src = frame(26 + Math.round(mm / 10));
    const net = 6 * col(g) - 7 * beam(g);
    $("#eng-net").textContent = (net >= 0 ? "+" : "") + net.toFixed(3) + " m³";
    const on = mm > 0;
    $("#bar-d").style.width = on ? "46%" : "0"; $("#bar-i").style.width = on ? "54%" : "0";
    $("#lab-d").textContent = (on ? 6 : 0) + " direct"; $("#lab-i").textContent = (on ? 7 : 0) + " indirect";
    $("#eng-formula").innerHTML = on
      ? `6 columns × ${col(g).toFixed(3)} m³<br>− 7 beams × ${beam(g).toFixed(3)} m³ (overlap given to the wider columns)`
      : "Move the slider: every IfcColumn grows on all four sides.";
  }
  s.addEventListener("input", update); update();
  $("#eng-check").onclick = () => { const b = $("#eng-check-box"); b.hidden = !b.hidden; if (!b.hidden) { s.value = 100; update(); } };
})();

/* ---------- drag-to-orbit helper ---------- */
function orbit(viewer, img, frames, enabled = () => true) {
  let down = false, x0 = 0, k0 = 0, k = 0;
  const set = (i) => { k = (i % frames.length + frames.length) % frames.length; img.src = frame(frames[k]); };
  viewer.addEventListener("pointerdown", (e) => { if (!enabled()) return; down = true; x0 = e.clientX; k0 = k; viewer.setPointerCapture(e.pointerId); });
  viewer.addEventListener("pointermove", (e) => { if (down) set(k0 + Math.round((x0 - e.clientX) / 18)); });
  viewer.addEventListener("pointerup", () => { down = false; });
  return { set, get: () => k, frames };
}

/* ---------- 4 · heatmap ---------- */
const HEAT_ORBIT = range(40, 63);
const LEGENDS = {
  0: [["--red", "Direct: the geometry was edited (6 columns)"], ["--amber", "Indirect: a neighbour pushed in (7 beams)"], ["--green", "Unchanged (1 slab)"], ["--blue", "Rings: contacts that changed"]],
  3: [["--red", "Net volume gained"], ["--blue", "Net volume lost"], ["#9aa1b5", "No change"]],
  h: [["#F3E035", "Highlighted: C01 outlined"], ["--red", "Direct"], ["--amber", "Indirect"]],
};
let heatMode = "0", heatSpin = null;
const heatOrbit = orbit($("#heat-viewer"), $("#heat-img"), HEAT_ORBIT, () => heatMode === "0");
function heatLegend() {
  $("#heat-legend").innerHTML = LEGENDS[heatMode].map(([c, t], i) =>
    `<li style="animation-delay:${i * 0.08}s"><i style="background:${c.startsWith("--") ? css(c) : c}"></i>${t}</li>`).join("");
}
$$("#heat-modes button").forEach((b) => b.addEventListener("click", () => {
  $$("#heat-modes button").forEach((x) => x.classList.toggle("on", x === b));
  heatMode = b.dataset.mode;
  if (heatMode === "0") heatOrbit.set(heatOrbit.get()); else $("#heat-img").src = frame(heatMode === "3" ? 64 : 65);
  $(".drag-hint", $("#heat-viewer")).style.visibility = heatMode === "0" ? "visible" : "hidden";
  heatLegend();
}));
heatLegend();

/* ---------- 5 · duplex ---------- */
const DUP = { vals: [0, 0.085, 0.184, 0.263, 0.380, 0.488], ind: [0, 6, 6, 6, 8, 9] };
const dupOrbit = orbit($("#dup-viewer"), $("#dup-img"), range(75, 93), () => dupMode === "orbit");
let dupMode = "grow";
function dupUpdate() {
  const s = $("#dup-slider"), k = +s.value / 20;
  s.style.setProperty("--p", s.value + "%");
  $("#dup-mm").textContent = `+${s.value} mm`;
  dupMode = "grow"; $("#dup-hint").textContent = "move the slider";
  $("#dup-img").src = frame(67 + k);
  $("#dup-net").textContent = "+" + DUP.vals[k].toFixed(3) + " m³";
  $("#dup-d").textContent = k > 0 ? 1 : 0;
  $("#dup-i").textContent = DUP.ind[k];
  $("#dup-note").textContent = k === 5
    ? "Slab S11 grows on every edge: 2 beams, 1 member and 6 walls now overlap it. Every element keeps its GlobalId."
    : "One floor slab extended on every edge. Nothing was rebuilt: the tool reads the IFC as it is.";
}
$("#dup-slider").addEventListener("input", dupUpdate); dupUpdate();
$("#dup-orbit").onclick = () => {
  const s = $("#dup-slider"); s.value = 100; dupUpdate();
  dupMode = "orbit"; $("#dup-hint").textContent = "⟲ drag to rotate";
  let k = 0; const t = setInterval(() => { dupOrbit.set(k++); if (k > 18 || dupMode !== "orbit") clearInterval(t); }, 70);
};

/* ---------- 6 · optimizer / Pareto ---------- */
(function optimizer() {
  const P = $("#pareto");
  const V = [
    { id: "#0", g: 0, net: 0, area: 0.96 },
    { id: "#1", g: 50, net: 1.677, area: 1.50 },
    { id: "#2", g: 100, net: 3.75, area: 2.16 },
    { id: "#3", g: 150, net: 6.219, area: 2.94 },
  ];
  const ghost = { id: "dominated", g: "illustration", net: 4.6, area: 2.0 };
  const X0 = 80, X1 = 610, Y0 = 370, Y1 = 40;
  const sx = (a) => X0 + (a - 0.7) / (3.1 - 0.7) * (X1 - X0);
  const sy = (n) => Y0 - (n + 0.3) / 6.9 * (Y0 - Y1);
  const ink = css("--ink"), blue = css("--blue"), red = css("--red"), muted = css("--muted");
  // axes and grid
  for (let n = 0; n <= 6; n += 2) {
    svg("line", { x1: X0, x2: X1, y1: sy(n), y2: sy(n), stroke: "#e6e8f0" }, P);
    svg("text", { x: X0 - 10, y: sy(n) + 5, "text-anchor": "end", "font-size": 13, fill: muted }, P).textContent = n;
  }
  for (let a = 1; a <= 3; a += 0.5) svg("text", { x: sx(a), y: Y0 + 22, "text-anchor": "middle", "font-size": 13, fill: muted }, P).textContent = a.toFixed(1);
  svg("line", { x1: X0, x2: X1, y1: Y0, y2: Y0, stroke: ink, "stroke-width": 2 }, P);
  svg("line", { x1: X0, x2: X0, y1: Y0, y2: Y1, stroke: ink, "stroke-width": 2 }, P);
  svg("text", { x: X1, y: Y0 + 46, "text-anchor": "end", "font-size": 15, "font-weight": 600, fill: ink }, P).textContent = "column plan area (m²)  → maximise";
  svg("text", { x: X0, y: Y1 - 14, "font-size": 15, "font-weight": 600, fill: ink }, P).textContent = "concrete added (m³)  ↓ minimise";
  // better corner
  svg("text", { x: X1 - 6, y: Y1 + 16, "text-anchor": "end", "font-size": 12, fill: muted }, P).textContent = "";
  const path = svg("polyline", { points: V.map((v) => `${sx(v.area)},${sy(v.net)}`).join(" "), fill: "none", stroke: blue, "stroke-width": 4, "stroke-dasharray": 900, "stroke-dashoffset": 900, style: "transition: stroke-dashoffset 1.6s ease" }, P);
  const gG = svg("g", { style: "opacity:0; transition: opacity .4s" }, P);
  svg("circle", { cx: sx(ghost.area), cy: sy(ghost.net), r: 12, fill: "#fff", stroke: muted, "stroke-width": 3, "stroke-dasharray": "4 3" }, gG);
  svg("text", { x: sx(ghost.area) - 18, y: sy(ghost.net) - 16, "text-anchor": "end", "font-size": 13, fill: muted }, gG).textContent = "more concrete, less area";
  svg("line", { x1: sx(ghost.area) + 10, y1: sy(ghost.net) + 6, x2: sx(2.16) - 14, y2: sy(3.75) - 4, stroke: muted, "stroke-dasharray": "4 3", "marker-end": "" }, gG);
  svg("text", { x: sx(ghost.area) + 30, y: sy(ghost.net) + 34, "font-size": 13, fill: muted }, gG).textContent = "dominated by #2";
  const dots = V.map((v, i) => {
    const c = svg("circle", { cx: sx(v.area), cy: sy(v.net), r: 13, fill: blue, stroke: "#fff", "stroke-width": 4, class: "pt", tabindex: 0 }, P);
    svg("text", { x: sx(v.area) + (i === 3 ? -20 : 20), y: sy(v.net) + 5, "text-anchor": i === 3 ? "end" : "start", "font-size": 15, "font-weight": 600, fill: ink }, P).textContent = `${v.id} · +${v.g} mm`;
    c.addEventListener("click", () => select(i));
    c.addEventListener("keydown", (e) => { if (e.key === "Enter") select(i); });
    return c;
  });
  function select(i) {
    const v = V[i];
    dots.forEach((d, k) => d.setAttribute("fill", k === i ? red : blue));
    $("#opt-detail").innerHTML = `<b>${v.id} · columns +${v.g} mm per side</b><br>Concrete added: <b style="font-size:inherit;color:var(--red)">+${v.net.toFixed(3)} m³</b><br>Column plan area: ${v.area.toFixed(2)} m² (6 columns)<br><span class="muted">On the Pareto front · geometric constraints met</span>`;
    $("#opt-viewer").innerHTML = i === 2
      ? `<img src="${frame(97)}" alt="Variant #2 in the Heatmap">`
      : `<p>SelectedPayload goes to the Heatmap.<br>Captured in Rhino for #2: click it.</p>`;
  }
  select(2);
  $("#opt-ghost").addEventListener("change", (e) => { gG.style.opacity = e.target.checked ? 1 : 0; });
  window.__drawPareto = () => { path.setAttribute("stroke-dashoffset", 0); };
})();

/* ---------- 7 · evolution ---------- */
const EVO = [
  { img: "../docs/figures/construction-heatmap-canvas.png", inp: 24, out: 33,
    per: [["Engine", 4, 6], ["Heatmap", 11, 13], ["Optimizer", 9, 14]],
    pts: ["Parametric frame only: column sliders + JSON parameters", "Toolkit path typed by hand on every component", "Heatmap needed 4 Custom Previews to show anything"] },
  { img: "../docs/figures/v05/component-heatmap.png", inp: 11, out: 6,
    per: [["Engine", 3, 2], ["Heatmap", 3, 1], ["Optimizer", 5, 3]],
    pts: ["Any IFC: select by class, ID or GlobalId", "Toolkit found automatically, extra ports hidden (⊕)", "Heatmap draws in the Rhino viewport itself"] },
  { img: "../docs/figures/v06/component-heatmap.png", inp: 16, out: 13,
    per: [["Engine", 5, 3], ["Heatmap", 4, 6], ["Optimizer", 7, 4]],
    pts: ["No code on the canvas: 3 Hops components", "All the logic in one Python server, pmi_hops.py", "Hops needs every input wired and returns meshes, so a few more ports"] },
];
function evo(v) {
  const e = EVO[v];
  $$("#evo-tabs button").forEach((b, k) => b.classList.toggle("on", k === v));
  const im = $("#evo-img"); im.style.animation = "none"; im.offsetWidth; im.style.animation = ""; im.src = e.img;
  const h = e.per[1];
  $("#evo-caption").textContent = `Shown: the Heatmap alone (${h[1]} inputs · ${h[2]} output${h[2] > 1 ? "s" : ""})`;
  count($("#evo-in"), e.inp); count($("#evo-out"), e.out);
  const blocks = (n, c) => Array.from({ length: n }, () => `<i style="width:9px;background:${c}"></i>`).join("");
  $("#evo-bars").innerHTML = e.per.map(([name, i, o]) =>
    `<div class="row comp"><span>${name}</span><div>${blocks(i, css("--blue"))}</div><em>${i} in</em>` +
    `<span></span><div>${blocks(o, css("--red"))}</div><em>${o} out</em></div>`).join("");
  $("#evo-points").innerHTML = e.pts.map((p) => `<li>${p}</li>`).join("");
}
function count(el, to) {
  const from = +el.textContent || 0, t0 = performance.now();
  (function step(t) { const k = Math.min(1, (t - t0) / 600); el.textContent = Math.round(from + (to - from) * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(step); })(t0);
}
$$("#evo-tabs button").forEach((b) => b.addEventListener("click", () => evo(+b.dataset.v)));
evo(0);

/* ---------- 8 · hops flow ---------- */
(function hops() {
  const F = $("#hops-flow");
  const nodes = [["Grasshopper", "3 Hops components", "#C8D6FF", "#141C3C"], ["HTTP · JSON", "127.0.0.1:5000", "#FAF9F5", "#141C3C"],
    ["pmi_hops.py", "ghhops-server + Flask", "#FAF9F5", "#141C3C"], ["Toolkit", "ifcopenshell + numpy", "#EF382D", "#ffffff"]];
  const W = 240, H = 110, gap = (1200 - 4 * W) / 3;
  const xs = nodes.map((_, i) => i * (W + gap));
  for (let i = 0; i < 3; i++) {
    svg("line", { x1: xs[i] + W, x2: xs[i + 1], y1: 92, y2: 92, stroke: "rgba(255,255,255,.35)", "stroke-width": 3, "stroke-dasharray": "6 6" }, F);
    svg("line", { x1: xs[i] + W, x2: xs[i + 1], y1: 128, y2: 128, stroke: "rgba(255,255,255,.35)", "stroke-width": 3, "stroke-dasharray": "6 6" }, F);
  }
  nodes.forEach(([t, s, bg, fg], i) => {
    const g = svg("g", {}, F);
    svg("rect", { x: xs[i], y: 55, width: W, height: H, rx: 18, fill: bg }, g);
    svg("text", { x: xs[i] + W / 2, y: 103, "text-anchor": "middle", "font-size": 26, "font-weight": 700, fill: fg, "font-family": "Bahnschrift, Segoe UI" }, g).textContent = t;
    svg("text", { x: xs[i] + W / 2, y: 135, "text-anchor": "middle", "font-size": 15, fill: fg, "font-family": "Segoe UI" }, g).textContent = s;
  });
  svg("text", { x: 600, y: 210, "text-anchor": "middle", "font-size": 17, fill: "#C8D6FF", "font-family": "Segoe UI" }, F).textContent = "inputs →     ← results: payload · meshes · table";
  const pk = [];
  for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) {
    pk.push({ seg: i, dir: 1, ph: j * 0.5, el: svg("rect", { width: 14, height: 14, rx: 3, fill: "#EF382D" }, F) });
    pk.push({ seg: i, dir: -1, ph: j * 0.5 + 0.25, el: svg("circle", { r: 7, fill: "#E0982A" }, F) });
  }
  (function tick(t) {
    pk.forEach((p) => {
      const k = ((t / 1400 + p.ph) % 1), a = xs[p.seg] + W + 8, b = xs[p.seg + 1] - 8;
      const x = p.dir > 0 ? a + (b - a) * k : b - (b - a) * k;
      if (p.dir > 0) { p.el.setAttribute("x", x - 7); p.el.setAttribute("y", 85); } else { p.el.setAttribute("cx", x); p.el.setAttribute("cy", 128); }
    });
    requestAnimationFrame(tick);
  })(0);
})();
async function checkServer() {
  const pill = $("#srv"); pill.className = "pill"; pill.textContent = "checking…";
  try {
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 2500);
    await fetch("http://127.0.0.1:5000/", { mode: "no-cors", signal: ctl.signal });
    pill.className = "pill on"; pill.textContent = "● Hops server running on :5000";
  } catch {
    pill.className = "pill off"; pill.textContent = "○ Server not running";
  }
}
$("#srv-btn").onclick = checkServer;

/* ---------- per-slide entry effects ---------- */
function onEnter(id) {
  if (id === "s-opt") window.__drawPareto();
  if (id === "s-hops") checkServer();
  if (id === "s-heat" && !heatSpin && heatMode === "0") {
    let k = 0; heatSpin = setInterval(() => { heatOrbit.set(k++); if (k >= HEAT_ORBIT.length) clearInterval(heatSpin); }, 60);
  }
}

/* ---------- ?only=<section id> shows one section alone (for screenshots) ---------- */
const only = new URLSearchParams(location.search).get("only");
if (only) {
  slides.forEach((s) => { if (s.id !== only) s.style.display = "none"; else { s.classList.add("in"); onEnter(s.id); } });
  $("#hint").style.display = "none";
}
