// Builds the final presentation of PMI Design Intelligence (English, 3 speakers).
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require(process.argv[2]);
const REPO = path.resolve(__dirname, "../..");
const FIG = REPO + "/docs/figures/v05/";
const OUT = REPO + "/docs/presentation/PMI-Design-Intelligence.pptx";

const THEME = {
  name: "PMI Design Intelligence",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F2A", lt1: "FFFFFF", dk2: "173CCB", lt2: "FAF9F5",
    accent1: "173CCB", accent2: "EF382D", accent3: "C8D6FF", accent4: "FFC6BF",
    accent5: "E0982A", accent6: "509467", hlink: "173CCB", folHlink: "173CCB",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "PMI Design Intelligence";
pres.author = "PMI team, IAAC MaAI";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "PMI_DARK",
  background: { color: C.accent1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.55, w: 8.8, h: 1.3,
        fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 },
      text: "Title" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.0, w: 8.8, h: 1.2,
        fontSize: 18, color: C.accent3, valign: "top", align: "left", margin: 0 }, text: "Subtitle" } },
  ],
});
pres.defineSlideMaster({
  title: "PMI_COVER",
  background: { color: C.background2 },
  objects: [
    { image: { x: 9.4 - 0.42 * 1085 / 370, y: 0.4, w: 0.42 * 1085 / 370, h: 0.42,
        path: REPO + "/docs/brand/pmi-logo.png" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 8.8, h: 0.8,
        fontSize: 38, bold: true, color: C.accent1, valign: "bottom", align: "left", margin: 0 }, text: "Title" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 1.25, w: 8.8, h: 0.5,
        fontSize: 16, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "Subtitle" } },
  ],
});
// PMI logo (docs/brand/pmi-logo.png, 1085 x 370 px), top right of every content slide.
const LOGO = REPO + "/docs/brand/pmi-logo.png", LOGO_AR = 1085 / 370;
const MARK = [{ image: { x: 9.5 - 0.24 * LOGO_AR, y: 0.52, w: 0.24 * LOGO_AR, h: 0.24, path: LOGO } }];
pres.defineSlideMaster({
  title: "PMI_LIGHT",
  background: { color: C.background2 },
  margin: [0.4, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 8.3, h: 0.75,
        fontSize: 24, bold: true, color: C.accent1, valign: "middle", align: "left", margin: 0 }, text: "Title" } },
    { text: { text: "PMI Design Intelligence  ·  IAAC MaAI  ·  9 December 2026",
        options: { x: 0.5, y: 5.22, w: 6.0, h: 0.25, fontSize: 9, color: "6A7194", margin: 0 } } },
    ...MARK,
  ],
  slideNumber: { x: 9.05, y: 5.22, w: 0.45, h: 0.25, fontSize: 9, color: "6A7194", align: "right" },
});

let n = 0;
const name = (s) => `${s}-${++n}`;
function text(slide, value, opts) {
  slide.addText(value, Object.assign({ isTextBox: true, margin: 0, objectName: name("text") }, opts));
}
function card(slide, x, y, w, h, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    fill: { color: fill }, line: { color: fill }, objectName: name("card") });
}
function badge(slide, x, y, d, fill, label, size) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill },
    line: { color: fill }, objectName: name("badge") });
  text(slide, label, { x, y, w: d, h: d, align: "center", valign: "middle", bold: true,
    fontSize: size || 16, color: C.background1, fontFace: THEME.headFontFace });
}
function picture(slide, file, x, y, h, aspect) {
  slide.addImage({ path: FIG + file, x, y, h, w: h * aspect, objectName: name("figure"),
    altText: file.replace("crop-", "").replace(".png", "").replace(/-/g, " ") });
  return h * aspect;
}
// The PMI motif: Gantt modules -> spatial transformation -> assembly.
function motif(slide, x, y, w, labels) {
  const h = w * 760 / 2400;
  slide.addImage({ path: FIG + "pmi-motif.png", x, y, w, h, objectName: name("motif"),
    altText: "PMI motif: Gantt modules become stacked spatial layers, then an assembled building" });
  if (labels) {
    [[0.148, "GANTT MODULES"], [0.475, "SPATIAL TRANSFORMATION"], [0.83, "ASSEMBLY"]].forEach(([f, t]) =>
      text(slide, t, { x: x + f * w - 1.2, y: y + h + 0.02, w: 2.4, h: 0.28, align: "center", fontSize: 10,
        bold: true, color: C.accent1, fontFace: THEME.headFontFace, charSpacing: 1 }));
  }
}
function arrow(slide, x1, y, x2) {
  slide.addShape(pres.shapes.LINE, { x: x1, y, w: x2 - x1, h: 0, objectName: name("arrow"),
    line: { color: C.accent1, width: 1.5, endArrowType: "triangle" } });
}

