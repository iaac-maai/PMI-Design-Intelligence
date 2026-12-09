"""PMI Design Intelligence as Hops components (V06).

Runs the same toolkit as the V05 Python script components, but in a local CPython
server that Grasshopper's Hops component calls over HTTP.

Start the server (keep this window open while you work in Grasshopper):
    python -m pip install -r hops/requirements.txt
    python hops/pmi_hops.py
Then in Grasshopper, place a Hops component (Params > Util > Hops), right-click >
Path, and type one of:
    http://127.0.0.1:5000/pmi/engine      Design Impact Engine       - what changed?
    http://127.0.0.1:5000/pmi/heatmap     Construction Impact Heatmap - where?
    http://127.0.0.1:5000/pmi/optimizer   Multi-Objective Optimizer   - which trade-off?

Geometry only: overlaps sampled on a voxel lattice, contacts from bounding boxes.
No cost, carbon, structural or reinforcement validation.
"""
from math import isfinite
from pathlib import Path
import json
import sys

from flask import Flask
import ghhops_server as hs
import rhino3dm

ROOT = Path(__file__).resolve().parent.parent / "toolkit"
sys.path.insert(0, str(ROOT))
import ifc_impact  # noqa: E402
from construction_heatmap import build_preview  # noqa: E402

SAMPLE = ROOT / "samples" / "pmi_test_frame.ifc"
UNITS = {"m": 1.0, "cm": 100.0, "mm": 1000.0}
METRICS = ("net_delta_m3", "net_m3", "indirect", "plan_area_m2")
DEFAULT_OBJECTIVES = {"net_delta_m3": "min", "plan_area_m2": "max"}
MODE_NAMES = ("Classification", "Gross volume", "Net volume", "Net volume change",
              "Net volume change %", "Contacts")

app = Flask(__name__)
hops = hs.Hops(app)


BLANK = ("", "none", "default", "sample", "-")


def blank(text):
    """Hops needs every input wired: 'sample', 'none' or 'default' mean 'not given'."""
    return str(text if text is not None else "").strip().strip('"').lower() in BLANK


class InputError(Exception):
    """A problem the user can fix on the canvas: returned as text, never a crash."""


def ifc_path(text, name="IFC"):
    if blank(text):
        return str(SAMPLE)
    text = str(text).strip().strip('"')
    path = Path(text)
    if not path.is_file():
        raise InputError("{} file not found: {}".format(name, text))
    if path.suffix.lower() != ".ifc":
        raise InputError("{} must be an .ifc file (IFC2X3, IFC4 or IFC4X3).".format(name))
    return str(path)


def types_of(text):
    if blank(text):
        return ifc_impact.DEFAULT_TYPES
    items = [t.strip() for t in str(text).replace(";", ",").split(",") if t.strip()]
    return tuple(items) or ifc_impact.DEFAULT_TYPES


def check_mm(value, name):
    value = float(value)
    if not isfinite(value) or abs(value) > 2000:
        raise InputError("{} must be between -2000 and 2000 mm.".format(name))
    return value


def counts_of(payload):
    counts = {}
    for row in payload["elements"]:
        counts[row["classification"]] = counts.get(row["classification"], 0) + 1
    return counts


