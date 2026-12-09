<p align="left"><img src="docs/brand/pmi-logo.svg" alt="PMI logo" width="200"></p>

# PMI Design Intelligence

A Rhino 8 / Grasshopper tool that shows the construction impact of a design change on **any IFC model**:

1. **Design Impact Engine** — *what changed?* Edit a selection of elements (for example, enlarge every column by 100 mm). The engine classifies every element as **direct**, **indirect** or **unchanged** and computes gross and net concrete volumes.
2. **Construction Impact Heatmap** — *where did it change?* Draws the real IFC meshes in the Rhino viewport, coloured by change, volume or contact. Labels and a legend are included.
3. **Multi-Objective Design Optimizer** — *which trade-off?* Evaluates several variants, keeps those that meet geometric constraints and extracts the Pareto set. The exploration is deterministic. It is not machine learning.

**Demo video:** [docs/demo.mp4](docs/demo.mp4) (1 min 37 s, captions, captured from Rhino 8 running the V05 definition).

**Motion overview:** [docs/pmi-impact-motion.mp4](docs/pmi-impact-motion.mp4) (68 s, brand colours, explains the impact of the three components and how they run on Hops).

**Interactive presentation:** [site/](site/) is a one-page site with sliders, orbiting models and a clickable Pareto chart. From the repository folder run `python -m http.server 8080` and open http://localhost:8080/site/.

