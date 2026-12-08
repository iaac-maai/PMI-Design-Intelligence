# Demo video script (about 3 minutes)

Record the Rhino window with Grasshopper docked on the right, at 1920 × 1080. Use the OBS display capture or the Windows Snipping Tool video recorder. The voice-over is in *italics*. Each action is one click or one keystroke.

## Before recording (not filmed)

1. Open Rhino 8, run `Grasshopper`, then open `grasshopper/PMI_Design_Intelligence_V05.gh`.
2. Check the starting state:
   - the IFC panel is empty;
   - Selection is `IfcColumn`;
   - GrowMm is `0`;
   - the Stream Filter gate is `False` (0);
   - Run is `False`;
   - Mode is `0`;
   - Highlight is empty.
3. Copy the duplex path to the clipboard: `...\PMI ai\models\original.ifc`.
4. Use the Perspective view in Shaded mode. Hide the Rhino command history.
5. Do a full run-through once, so that ifcopenshell and the IFC files are already loaded and nothing waits during the recording.

## Scene 1 — The problem (0:00–0:20)

| Action | Voice-over |
|---|---|
| Show the sample frame in the viewport, with every element green | *A small design edit, such as a wider column, changes more than the element you touch. Beams lose volume, contacts move, quantities shift. PMI Design Intelligence makes that visible inside Rhino, on any IFC model.* |

## Scene 2 — Engine: what changed? (0:20–0:55)

| Action | Voice-over |
|---|---|
| Point at the Engine's three inputs: IFC, Selection, GrowMm | *The Design Impact Engine takes an IFC file, a selection and a growth in millimetres.* |
| Drag the GrowMm slider from 0 to **100** | *We grow every column by 100 millimetres on each side.* |
| Hover over the Engine's message bar: `Net +3.750 m³ \| 6 direct \| 7 indirect` | *Six columns changed directly. Seven beams changed indirectly: the wider columns now occupy part of their volume. The slab is unchanged.* |
| Open the Summary panel | *Every number traces back to a mesh volume: plus 0.660 cubic metres per column, minus 0.030 per beam. This matches the hand calculation.* |

## Scene 3 — Heatmap: where did it change? (0:55–1:35)

| Action | Voice-over |
|---|---|
| Orbit the viewport slowly | *The Construction Impact Heatmap draws the real IFC meshes. Red is direct, amber is indirect, green is unchanged. The blue rings mark changed contacts.* |
| Set **Mode** to `3` | *Mode 3 shows the signed change in net volume for each element.* |
| Type `C01` in Highlight | *We can outline any element by its ID.* |
| Clear Highlight and set Mode back to `0` | |

## Scene 4 — Any IFC: a real building (1:35–2:15)

| Action | Voice-over |
|---|---|
| Paste the duplex path into the IFC panel | *Now a real building: a duplex exported to IFC2X3 from another authoring tool.* |
| Wait for the view to frame the house | *The tool reads 97 structural elements and frames them automatically.* |
| Type `S11` in Selection and set GrowMm to `100` | *We extend one floor slab, S11, by 100 millimetres on every edge. One element is edited directly. Nine are affected indirectly: two beams, a member and six walls now give part of their volume to the slab.* |
| Open the Summary panel: `1 direct \| 9 indirect`, net +0.488 m³ | *The Summary ranks the largest changes. Each element keeps its IFC GlobalId.* |
| Clear the IFC panel to return to the sample frame, and set GrowMm back to `0` | |

## Scene 5 — Optimizer: which trade-off? (2:15–2:45)

| Action | Voice-over |
|---|---|
| Point at GrowValues `0, 50, 100, 150` | *The optimizer evaluates four column sizes on the same model.* |
| Click **Run** | *Each variant is a full evaluation. This is deterministic exploration, not machine learning.* |
| Open the Table panel | *More section means more concrete. All four sit on the Pareto front, so the choice is a design decision, and the tool makes the trade-off explicit.* |
| Choose `#2 grow 100 mm` in SelectedScenario and set the gate to `1` | *Any variant can be sent back to the Heatmap.* |

## Scene 6 — Limits (2:45–3:00)

| Action | Voice-over |
|---|---|
| Show the README Limits section, or the closing slide | *The results are geometric only: no cost, carbon or structural check. Overlaps are sampled, and growth is exact only for rectangular elements aligned with the axes. Feasible means geometrically feasible.* |

## After recording

- Trim the start and end, add the title card "PMI Design Intelligence", and export as MP4 at 1080p.
- Save it as `docs/demo.mp4`. If it is over 50 MB, upload it to YouTube or Vimeo and link it in the README.