// ---------------------------------------------------------------- Speaker 1
pres.addSection({ title: "Ahmed Belahcen — Why and what" });

let s = pres.addSlide({ masterName: "PMI_COVER", sectionTitle: "Ahmed Belahcen — Why and what" });
s.addText("PMI Design Intelligence", { placeholder: "title" });
s.addText("See the construction impact of a design change, on any IFC model, inside Rhino and Grasshopper",
  { placeholder: "body" });
motif(s, 1.4, 1.95, 7.2, true);
text(s, "Ahmed Belahcen  ·  Chloe Hraibeh  ·  Nandini Rathod", { x: 0.6, y: 4.72, w: 5.6, h: 0.3,
  fontSize: 13, bold: true, color: C.accent2 });
text(s, "IAAC MaAI  ·  Final presentation  ·  9 December 2026", { x: 5.6, y: 4.72, w: 3.8, h: 0.3,
  fontSize: 11, color: "6A7194", align: "right" });
s.addNotes("AHMED (speaker 1). Introduce the team and the tool in one sentence: PMI Design Intelligence shows, while you design, what a change does to the rest of the building. It runs in Rhino 8 and Grasshopper and reads any IFC file.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Ahmed Belahcen — Why and what" });
s.addText("One edit changes more than what you touch", { placeholder: "title" });
const stats = [["1", "edit", "every column +100 mm on each side"],
               ["13", "elements affected", "6 columns directly, 7 beams indirectly"],
               ["+3.75 m³", "net concrete", "visible before coordination, not after"]];
stats.forEach(([big, label, sub], i) => {
  const x = 0.5 + i * 3.1;
  card(s, x, 1.45, 2.8, 2.6, C.background1);
  text(s, big, { x: x + 0.25, y: 1.65, w: 2.3, h: 1.0, fontSize: 40, bold: true,
    color: i === 1 ? C.accent2 : C.accent1, fontFace: THEME.headFontFace });
  text(s, label, { x: x + 0.25, y: 2.65, w: 2.3, h: 0.4, fontSize: 16, bold: true, color: C.text1 });
  text(s, sub, { x: x + 0.25, y: 3.1, w: 2.3, h: 0.8, fontSize: 13, color: "3D4566" });
  if (i < 2) arrow(s, x + 2.82, 2.75, x + 3.08);
});
text(s, "Designers see geometry. The knock-on effect on neighbouring elements and quantities usually appears late, in clash detection or estimation.",
  { x: 0.5, y: 4.35, w: 9.0, h: 0.6, fontSize: 14, color: C.text1 });