> Research prototype. Results are **geometric only**: no cost, carbon, structural or reinforcement validation. See [Limits](#limits).

## Objectives

- Make the knock-on effect of a design edit visible while designing, not after coordination.
- Work on the model the team already has: any IFC2X3, IFC4 or IFC4X3 file, in any length unit.
- Stay transparent: every number can be traced to a mesh volume or an overlap, and every limit is stated.

## System architecture

```mermaid
flowchart LR
  IFC["IFC file(s)"] --> L["ifc_impact.load<br/>ifcopenshell → world meshes (m)<br/>readable IDs C01, B03, W12"]
  L --> G["grow<br/>selected elements +Δ mm"]
  L --> EV0["evaluate baseline"]
  G --> EV1["evaluate revision"]
  EV0 --> C["compare<br/>direct / indirect / unchanged<br/>net volume, contacts"]
  EV1 --> C
  C -->|Payload JSON| H["Heatmap<br/>rhino_preview display conduit"]
  L --> O["Optimizer<br/>variants → constraints → Pareto"]
  O -->|SelectedPayload| H
  H --> V["Rhino viewport<br/>meshes, labels, legend"]
```

| Layer | Files | Role |
|---|---|---|
| Grasshopper components | [components/](components/) | Thin Python 3 scripts: read inputs, call the toolkit, report errors in plain English |
| Hops server (V06) | [hops/pmi_hops.py](hops/pmi_hops.py) | The same three components as Hops endpoints: Grasshopper calls a local CPython server |
| Toolkit | [toolkit/ifc_impact.py](toolkit/ifc_impact.py) | IFC loading, element growth, mesh volumes, voxel-sampled overlaps, contacts, variants and Pareto |
| | [toolkit/design_impact.py](toolkit/design_impact.py) | Comparison rows and payload schema `pmi.design_geometry.v1` |
| | [toolkit/construction_heatmap.py](toolkit/construction_heatmap.py) | Payload validation, colour modes and legend |
| | [toolkit/rhino_preview.py](toolkit/rhino_preview.py) | Display conduit that draws in the viewport without Custom Preview components |
| Sample | [toolkit/samples/](toolkit/samples/) | `pmi_test_frame.ifc`: a 2 × 1 bay concrete frame, plus the script that builds it |

### How the numbers are computed

- **Gross volume**: the exact volume of each closed IFC mesh.
- **Net volume**: where two elements overlap, the higher-priority element keeps the shared volume. The priority order is **footing / slab > column > wall > beam > other**, and ties go to the first ID. Overlaps are sampled on a voxel lattice (2 cm, coarser for large regions).
- **Direct**: the element's geometry was edited. **Indirect**: its geometry is the same, but its net volume changed because a neighbour now overlaps it. **Contact changed**: the bounding-box contact with a neighbour changed.
- **Two-file mode**: elements are matched by GlobalId, and **added** and **removed** elements are reported.

## The three components

Each component is a Grasshopper Python 3 script with only its essential ports. Advanced ports stay hidden until you add them: zoom in on the component, click **⊕** and type the exact name. The [component guide](docs/component-wiring.md) lists every advanced option.

### 1. Design Impact Engine: *what changed?*

![Design Impact Engine on the Grasshopper canvas: an empty IFC panel (sample frame), Selection IfcColumn, GrowMm slider at 100, and the Summary panel](docs/figures/v05/component-engine.png)

The Engine reads an IFC file, enlarges the selected elements and compares the result with the original. Every element is classified as **direct** (its geometry was edited), **indirect** (same geometry, but its net volume changed because a neighbour now overlaps it) or **unchanged**.

| | Port | What it does |
|---|---|---|
| **Input** | `IFC` | Path to any `.ifc` file. Left empty, the built-in sample frame is used. |
| **Input** | `Selection` | What to edit: an IFC class (`IfcColumn`), readable IDs (`C01, W12`), a GlobalId, or `all`. |
| **Input** | `GrowMm` | Each side of the selection moves outwards by this many millimetres in plan. Negative values make elements thinner. |
| **Output** | `Payload` | The full comparison with meshes (JSON, `pmi.design_geometry.v1`). Wire it to the Heatmap. |
| **Output** | `Summary` | A readable report: source file, element count, net change, counts per class and the largest changes by ID. |
| | Message bar | The answer at a glance, e.g. `Net +3.750 m³ \| 6 direct \| 7 indirect`. |

Advanced inputs: `Revised` (compare two IFC files by GlobalId), `Axes` (`xyz` also grows the height), `Types`, `Toolkit`.

### 2. Construction Impact Heatmap: *where did it change?*

![Construction Impact Heatmap on the Grasshopper canvas: Payload from the Stream Filter, the Mode slider, the Highlight panel, and the Legend panel](docs/figures/v05/component-heatmap.png)

The Heatmap draws the real IFC meshes in the Rhino viewport, coloured by change, volume or contact, with labels and a legend. It uses a display conduit, so nothing is baked and the Grasshopper preview stays off.

| | Port | What it does |
|---|---|---|
| **Input** | `Payload` | From `Engine.Payload`, or from `Optimizer.SelectedPayload` through a Stream Filter. |
| **Input** | `Mode` | `0` change classification · `1` gross volume · `2` net volume · `3` net change · `4` net change % · `5` contacts. |
| **Input** | `Highlight` | IDs to outline in yellow, e.g. `C01`. Unknown IDs only give a warning. |
| **Output** | `Legend` | The legend as text. The same legend is drawn in the viewport. |
| | Viewport | Coloured meshes, element labels and blue rings on changed contacts. The view frames a newly loaded IFC automatically. |

Advanced inputs: `Filter`, `Transparency`, `ShowLabels`, `ShowLegend`, `ShowContacts`, `ShowBaseline`, `Palette`. Advanced outputs give the geometry, colours and labels for baking.

### 3. Multi-Objective Design Optimizer: *which trade-off?*

![Multi-Objective Design Optimizer on the Grasshopper canvas: Selection, GrowValues 0, 50, 100, 150, the Run toggle, the SelectedScenario list, and the Table and Summary panels](docs/figures/v05/component-optimizer.png)

The Optimizer evaluates several sizes of the same selection with the Engine, keeps the variants that meet the geometric constraints and marks the Pareto set. The exploration is deterministic. It is not machine learning.

| | Port | What it does |
|---|---|---|
| **Input** | `IFC` | Same as the Engine. Empty means the sample frame. |
| **Input** | `Selection` | The elements whose size varies. |
| **Input** | `GrowValues` | Sizes to test, in mm (at most 12), e.g. `0, 50, 100, 150`. |
| **Input** | `Run` | Button or Toggle. A rising edge evaluates every variant. |
| **Input** | `SelectedScenario` | Index of the feasible variant to send to `SelectedPayload`. |
| **Output** | `Table` | One line per variant with its objectives and a Pareto flag, e.g. `#2 \| grow +100 mm \| net_delta_m3=3.75 \| plan_area_m2=2.16 \| Pareto`. |
| **Output** | `SelectedPayload` | The comparison for the chosen variant. Wire it to the Heatmap. |
| **Output** | `Summary` | Counts, objectives, the selected variant, and what is *not* evaluated (cost, carbon, structure). |

Advanced inputs: `Objectives` (default: minimise `net_delta_m3`, maximise `plan_area_m2`), `Constraints` (e.g. `{"indirect": {"max": 4}}`), `Axes`, `Types`, `Toolkit`.

## How the components evolved: V03 → V05 → V06

The three components went through three stages. The port counts are the visible inputs and outputs of the three components together.

| | V03: first version | V05: simplified | V06: Hops |
|---|---|---|---|
| Ports | **24 inputs · 33 outputs** | **11 inputs · 6 outputs** (extra ports hidden behind ⊕) | **16 inputs · 13 outputs** |
| Model | Parametric frame generated from column sliders and JSON parameters | Any IFC file (IFC2X3, IFC4, IFC4X3) | Any IFC file |
| Toolkit | Path typed by hand on every component | Found automatically next to the `.gh` file | Runs inside a local Python server |
| Heatmap | 11 inputs, 13 outputs, 4 Custom Previews to wire | Draws in the viewport itself (display conduit) | Returns coloured meshes for one Custom Preview |
| Code on the canvas | Python 3 script components | Python 3 script components | None: three Hops components call `hops/pmi_hops.py` |
| Definition | [V03](grasshopper/PMI_Design_Intelligence_V03.gh) | [V05](grasshopper/PMI_Design_Intelligence_V05.gh) | [V06](grasshopper/PMI_Design_Intelligence_V06_Hops.gh) |

The Heatmap at each stage:

| V03 | V05 | V06 (Hops) |
|---|---|---|
| ![V03 Heatmap: 11 inputs and 13 outputs](docs/figures/construction-heatmap-canvas.png) | ![V05 Heatmap: 3 inputs and 1 output](docs/figures/v05/component-heatmap.png) | ![V06 Heatmap as a Hops component](docs/figures/v06/component-heatmap.png) |

V05 removed most of the ports: one IFC path, a selection and a growth value replace the frame parameters, and the Heatmap draws its own preview. V06 moves the code off the canvas into a Hops server. Hops needs every input wired and returns geometry rather than drawing it, so V06 has a few more ports than V05.

## Hops version (V06)

The three components also run as **Hops** components. Each Hops component calls a local Python server, [hops/pmi_hops.py](hops/pmi_hops.py), which runs the same toolkit and gives the same numbers.

![V06: the Hops Heatmap result in Rhino](docs/figures/v06/hops-viewport.png)

1. `python -m pip install -r hops/requirements.txt`
2. `python hops/pmi_hops.py`: keep this window open.
3. Open [grasshopper/PMI_Design_Intelligence_V06_Hops.gh](grasshopper/PMI_Design_Intelligence_V06_Hops.gh) in Rhino 8 with Hops installed.

Endpoints: `/pmi/engine`, `/pmi/heatmap` and `/pmi/optimizer` on `http://127.0.0.1:5000`. See [hops/README.md](hops/README.md) for the inputs and outputs.

## Install

1. Download or clone this repository and keep the folder structure. The `.gh` file finds `toolkit/` by itself.
2. Open [grasshopper/PMI_Design_Intelligence_V05.gh](grasshopper/PMI_Design_Intelligence_V05.gh) in Rhino 8.
3. On the first run, Rhino installs **ifcopenshell** into its Python 3 environment, from the `# r: ifcopenshell==0.8.4.post1` line at the top of each script. This needs network access once.

## Quick start (sample frame)

1. Open the V05 definition. With nothing connected to **IFC**, the engine uses the sample frame.
2. **Selection** = `IfcColumn`, **GrowMm** slider = `100`.
3. The Engine reports `Net +3.750 m³ | 6 direct | 7 indirect`. The Heatmap colours the columns red (direct), the beams amber (indirect) and the slab green (unchanged).
4. Set **Mode** to `3` to see the signed net-volume change per element.
5. On the Optimizer, press **Run** and pick a variant with **SelectedScenario**. Set the Stream Filter gate to `1` to show it on the Heatmap.

## Use your own IFC

1. Connect a **File Path** parameter (Params → Primitive), or paste the full path into the panel wired to **IFC**.
2. Type what to edit in **Selection**:
   - an IFC class (`IfcColumn`, `IfcBeam`, `IfcWall`, `IfcSlab`);
   - IDs read from the Summary (`C01, C02`, `W12`);
   - a GlobalId;
   - or `all`.
3. Move **GrowMm**: every side of the selection moves outwards by this distance in plan. Negative values make the elements thinner.
4. To compare two revisions instead, add the advanced input **Revised** (zoom in, click ⊕, type `Revised`) and connect the second IFC.

The [component guide](docs/component-wiring.md) lists every port, its default and the advanced options.

## Verified results

| Case | Result |
|---|---|
| Sample frame, `IfcColumn` +100 mm | Net **+3.750 m³**: 6 columns direct (+0.660 m³ each), 7 beams indirect (−0.030 m³ each), slab unchanged |
| Hand check of the same case | (0.6² − 0.4²) × 3.3 = 0.660 m³ per column; 2 × 0.1 × 0.3 × 0.5 = 0.030 m³ per beam |
| Optimizer, GrowValues `0, 50, 100, 150` | +0 / +1.677 / +3.750 / +6.219 m³, all four on the Pareto front (volume against column plan area) |
| Duplex house IFC (IFC2X3), `IfcWall` +50 mm | 97 elements read, net +41.629 m³, about 6 s |
| Duplex original against revised (two-file mode) | 10 direct (7 footings, 2 slabs, 1 wall), 23 indirect walls |
| Rhino 8 Python (ifcopenshell 0.8.4) and CPython 3.12 (ifcopenshell 0.9.0) | Identical results |

## Limits

- **Geometry only.** There is no cost, carbon, duration, structural capacity or reinforcement check. "Feasible" in the Optimizer means the geometric constraints are met, not that the design is structurally valid.
- **Overlap sampling.** Overlaps are sampled on a voxel lattice, so they carry an error of a few percent of the overlap volume. The error is zero for axis-aligned rectangular elements such as the sample frame.
- **Growth is a scaling about the element's centre along the world axes.** It is exact for axis-aligned rectangular elements and approximate for rotated or curved ones.
- **Contacts** are bounding-box indicators, not exact contact faces.
- **Overlaps are counted pair by pair.** Where three elements overlap, the shared volume may be subtracted twice, though net volume never goes below zero.
- **Elements without a closed solid** (surfaces, open meshes) are skipped and counted in a remark. Elements exported as `IfcBuildingElementProxy` are only read if you add that class to the advanced **Types** input.
- **Scale.** Every pair of nearby elements is tested, so models with thousands of elements can take minutes. About 100 structural elements take around 6 s.
- **Matching across files** depends on GlobalIds staying stable between exports.

## Repository layout

```
components/    Grasshopper Python 3 scripts (V05) and the matching .ghuser objects
toolkit/       Python toolkit used by the components, plus samples/
grasshopper/   PMI_Design_Intelligence_V06_Hops.gh (Hops), V05.gh (script components), V04 and V03 (fallback)
hops/          Hops server: pmi_hops.py exposes the three components as Hops endpoints
ifc/           Separate IFC revision viewer (change detection, mesh export, bake)
docs/          Component guide, demo video, video script, figures, the PMI logo (docs/brand/) and the final presentation (docs/presentation/)
```

To add the components to the Grasshopper toolbar, copy the three `.ghuser` files from `components/` into Grasshopper's User Objects folder (File → Special Folders → User Object Folder). They contain the V05 scripts and appear under **PMI → Design Intelligence**. They locate `toolkit/` automatically when the `.gh` file sits in this repository; otherwise set the advanced **Toolkit** input.

## Separate tool: IFC revision viewer

The [ifc/](ifc/) folder holds an earlier, independent workflow. [detect_changes.py](ifc/detect_changes.py) compares `models/original.ifc` and `models/revised.ifc` by GlobalId across attributes, properties, materials, types and geometry. [export_geometry.py](ifc/export_geometry.py) writes the revised meshes. [pmi_gh_highlight.py](ifc/pmi_gh_highlight.py) or [pmi_rhino_bake.py](ifc/pmi_rhino_bake.py) colours them in Rhino. It reports metadata changes, which the V05 components do not.