# ------------------------------------------------------------------ 1. Engine
@hops.component(
    "/pmi/engine",
    name="PMI Design Impact Engine",
    nickname="Engine",
    description="What changed? Grows the selected IFC elements and classifies every element "
                "as direct, indirect or unchanged, with net concrete volume.",
    category="PMI", subcategory="Design Intelligence",
    inputs=[
        hs.HopsString("IFC", "IFC", "Path of an .ifc file, or sample for the test frame", default="sample"),
        hs.HopsString("Selection", "Sel", "IFC class, IDs or GlobalIds, e.g. IfcColumn, C01, all",
                      default="IfcColumn"),
        hs.HopsNumber("GrowMm", "Grow", "Each side of the selection moves outwards by this many mm",
                      default=0.0),
        hs.HopsString("Revised", "Rev", "Second .ifc to compare, or none", default="none"),
        hs.HopsString("Types", "Types", "IFC classes to read, or default", default="default"),
    ],
    outputs=[
        hs.HopsString("Payload", "P", "Comparison for the Heatmap (pmi.design_geometry.v1)"),
        hs.HopsString("Summary", "S", "Readable report"),
        hs.HopsString("Message", "M", "One-line result"),
    ],
)
def engine(ifc, selection, grow_mm, revised, types):
    try:
        path = ifc_path(ifc)
        revised = "" if blank(revised) else ifc_path(revised, "Revised")
        grow_mm = check_mm(grow_mm, "GrowMm")
        try:
            result, info = ifc_impact.impact(path, revised, selection or "IfcColumn", grow_mm,
                                             "xy", types_of(types))
        except ValueError as error:
            raise InputError(str(error))
    except InputError as error:
        return "", "Error: " + str(error), "Check inputs"
    counts, rows = counts_of(result), result["elements"]
    lines = ["Source: " + Path(path).name + (" vs " + Path(revised).name if revised else ""),
             "{} elements read | net change {:+.3f} m³".format(len(rows), result["net_delta_m3"]),
             "{} direct | {} indirect | {} unchanged".format(
                 counts.get("direct", 0), counts.get("indirect", 0), counts.get("unchanged", 0))]
    if info["mode"] == "grow":
        lines.append("Selection: {} ({} element(s)) grown {:+g} mm in plan".format(
            selection, len(info["selected"]), grow_mm))
        if info["unknown"]:
            lines.append("Warning: selection matches nothing for " + ", ".join(info["unknown"]))
    if info["skipped"]:
        lines.append("{} element(s) without a closed solid were skipped.".format(info["skipped"]))
    changed = sorted((r for r in rows if r["classification"] != "unchanged"),
                     key=lambda r: -abs(r["net_delta_m3"]))
    for row in changed[:25]:
        lines.append("  {} {} | {:+.3f} m³{}".format(
            row["id"], row["classification"], row["net_delta_m3"],
            " | contact changed" if row["contact_changed"] else ""))
    lines += ["Geometry only: overlaps sampled on a voxel lattice, contacts from bounding boxes.",
              "No cost, carbon, structural or reinforcement validation."]
    message = "Net {:+.3f} m³ | {} direct | {} indirect".format(
        result["net_delta_m3"], counts.get("direct", 0), counts.get("indirect", 0))
    return json.dumps(result), "\n".join(lines), message


# ------------------------------------------------------------------ 2. Heatmap
def to_mesh(box, scale, rgb):
    mesh = rhino3dm.Mesh()
    data = box.get("mesh")
    if data:
        v, f = data["v"], data["f"]
        for i in range(0, len(v), 3):
            mesh.Vertices.Add(v[i] * scale, v[i + 1] * scale, v[i + 2] * scale)
        for i in range(0, len(f), 3):
            mesh.Faces.AddFace(f[i], f[i + 1], f[i + 2])
    else:
        (x0, y0, z0), (x1, y1, z1) = [[c * scale for c in p] for p in (box["lo"], box["hi"])]
        for x, y, z in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)):
            mesh.Vertices.Add(x, y, z)
        for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                           (2, 3, 7, 6), (3, 0, 4, 7)):
            mesh.Faces.AddFace(a, b, c, d)
    for _ in range(len(mesh.Vertices)):
        mesh.VertexColors.Add(*rgb)
    mesh.Normals.ComputeNormals()
    return mesh