s.addNotes("AHMED (speaker 1). The problem: a designer widens columns. The edit looks local, but the beams framing into those columns lose volume, contacts move, and the concrete quantity changes. Today this surfaces late, in coordination or estimation. Our numbers on this slide come from the sample frame shown later in the demo.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Ahmed Belahcen — Why and what" });
s.addText("Objectives and goals", { placeholder: "title" });
const goals = [
  ["Make propagation visible", "Show what an edit does to the neighbours, element by element, while designing."],
  ["Work on the real model", "Any IFC2X3, IFC4 or IFC4X3 file, any length unit. No rebuilding of the building."],
  ["Support a decision", "Compare variants on explicit objectives and show the trade-off, not a black-box answer."],
  ["Stay transparent", "Every number traces to a mesh volume or an overlap. Every limit is stated."],
];
goals.forEach(([head, body], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.35 + Math.floor(i / 2) * 1.85;
  card(s, x, y, 4.4, 1.6, C.background1);
  badge(s, x + 0.25, y + 0.3, 0.6, i === 3 ? C.accent2 : C.accent1, String(i + 1), 18);
  text(s, head, { x: x + 1.05, y: y + 0.25, w: 3.15, h: 0.4, fontSize: 16, bold: true, color: C.text1 });
  text(s, body, { x: x + 1.05, y: y + 0.68, w: 3.15, h: 0.8, fontSize: 13, color: "3D4566" });
});
s.addNotes("AHMED (speaker 1). Four goals. One: make propagation visible. Two: work on the model the team already has, any IFC. Three: support a decision by comparing variants. Four: stay transparent, so a designer can trust and check every number.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Ahmed Belahcen — Why and what" });
s.addText("Three questions, three Grasshopper components", { placeholder: "title" });
const comps = [
  ["What changed?", "Design Impact Engine", "IFC · Selection · GrowMm", "Payload · Summary",
   "Edits the selection and classifies every element: direct, indirect, unchanged."],
  ["Where?", "Construction Impact Heatmap", "Payload · Mode · Highlight", "Legend",
   "Draws the real IFC meshes in the viewport, coloured by change, volume or contact."],
  ["Which trade-off?", "Multi-Objective Design Optimizer", "IFC · Selection · GrowValues · Run", "SelectedPayload · Table",
   "Evaluates variants, applies constraints, extracts the Pareto set. Deterministic, not ML."],
];
comps.forEach(([q, title, ins, outs, body], i) => {
  const x = 0.5 + i * 3.05;
  card(s, x, 1.3, 2.85, 3.7, C.background1);
  text(s, q, { x: x + 0.2, y: 1.45, w: 2.45, h: 0.45, fontSize: 18, bold: true, color: C.accent2,
    fontFace: THEME.headFontFace });
  text(s, title, { x: x + 0.2, y: 1.92, w: 2.45, h: 0.55, fontSize: 14, bold: true, color: C.accent1 });
  text(s, body, { x: x + 0.2, y: 2.5, w: 2.45, h: 1.1, fontSize: 12, color: C.text1 });
  card(s, x + 0.2, 3.65, 2.45, 1.2, C.accent3);
  text(s, [{ text: "In  ", options: { bold: true } }, { text: ins, options: { breakLine: true } },
           { text: "Out  ", options: { bold: true } }, { text: outs }],
    { x: x + 0.3, y: 3.72, w: 2.25, h: 1.06, fontSize: 11, color: C.text1, valign: "middle" });
});
s.addNotes("AHMED (speaker 1). The tool answers three questions with three components. The Engine answers what changed. The Heatmap answers where. The Optimizer answers which trade-off. We reduced each component to its essential ports: the Engine has only three inputs. The next three slides show each component as it looks on the canvas.");

