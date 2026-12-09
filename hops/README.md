# PMI Design Intelligence on Hops (V06)

The three components also run as **Hops** components. Grasshopper's Hops component sends its inputs to a local Python server, [pmi_hops.py](pmi_hops.py). The server runs the same [toolkit](../toolkit/) as the V05 script components and sends the results back.

![V06 canvas: three Hops components](../docs/figures/v06/hops-canvas.png)

| Endpoint | Component | Inputs | Outputs |
|---|---|---|---|
| `http://127.0.0.1:5000/pmi/engine` | Design Impact Engine: *what changed?* | IFC, Selection, GrowMm, Revised, Types | Payload, Summary, Message |
| `http://127.0.0.1:5000/pmi/heatmap` | Construction Impact Heatmap: *where?* | Payload, Mode, Highlight, Units | Meshes, Colors, LabelPoints, LabelText, ElementIDs, Legend |
| `http://127.0.0.1:5000/pmi/optimizer` | Multi-Objective Design Optimizer: *which trade-off?* | IFC, Selection, GrowValues, Run, SelectedScenario, Objectives, Constraints | SelectedPayload, Table, Summary, Message |

## Run it

1. Install the server packages once, in a Python 3.10+ environment:
   ```
   python -m pip install -r hops/requirements.txt
   ```
2. Start the server from the repository folder. Keep the window open while you work:
   ```
   python hops/pmi_hops.py
   ```
3. In Rhino 8, install **Hops** from the Package Manager if it is not installed. Then open [grasshopper/PMI_Design_Intelligence_V06_Hops.gh](../grasshopper/PMI_Design_Intelligence_V06_Hops.gh).

To place a component by hand, add **Params → Util → Hops**, right-click it, choose **Path** and paste one of the endpoints above.

## Notes

- **Every input is wired.** Hops needs a value on each input, so the canvas uses words for "not given": `IFC = sample` uses the sample frame, `Revised = none`, `Types = default`, `Highlight = none`, `Objectives = default`, `Constraints = none`. Replace `sample` with the path of your `.ifc`.
- **Heatmap display.** Hops returns geometry, not a display conduit. The Heatmap outputs coloured meshes, which a **Custom Preview** draws, and label points and text, which a **Text Tag 3D** draws. `Units` must match the Rhino model units: `m`, `cm` or `mm`.
- **Same results as V05.** On the sample frame, columns +100 mm gives net +3.750 m³, 6 direct and 7 indirect. The Optimizer gives 4 feasible and 4 Pareto variants.
- **Python environment.** The server needs `ifcopenshell`, `numpy`, `ghhops-server`, `flask` and `rhino3dm`. `rhino3dm` is pinned to 8.17.0 because 8.35 failed to load its DLL in the Anaconda Python we tested.
- **V05 stays available.** [PMI_Design_Intelligence_V05.gh](../grasshopper/PMI_Design_Intelligence_V05.gh) runs without a server.
