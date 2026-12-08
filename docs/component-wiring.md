# Component guide (V05)

Open [PMI_Design_Intelligence_V05.gh](../grasshopper/PMI_Design_Intelligence_V05.gh) to see a working canvas. Each component shows only its essential ports. Advanced ports are read when they exist: zoom in on the component, click **⊕** and type the exact name.

```mermaid
flowchart TD
  P["IFC path (File Path or Panel)"] --> E["Design Impact Engine"]
  S["Selection panel + GrowMm slider"] --> E
  P --> O["Multi-Objective Design Optimizer"]
  R["Selection, GrowValues, Run, SelectedScenario"] --> O
  E -->|Payload → input 0| F["Stream Filter"]
  O -->|SelectedPayload → input 1| F
  F --> H["Construction Impact Heatmap"]
  H -->|draws in the viewport| V["Meshes, labels, legend"]
  H -->|Legend| L["Panel"]
```

Set the Stream Filter gate to **0** to show the slider design, or to **1** to show the selected optimizer variant. Keep the Grasshopper preview of the Engine and the Optimizer **off**, otherwise their geometry is drawn a second time.

## Design Impact Engine

![Design Impact Engine on the canvas: IFC panel (empty, so the sample frame is used), Selection IfcColumn, GrowMm slider 100, and the Summary panel](figures/v05/component-engine.png)

| Input | Default | Meaning |
|---|---|---|
| `IFC` | sample frame | Path to an `.ifc` file. Relative paths are resolved from the `.gh` folder. |
| `Selection` | `IfcColumn` | IFC class, readable IDs (`C01, B02`), GlobalId, or `all`. Several values can be separated by commas. |
| `GrowMm` | 0 | Every side of the selection moves outwards by this many millimetres, in plan. Values from −2000 to 2000. |
| `Toolkit` *(advanced)* | auto | Toolkit folder, needed only if auto-discovery fails |
| `Revised` *(advanced)* | none | Second IFC file. Compares the two files by GlobalId and ignores `Selection` and `GrowMm`. |
| `Axes` *(advanced)* | `xy` | `xyz` also grows the height |
| `Types` *(advanced)* | structural classes | IFC classes to read, e.g. `IfcColumn, IfcBeam, IfcSlab, IfcBuildingElementProxy` |

| Output | Meaning |
|---|---|
| `Payload` | JSON comparison (`pmi.design_geometry.v1`) with meshes, for the Heatmap |
| `Summary` | Source file, element count, net change, classification counts and the 25 largest changes |

The message bar shows `Net +3.750 m³ | 6 direct | 7 indirect`.

## Construction Impact Heatmap

![Construction Impact Heatmap on the canvas: Payload from the Stream Filter, Mode slider, Highlight panel, and the Legend panel](figures/v05/component-heatmap.png)

| Input | Default | Meaning |
|---|---|---|
| `Payload` | — | `Engine.Payload` or `Optimizer.SelectedPayload` |
| `Mode` | 0 | 0 classification, 1 gross volume, 2 net volume, 3 net change, 4 net change %, 5 contacts |
| `Highlight` | empty | IDs to outline in yellow. Unknown IDs only give a warning. |
| *(advanced)* `Toolkit`, `Filter`, `Transparency` (0.15), `ShowLabels`, `ShowLegend`, `ShowContacts`, `ShowBaseline`, `Palette` | | Display options |

| Output | Meaning |
|---|---|
| `Legend` | The legend text. The same legend is drawn in the viewport. |
| *(advanced)* `Geometry`, `Colors`, `Materials`, `ElementIDs`, `LabelPoints`, `LabelText`, `ContactMarks`, `GhostGeometry`, `HighlightGeometry` and their materials | For baking or custom previews |

Disable the component (Ctrl+E) to hide the drawing. When a new IFC is loaded, the view zooms to it once. The Rhino command `ZE` (Zoom Extents) also frames the drawing. Above 30 elements, only changed or highlighted elements are labelled.

## Multi-Objective Design Optimizer

![Multi-Objective Design Optimizer on the canvas: Selection, GrowValues 0, 50, 100, 150, Run toggle, SelectedScenario list, with the Table and Summary panels](figures/v05/component-optimizer.png)

| Input | Default | Meaning |
|---|---|---|
| `IFC` | sample frame | Same as the Engine |
| `Selection` | `IfcColumn` | Elements whose size varies |
| `GrowValues` | `0, 50, 100, 150` | Growth values to evaluate, in mm (at most 12) |
| `Run` | False | Button or Toggle. A rising edge starts the evaluation. |
| `SelectedScenario` | 0 | Index of the feasible variant sent to `SelectedPayload` |
| `Objectives` *(advanced)* | `{"net_delta_m3": "min", "plan_area_m2": "max"}` | Metrics: `net_delta_m3`, `net_m3`, `indirect`, `plan_area_m2` |
| `Constraints` *(advanced)* | none | e.g. `{"indirect": {"max": 4}}` |
| `Axes`, `Types`, `Toolkit` *(advanced)* | | As for the Engine |

| Output | Meaning |
|---|---|
| `SelectedPayload` | Comparison of the selected variant, for the Heatmap |
| `Table` | One line per variant: `#2 \| grow +100 mm \| net_delta_m3=3.75 \| plan_area_m2=2.16 \| Pareto` |
| `Summary` | Counts, objectives, selected variant and what is not evaluated |

`plan_area_m2` is the total plan area of the selection. It is a size proxy, not a structural capacity.