// One slide per component: the real canvas capture on top, every port explained below.
function componentSlide(title, file, aspect, ins, outs, advanced, notes) {
  const sl = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Ahmed Belahcen — Why and what" });
  sl.addText(title, { placeholder: "title" });
  const h = Math.min(1.85, 9.0 / aspect), w = h * aspect, x = (10 - w) / 2;
  card(sl, x - 0.06, 1.09, w + 0.12, h + 0.12, C.background1);
  picture(sl, file, x, 1.15, h, aspect);
  const top = 1.15 + h + 0.2;
  const column = (x0, head, rows, fill) => {
    badge(sl, x0, top, 0.26, fill, head === "Inputs" ? "in" : "out", 7);
    text(sl, head, { x: x0 + 0.35, y: top, w: 3.0, h: 0.26, fontSize: 12, bold: true, color: fill, valign: "middle" });
    rows.forEach(([port, desc], i) => {
      const y = top + 0.34 + i * 0.3;
      text(sl, port, { x: x0, y, w: 1.4, h: 0.28, fontSize: 10, bold: true, color: C.accent1,
        fontFace: "Consolas", valign: "middle" });
      text(sl, desc, { x: x0 + 1.45, y, w: 3.05, h: 0.28, fontSize: 10.5, color: C.text1, valign: "middle" });
    });
    return top + 0.34 + rows.length * 0.3;
  };
  column(0.5, "Inputs", ins, C.accent1);
  const end = column(5.2, "Outputs", outs, C.accent2);
  text(sl, advanced, { x: 5.2, y: end + 0.05, w: 4.3, h: 0.26, fontSize: 9.5, italic: true, color: "6A7194",
    valign: "middle" });
  sl.addNotes(notes);
}

componentSlide("Design Impact Engine — what changed?", "component-engine.png", 1846 / 424,
  [["IFC", "Any .ifc path; empty = built-in sample frame"],
   ["Selection", "IfcColumn, IDs like C01, a GlobalId or all"],
   ["GrowMm", "Each side of the selection moves out by Δ mm"]],
  [["Payload", "Comparison + meshes, wired to the Heatmap"],
   ["Summary", "Net change, then the largest changes by ID"],
   ["Message bar", "Net +3.750 m³ | 6 direct | 7 indirect"]],
  "Advanced inputs (⊕): Revised · Axes · Types · Toolkit",
  "AHMED (speaker 1). This is the Engine as it sits on the canvas. Three inputs. IFC: any file path; left empty it uses our sample frame. Selection: what to edit, by IFC class, by readable ID such as C01, by GlobalId, or all. GrowMm: how far each side moves out. Two outputs: Payload, the full comparison with meshes that feeds the Heatmap, and Summary, the readable report. The message bar gives the answer at a glance: net plus 3.75 cubic metres, 6 direct, 7 indirect. Advanced inputs, such as a second Revised IFC for two-file comparison, are hidden until needed.");

componentSlide("Construction Impact Heatmap — where?", "component-heatmap.png", 1496 / 401,
  [["Payload", "From the Engine or Optimizer (Stream Filter)"],
   ["Mode", "0 change · 1–2 volume · 3–4 Δ net · 5 contacts"],
   ["Highlight", "IDs to outline in yellow, e.g. C01"]],
  [["Legend", "Legend text, also drawn in the viewport"],
   ["Viewport", "IFC meshes, labels, contact rings, no bake"]],
  "Advanced: Filter · Transparency · ShowLabels · Palette",
  "AHMED (speaker 1). The Heatmap takes the Payload, coming from the Engine or from the Optimizer through a Stream Filter. Mode picks the colouring: 0 is the change classification, 1 and 2 gross and net volume, 3 and 4 the net change, 5 the contacts. Highlight outlines any element by its ID. The visible output is the viewport itself: a display conduit draws the real IFC meshes, labels and contact rings without baking anything. The Legend output gives the same legend as text.");

componentSlide("Multi-Objective Design Optimizer — which trade-off?", "component-optimizer.png", 1916 / 595,
  [["IFC", "Same as the Engine"],
   ["Selection", "Elements whose size varies"],
   ["GrowValues", "Sizes to test, in mm (up to 12)"],
   ["Run", "Toggle or button: evaluates every variant"],
   ["SelectedScenario", "Index of the variant to send out"]],
  [["Table", "One line per variant, Pareto flagged"],
   ["SelectedPayload", "Chosen variant, for the Heatmap"],
   ["Summary", "Counts, objectives, what is not evaluated"]],
  "Advanced: Objectives · Constraints · Axes · Types",
  "AHMED (speaker 1). The Optimizer reads the same IFC and Selection, plus a list of sizes to test: here 0, 50, 100 and 150 millimetres. Run evaluates every variant with the same engine. The Table lists each variant with its objectives, by default net concrete added, to minimise, and column plan area, to maximise, and flags the Pareto set. SelectedScenario sends one variant to the Heatmap. Objectives and constraints are advanced inputs. Then hand over to Chloe for the architecture.");