@hops.component(
    "/pmi/heatmap",
    name="PMI Construction Impact Heatmap",
    nickname="Heatmap",
    description="Where? Turns an Engine or Optimizer payload into coloured IFC meshes, "
                "labels and a legend.",
    category="PMI", subcategory="Design Intelligence",
    inputs=[
        hs.HopsString("Payload", "P", "Engine.Payload or Optimizer.SelectedPayload"),
        hs.HopsInteger("Mode", "Mode", "0 classification, 1 gross, 2 net, 3 net change, "
                       "4 net change %, 5 contacts", default=0),
        hs.HopsString("Highlight", "Hi", "IDs to outline (e.g. C01), or none", default="none"),
        hs.HopsString("Units", "U", "Rhino model units: m, cm or mm", default="m"),
    ],
    outputs=[
        hs.HopsMesh("Meshes", "Mesh", "One coloured mesh per element", hs.HopsParamAccess.LIST),
        hs.HopsString("Colors", "Col", "R,G,B per mesh (for Custom Preview)", hs.HopsParamAccess.LIST),
        hs.HopsPoint("LabelPoints", "LP", "Label anchors (for Text Tag 3D)", hs.HopsParamAccess.LIST),
        hs.HopsString("LabelText", "LT", "Labels", hs.HopsParamAccess.LIST),
        hs.HopsString("ElementIDs", "ID", "Element IDs", hs.HopsParamAccess.LIST),
        hs.HopsString("Legend", "L", "Legend text"),
    ],
)
def heatmap(payload, mode, highlight, units):
    empty = ([], [], [], [], [])
    if not str(payload or "").strip():
        return empty + ("Waiting for a Payload from the Engine or the Optimizer.",)
    scale = UNITS.get(str(units or "m").strip().lower())
    if scale is None:
        return empty + ("Units must be m, cm or mm.",)
    try:
        mode = int(mode)
        if not 0 <= mode <= 5:
            raise ValueError("Mode must be a whole number from 0 to 5.")
        data = json.loads(payload)
        ids = {r["id"] for r in data.get("elements", [])}
        wanted = [] if blank(highlight) else [i.strip().upper() for i in str(highlight).replace(";", ",").split(",")
                  if i.strip()]
        entries, legend, palette, _ = build_preview(
            payload, mode, "", ",".join(i for i in wanted if i in ids))
    except (ValueError, KeyError, TypeError) as error:
        return empty + ("Error: " + str(error),)
    meshes, colors, points, labels, element_ids = [], [], [], [], []
    classification = {r["id"]: r["classification"] for r in data["elements"]}
    crowded = len(entries) > 30
    for entry in entries:
        rgb = tuple(entry["color"])
        if entry["highlighted"]:
            rgb = tuple(palette["highlight"])
        box = entry["box"]
        meshes.append(to_mesh(box, scale, rgb))
        colors.append("{},{},{}".format(*rgb))
        element_ids.append(entry["id"])
        if crowded and classification.get(entry["id"]) == "unchanged" and not entry["highlighted"]:
            continue
        lo, hi = box["lo"], box["hi"]
        points.append(rhino3dm.Point3d((lo[0] + hi[0]) / 2 * scale, (lo[1] + hi[1]) / 2 * scale,
                                       (hi[2] + 0.05) * scale))
        labels.append(entry["label"])
    total = data.get("net_delta_m3")
    if isinstance(total, (int, float)):
        legend.insert(1, "Whole model: total net {:+.3f} m³".format(total))
    legend.insert(0, "Mode {}: {}".format(mode, MODE_NAMES[mode]))
    return meshes, colors, points, labels, element_ids, "\n".join(legend)


# ------------------------------------------------------------------ 3. Optimizer
_CACHE = {}


def growth_values(text):
    numbers = []
    for item in str(text or "0, 50, 100, 150").replace(";", ",").split(","):
        if item.strip():
            try:
                number = check_mm(float(item), "Each GrowValues entry")
            except ValueError:
                raise InputError("GrowValues must be millimetres separated by commas, "
                                 "e.g. 0, 50, 100, 150.")
            if number not in numbers:
                numbers.append(number)
    if not numbers or len(numbers) > 12:
        raise InputError("Give 1 to 12 GrowValues, e.g. 0, 50, 100, 150.")
    return numbers


def failures(metrics, constraints):
    reasons = []
    for name, rule in constraints.items():
        if "min" in rule and metrics[name] < rule["min"]:
            reasons.append("{}={:.4g} < {}".format(name, metrics[name], rule["min"]))
        if "max" in rule and metrics[name] > rule["max"]:
            reasons.append("{}={:.4g} > {}".format(name, metrics[name], rule["max"]))
    return reasons


def read_json(text, default, name):
    if blank(text):
        return default
    try:
        value = json.loads(text)
    except ValueError as error:
        raise InputError("{} is not valid JSON ({}).".format(name, error))
    if not isinstance(value, dict):
        raise InputError(name + " must be a JSON object.")
    for key in value:
        if key not in METRICS:
            raise InputError("{}: use {}.".format(name, ", ".join(METRICS)))
    return value