// ---------------------------------------------------------------- Speaker 2
pres.addSection({ title: "Chloe Hraibeh — How it works" });

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Chloe Hraibeh — How it works" });
s.addText("System architecture", { placeholder: "title" });
const steps = [
  ["IFC file", "any schema, any unit", "your model"],
  ["Load", "ifcopenshell → world meshes in metres, IDs C01, W12", "load()"],
  ["Grow", "selection moves out by Δ mm in plan", "grow()"],
  ["Evaluate", "mesh volumes, voxel overlaps, contacts", "evaluate()"],
  ["Compare", "direct / indirect / unchanged, net Δ", "compare()"],
];
steps.forEach(([head, body, file], i) => {
  const x = 0.5 + i * 1.84;
  card(s, x, 1.35, 1.6, 1.75, i === 0 ? C.accent3 : C.background1);
  text(s, head, { x: x + 0.12, y: 1.45, w: 1.36, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
  text(s, body, { x: x + 0.12, y: 1.85, w: 1.36, h: 0.85, fontSize: 11, color: C.text1 });
  text(s, file, { x: x + 0.12, y: 2.72, w: 1.36, h: 0.3, fontSize: 9, color: "6A7194", fontFace: "Courier New" });
  if (i < 4) arrow(s, x + 1.62, 2.22, x + 1.82);
});
s.addShape(pres.shapes.LINE, { x: 8.15, y: 3.1, w: 0, h: 0.45, objectName: name("arrow"),
  line: { color: C.accent1, width: 1.5, endArrowType: "triangle" } });
card(s, 5.65, 3.6, 3.85, 1.35, C.accent1);
text(s, "Heatmap · Rhino display conduit", { x: 5.8, y: 3.7, w: 3.55, h: 0.4, fontSize: 14, bold: true, color: C.background1 });
text(s, "Payload JSON → meshes, labels, rings and legend drawn in the viewport. No Custom Preview needed.",
  { x: 5.8, y: 4.1, w: 3.55, h: 0.8, fontSize: 11, color: C.background1 });
card(s, 0.5, 3.6, 4.9, 1.35, C.background1);
text(s, "Optimizer loop", { x: 0.65, y: 3.7, w: 4.6, h: 0.4, fontSize: 14, bold: true, color: C.accent2 });
text(s, "For each GrowValue: grow → evaluate → compare. Keep variants that meet the constraints, rank them on the objectives, and send the selected one to the Heatmap.",
  { x: 0.65, y: 4.1, w: 4.6, h: 0.8, fontSize: 11, color: C.text1 });
s.addNotes("CHLOE (speaker 2). The architecture is a pipeline. ifcopenshell turns the IFC into triangle meshes in world coordinates, in metres, and we give each element a readable ID. The selection is grown by delta millimetres. Evaluate computes exact mesh volumes and samples overlaps. Compare classifies each element. The payload goes to the Heatmap, which draws directly in the viewport through a display conduit. The Optimizer repeats the same pipeline for several values. Thin Grasshopper scripts, all logic in a Python toolkit that is tested outside Rhino too.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Chloe Hraibeh — How it works" });
s.addText("How the numbers are computed", { placeholder: "title" });
const classes = [
  [C.accent2, "Direct", "The element's own geometry was edited."],
  [C.accent5, "Indirect", "Same geometry, but its net volume changed because a neighbour now overlaps it."],
  [C.accent6, "Unchanged", "Nothing changed for this element."],
];
text(s, "Gross volume = exact volume of the closed IFC mesh. Net volume = gross minus the overlaps it loses to higher-priority neighbours.",
  { x: 0.5, y: 1.2, w: 4.6, h: 0.85, fontSize: 13, color: C.text1 });
classes.forEach(([fill, head, body], i) => {
  const y = 2.2 + i * 0.95;
  badge(s, 0.5, y, 0.55, fill, "", 12);
  text(s, head, { x: 1.25, y, w: 3.8, h: 0.32, fontSize: 15, bold: true, color: C.text1 });
  text(s, body, { x: 1.25, y: y + 0.32, w: 3.8, h: 0.55, fontSize: 12, color: "3D4566" });
});
text(s, "Who keeps an overlap", { x: 5.5, y: 1.2, w: 4.0, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
["Footing · Slab", "Column · Pile", "Wall", "Beam", "Other"].forEach((label, i) => {
  const w = 4.0 - i * 0.55;
  card(s, 5.5, 1.7 + i * 0.6, w, 0.48, i === 0 ? C.accent1 : C.accent3);
  text(s, label, { x: 5.65, y: 1.7 + i * 0.6, w: w - 0.3, h: 0.48, fontSize: 13, bold: i === 0,
    color: i === 0 ? C.background1 : C.text1, valign: "middle" });
});
text(s, "Overlaps sampled on a 2 cm voxel lattice. Ties go to the first ID.",
  { x: 5.5, y: 4.75, w: 4.0, h: 0.35, fontSize: 11, color: "6A7194" });
s.addNotes("CHLOE (speaker 2). Gross volume is exact. Where two elements overlap, the higher-priority one keeps the shared volume: footings and slabs first, then columns, walls, beams. That is why widening a column makes the beams lose net volume: they become indirect. Overlaps are sampled on a 2 centimetre voxel lattice, which is exact for rectangular elements aligned with the axes and approximate otherwise.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Chloe Hraibeh — How it works" });
s.addText("Check on a sample frame: columns +100 mm", { placeholder: "title" });
picture(s, "crop-frame-classification.png", 0.5, 1.25, 3.75, 1.515);
text(s, "+3.750 m³", { x: 6.4, y: 1.3, w: 3.1, h: 0.8, fontSize: 36, bold: true, color: C.accent1,
  fontFace: THEME.headFontFace });
text(s, "net concrete, whole frame", { x: 6.4, y: 2.05, w: 3.1, h: 0.3, fontSize: 13, color: "3D4566" });
text(s, [
  { text: "6 columns direct: +0.660 m³ each", options: { bullet: true, breakLine: true } },
  { text: "7 beams indirect: −0.030 m³ each", options: { bullet: true, breakLine: true } },
  { text: "Slab unchanged, contact changed", options: { bullet: true } }],
  { x: 6.4, y: 2.5, w: 3.1, h: 1.05, fontSize: 12, color: C.text1, paraSpaceAfter: 4 });
card(s, 6.4, 3.7, 3.1, 1.3, C.accent3);
text(s, [{ text: "Hand check", options: { bold: true, breakLine: true } },
         { text: "(0.6² − 0.4²) × 3.3 = 0.660", options: { breakLine: true } },
         { text: "2 × 0.1 × 0.3 × 0.5 = 0.030" }],
  { x: 6.55, y: 3.8, w: 2.8, h: 1.1, fontSize: 12, color: C.text1, valign: "middle" });
s.addNotes("CHLOE (speaker 2). We validated the engine on a sample frame we generated as IFC. Growing the 400 millimetre columns to 600 adds 0.660 cubic metres each. Each beam loses 0.030 because the wider column occupies 100 more millimetres at both ends. The tool matches the hand calculation exactly. Hand over to Nandini.");

// ---------------------------------------------------------------- Speaker 3
pres.addSection({ title: "Nandini Rathod — Demo, limits" });

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Nandini Rathod — Demo, limits" });
s.addText("Any IFC: a real duplex house", { placeholder: "title" });
const w1 = picture(s, "crop-duplex-slab-s11.png", 0.5, 1.25, 3.0, 1.067);
picture(s, "crop-duplex-s11-affected-only.png", 0.5 + w1 + 0.3, 1.25, 3.0, 1.337);
text(s, "Whole model", { x: 0.5, y: 4.3, w: w1, h: 0.3, fontSize: 11, color: "6A7194" });
text(s, "Filtered to the changed elements", { x: 0.8 + w1, y: 4.3, w: 4.0, h: 0.3, fontSize: 11, color: "6A7194" });
text(s, [
  { text: "IFC2X3 from another authoring tool, 97 structural elements read in about 6 s.", options: { breakLine: true } },
  { text: "Floor slab S11 extended by 100 mm: 1 direct, 9 indirect (2 beams, 1 member, 6 walls), net +0.488 m³." }],
  { x: 0.5, y: 4.6, w: 9.0, h: 0.55, fontSize: 12, color: C.text1 });
s.addNotes("NANDINI (speaker 3). The same components on a real building: a duplex house exported to IFC2X3. Nothing was rebuilt. The tool reads 97 structural elements in about six seconds. We extend one floor slab by 100 millimetres: one element changes directly, nine are affected indirectly, two beams, a member and six walls that give part of their volume to the slab. We can also compare two IFC revisions directly, matched by GlobalId.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Nandini Rathod — Demo, limits" });
s.addText("Optimizer: the trade-off made explicit", { placeholder: "title" });
const cats = ["+0 mm", "+50 mm", "+100 mm", "+150 mm"];
const chartBase = {
  x: 0.5, y: 1.3, w: 4.3, h: 2.9, barDir: "col", showValue: true, dataLabelPosition: "outEnd",
  dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: "3D4566", valAxisLabelColor: "3D4566", catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
  valGridLine: { color: "E5E7EB", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
  showTitle: true, titleFontSize: 13, titleColor: HEX.dk1,
};
s.addChart(pres.charts.BAR, [{ name: "Net concrete added (m³)", labels: cats, values: [0, 1.677, 3.75, 6.219] }],
  Object.assign({}, chartBase, { title: "Net concrete added (m³) · minimise", chartColors: [HEX.accent2],
    dataLabelFormatCode: "0.00", objectName: name("chart") }));
s.addChart(pres.charts.BAR, [{ name: "Column plan area (m²)", labels: cats, values: [0.96, 1.5, 2.16, 2.94] }],
  Object.assign({}, chartBase, { x: 5.2, title: "Column plan area (m²) · maximise", chartColors: [HEX.accent1],
    dataLabelFormatCode: "0.00", objectName: name("chart") }));
text(s, "All four variants are on the Pareto front: more section always costs more concrete. The tool does not hide that choice. It shows it, and sends any variant back to the Heatmap.",
  { x: 0.5, y: 4.35, w: 9.0, h: 0.7, fontSize: 13, color: C.text1 });
s.addNotes("NANDINI (speaker 3). The Optimizer evaluates four column sizes on the same IFC. Each variant is a full evaluation. Concrete goes up, plan area goes up: none dominates another, so all four are Pareto. This is deterministic exploration, not machine learning. Plan area is only a size proxy, not structural capacity.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Nandini Rathod — Demo, limits" });
s.addText("The tool in use", { placeholder: "title" });
const cover = require("fs").readFileSync(FIG + "demo-cover.png").toString("base64");
s.addMedia({ type: "video", path: REPO + "/docs/demo.mp4", x: 0.5, y: 1.3, w: 5.8, h: 3.2625,
  cover: "data:image/png;base64," + cover, objectName: name("demo-video") });
text(s, "Demo video · 1 min 37 s", { x: 6.55, y: 1.3, w: 2.95, h: 0.45, fontSize: 16, bold: true, color: C.accent1 });
text(s, [
  { text: "Sample frame: columns +100 mm", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Heatmap: classes, Mode 3, highlight", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Real duplex IFC: slab S11 +100 mm", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Optimizer: four variants, Pareto", options: { bullet: { type: "number" }, breakLine: true } },
  { text: "Limits", options: { bullet: { type: "number" } } }],
  { x: 6.55, y: 1.85, w: 2.95, h: 2.2, fontSize: 13, color: C.text1, paraSpaceAfter: 6, valign: "top" });
text(s, "Captured from Rhino 8 and Grasshopper running the V05 definition. Also in the repo: docs/demo.mp4.",
  { x: 6.55, y: 4.1, w: 2.95, h: 0.8, fontSize: 11, color: "6A7194" });
s.addNotes("NANDINI (speaker 3). Click the video to play it (1 min 37 s, captions, no sound). Narrate over it: sample frame, Engine, Heatmap, the real duplex IFC, then the Optimizer. If the video fails, run the live demo from PMI_Design_Intelligence_V05.gh following docs/video-script.md.");

s = pres.addSlide({ masterName: "PMI_LIGHT", sectionTitle: "Nandini Rathod — Demo, limits" });
s.addText("Limits of the tool", { placeholder: "title" });
card(s, 0.5, 1.25, 4.4, 3.8, C.accent3);
card(s, 5.1, 1.25, 4.4, 3.8, C.accent4);
text(s, "What it is", { x: 0.7, y: 1.4, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: C.accent1 });
text(s, [
  { text: "Geometric propagation: volumes, overlaps, contacts", options: { bullet: true, breakLine: true } },
  { text: "Exact gross volumes from closed IFC meshes", options: { bullet: true, breakLine: true } },
  { text: "Exact growth for axis-aligned rectangular elements", options: { bullet: true, breakLine: true } },
  { text: "Two-file comparison by GlobalId", options: { bullet: true, breakLine: true } },
  { text: "Tested on the sample frame and one real duplex", options: { bullet: true } }],
  { x: 0.7, y: 1.85, w: 4.0, h: 3.0, fontSize: 13, color: C.text1, paraSpaceAfter: 6, valign: "top" });
text(s, "What it is not", { x: 5.3, y: 1.4, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
text(s, [
  { text: "No cost, carbon, duration, structural or reinforcement check", options: { bullet: true, breakLine: true } },
  { text: "'Feasible' = geometric constraints met, not structurally valid", options: { bullet: true, breakLine: true } },
  { text: "Overlaps sampled (a few % error), contacts from bounding boxes", options: { bullet: true, breakLine: true } },
  { text: "Growth approximate for rotated or curved elements", options: { bullet: true, breakLine: true } },
  { text: "Thousands of elements can take minutes; proxies need the Types input", options: { bullet: true } }],
  { x: 5.3, y: 1.85, w: 4.0, h: 3.0, fontSize: 13, color: C.text1, paraSpaceAfter: 6, valign: "top" });
s.addNotes("NANDINI (speaker 3). Be explicit about limits. The tool is geometric: it does not estimate cost, carbon or duration, and it does not check structure or reinforcement. Feasible only means the geometric constraints are met. Overlaps are sampled and contacts are approximated with bounding boxes. Growth is exact for rectangular axis-aligned elements. Large models are slower, and many downloaded IFCs label elements as proxies.");

s = pres.addSlide({ masterName: "PMI_COVER", sectionTitle: "Nandini Rathod — Demo, limits" });
s.addText("Thank you", { placeholder: "title" });
motif(s, 1.4, 2.15, 7.2, false);
text(s, "Questions welcome", { x: 0.6, y: 4.65, w: 8.8, h: 0.4, fontSize: 18, bold: true, color: C.accent2 });
s.addText([{ text: "github.com/iaac-maai/PMI-Design-Intelligence",
             options: { hyperlink: { url: "https://github.com/iaac-maai/PMI-Design-Intelligence" }, breakLine: true } },
           { text: "Repository · documentation · demo video · sample IFC" }], { placeholder: "body" });
s.addNotes("NANDINI (speaker 3). Close: the repository contains the Grasshopper definition, the toolkit, the documentation, the sample IFC and the video. Open for questions. Next steps we would take: cost and carbon factors per material, exact contact faces, and faster pair search for large models.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