@hops.component(
    "/pmi/optimizer",
    name="PMI Multi-Objective Design Optimizer",
    nickname="Optimizer",
    description="Which trade-off? Evaluates several enlargements of the same selection, keeps "
                "the feasible ones and extracts the Pareto set. Deterministic, not ML.",
    category="PMI", subcategory="Design Intelligence",
    inputs=[
        hs.HopsString("IFC", "IFC", "Path of an .ifc file, or sample for the test frame", default="sample"),
        hs.HopsString("Selection", "Sel", "IFC class or IDs, e.g. IfcColumn", default="IfcColumn"),
        hs.HopsString("GrowValues", "Vals", "Millimetres, e.g. 0, 50, 100, 150",
                      default="0, 50, 100, 150"),
        hs.HopsBoolean("Run", "Run", "Set to True to evaluate", default=False),
        hs.HopsInteger("SelectedScenario", "Pick", "Feasible variant sent to the Heatmap",
                       default=0),
        hs.HopsString("Objectives", "Obj", 'JSON, default {"net_delta_m3": "min", '
                      '"plan_area_m2": "max"} or default', default="default"),
        hs.HopsString("Constraints", "Con", 'JSON, e.g. {"indirect": {"max": 4}} or none', default="none"),
    ],
    outputs=[
        hs.HopsString("SelectedPayload", "P", "Payload of the selected variant, for the Heatmap"),
        hs.HopsString("Table", "T", "One line per variant", hs.HopsParamAccess.LIST),
        hs.HopsString("Summary", "S", "Readable report"),
        hs.HopsString("Message", "M", "One-line result"),
    ],
)
def optimizer(ifc, selection, grow_values, run, selected, objectives, constraints):
    try:
        path = ifc_path(ifc)
        selection = selection or "IfcColumn"
        values = growth_values(grow_values)
        objectives = read_json(objectives, DEFAULT_OBJECTIVES, "Objectives")
        constraints = read_json(constraints, {}, "Constraints")
        if not run:
            return ("", [], "Ready: {} variant(s) of '{}' on {}. Set Run to True.".format(
                len(values), selection, Path(path).name), "Ready | press Run")
        key = (path, selection, tuple(values))
        if key not in _CACHE:
            try:
                _CACHE[key] = ifc_impact.variants(path, selection, values)
            except ValueError as error:
                raise InputError(str(error))
        rows, unknown = _CACHE[key]
    except InputError as error:
        return "", [], "Error: " + str(error), "Check inputs"
    feasible = [r for r in rows if not failures(r["metrics"], constraints)]
    front = {id(feasible[i]) for i in ifc_impact.pareto(feasible, objectives)} if feasible else set()
    names = list(objectives)
    table = []
    for row in rows:
        reasons = failures(row["metrics"], constraints)
        if reasons:
            table.append("not feasible | grow {:+g} mm | {}".format(row["grow_mm"], "; ".join(reasons)))
        else:
            table.append("#{} | grow {:+g} mm | {}{}".format(
                feasible.index(row), row["grow_mm"],
                " | ".join("{}={:.4g}".format(k, row["metrics"][k]) for k in names),
                " | Pareto" if id(row) in front else ""))
    notes = ["{} evaluated | {} feasible | {} Pareto".format(len(rows), len(feasible), len(front))]
    if unknown:
        notes.append("Warning: selection matches nothing for " + ", ".join(unknown))
    payload, message = "", "No feasible variant"
    if feasible:
        index = int(selected) if 0 <= int(selected) < len(feasible) else 0
        chosen = feasible[index]
        payload = json.dumps(chosen["payload"])
        notes.append("Selected #{}: grow {:+g} mm | net change {:+.3f} m³".format(
            index, chosen["grow_mm"], chosen["metrics"]["net_delta_m3"]))
        message = "{} feasible | {} Pareto | #{} selected".format(len(feasible), len(front), index)
    notes += ["Not evaluated: cost, duration, carbon, structural capacity.",
              "'Feasible' means the geometric constraints are met, not a structural check."]
    return payload, table, "\n".join(notes), message


if __name__ == "__main__":
    print("PMI Design Intelligence Hops server on http://127.0.0.1:5000")
    print("  /pmi/engine   /pmi/heatmap   /pmi/optimizer   (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=5000, debug=False)
