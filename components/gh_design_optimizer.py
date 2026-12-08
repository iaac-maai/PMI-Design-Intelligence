#! python 3
# r: ifcopenshell==0.8.4.post1
"""PMI Multi-Objective Design Optimizer (V05, any IFC). Rhino 8 Grasshopper Python 3.

Tries several enlargements of the same selection on the IFC, keeps those that meet
the geometric constraints and extracts the Pareto set. Deterministic exploration,
not machine learning.

Visible inputs  : IFC (empty = the sample frame), Selection (e.g. IfcColumn),
                  GrowValues (mm, e.g. "0, 50, 100, 150"), Run (Button or Toggle),
                  SelectedScenario (0, 1, 2 ...)
Visible outputs : SelectedPayload (to the Heatmap), Table, Summary

Metrics per variant: net_delta_m3 (whole model), net_m3, indirect (number of
neighbours affected), plan_area_m2 (plan area of the selection, a size proxy).

Advanced ports. Zoom in on the component, click (+) and type the exact name:
  inputs  Toolkit, Objectives (JSON, default {"net_delta_m3": "min", "plan_area_m2": "max"}),
          Constraints (JSON, e.g. {"indirect": {"max": 4}}), Axes, Types
"""
from math import isfinite
from pathlib import Path
import json
import sys

import clr
import scriptcontext

clr.AddReference("Grasshopper")
import Grasshopper
from Grasshopper.Kernel import GH_RuntimeMessageLevel as Level

TOOLKIT_FILES = ("ifc_impact.py", "design_impact.py", "construction_heatmap.py",
                 "design_optimizer.py")
SAMPLE = Path("samples") / "pmi_test_frame.ifc"
METRICS = ("net_delta_m3", "net_m3", "indirect", "plan_area_m2")
DEFAULT_OBJECTIVES = {"net_delta_m3": "min", "plan_area_m2": "max"}


class InputError(Exception):
    """A problem the user can fix on the canvas."""


def option(name, default=None):
    value = globals().get(name)
    if isinstance(value, str) and not value.strip():
        return default
    return default if value is None else value


def note(level, text):
    ghenv.Component.AddRuntimeMessage(level, text)


def find_toolkit(value):
    given = str(value).strip().strip('"') if value is not None else ""
    candidates = [Path(given), Path(given) / "toolkit"] if given else []
    document = ghenv.Component.OnPingDocument()
    if document is not None and document.FilePath:
        here = Path(document.FilePath).parent
        candidates += [here / "toolkit", here.parent / "toolkit"]
    try:
        user_objects = Path(Grasshopper.Folders.DefaultUserObjectFolder)
        candidates += [user_objects / "toolkit", user_objects / "PMI" / "toolkit"]
    except Exception:
        pass
    for folder in candidates:
        if all((folder / name).is_file() for name in TOOLKIT_FILES):
            return folder.resolve()
    raise InputError("Toolkit V05 not found (it needs ifc_impact.py). Save this .gh file in the "
                     "repository's grasshopper folder, or copy the toolkit folder into the "
                     "Grasshopper User Object folder.")


def ifc_path(value):
    text = str(value).strip().strip('"')
    path = Path(text)
    if not path.is_absolute():
        document = ghenv.Component.OnPingDocument()
        if document is not None and document.FilePath:
            path = Path(document.FilePath).parent / path
    if not path.is_file() or path.suffix.lower() != ".ifc":
        raise InputError("IFC file not found or not an .ifc: " + text)
    return str(path)


def read_json(name, default, example):
    text = option(name)
    if text is None:
        return default
    try:
        value = json.loads(str(text))
    except ValueError as error:
        raise InputError("{} is not valid JSON ({}). Example: {}".format(name, error, example))
    if not isinstance(value, dict):
        raise InputError("{} must be a JSON object. Example: {}".format(name, example))
    return value


def growth_values(value):
    if value is None:
        return [0.0, 50.0, 100.0, 150.0]
    items = value if isinstance(value, (list, tuple)) else str(value).replace(";", ",").split(",")
    numbers = []
    for item in items:
        if str(item).strip():
            try:
                number = float(item)
            except (TypeError, ValueError):
                raise InputError("GrowValues must be millimetres separated by commas, "
                                 "e.g. 0, 50, 100, 150.")
            if not isfinite(number) or abs(number) > 2000:
                raise InputError("Each GrowValues entry must be between -2000 and 2000 mm.")
            if number not in numbers:
                numbers.append(number)
    if not numbers:
        raise InputError("GrowValues is empty. Example: 0, 50, 100, 150.")
    if len(numbers) > 12:
        raise InputError("At most 12 GrowValues: each one is a full IFC evaluation.")
    return numbers


def failures(metrics, constraints):
    reasons = []
    for name, rule in constraints.items():
        value = metrics[name]
        if "min" in rule and value < rule["min"]:
            reasons.append("{}={:.4g} < {}".format(name, value, rule["min"]))
        if "max" in rule and value > rule["max"]:
            reasons.append("{}={:.4g} > {}".format(name, value, rule["max"]))
    return reasons


def metric_text(metrics, names):
    return " | ".join("{}={:.4g}".format(k, metrics[k]) for k in names)


SelectedPayload = ""
Table = []
Summary = ""
ghenv.Component.Message = ""

try:
    root = find_toolkit(option("Toolkit"))
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        import ifc_impact
    except ImportError as error:
        raise InputError("ifcopenshell is not installed in Rhino's Python ({}).".format(error))
    from design_optimizer import SearchSession

    path = str(root / SAMPLE) if option("IFC") is None else ifc_path(option("IFC"))
    selection = option("Selection", "IfcColumn")
    values = growth_values(option("GrowValues"))
    objectives = read_json("Objectives", DEFAULT_OBJECTIVES, '{"net_delta_m3": "min"}')
    constraints = read_json("Constraints", {}, '{"indirect": {"max": 4}}')
    for name, goal in objectives.items():
        if name not in METRICS or goal not in ("min", "max"):
            raise InputError("Objectives: use 'min' or 'max' on {}. Cost, carbon and "
                             "duration are not available in this prototype.".format(", ".join(METRICS)))
    for name, rule in constraints.items():
        if name not in METRICS or not isinstance(rule, dict) or set(rule) - {"min", "max"}:
            raise InputError('Constraints: e.g. {"indirect": {"max": 4}} on ' + ", ".join(METRICS))
    axes = str(option("Axes", "xy")).lower()
    types = option("Types")
    types = tuple(t.strip() for t in str(types).split(",") if t.strip()) if types else ifc_impact.DEFAULT_TYPES

    key = (path, selection, tuple(values), axes, types)
    cache_id = ("PMI GH4 v5", str(ghenv.Component.InstanceGuid))
    session = scriptcontext.sticky.setdefault(cache_id, SearchSession())
    try:
        result = session.update(key, bool(option("Run", False)),
                                lambda: ifc_impact.variants(path, selection, values, axes, types))
    except ValueError as error:
        raise InputError(str(error))

    if result is None:
        Summary = ("Ready: {} variant(s) of '{}' on {}. Click the Run button (or set the "
                   "Run toggle to True).").format(len(values), selection, Path(path).name)
        ghenv.Component.Message = "Ready | {} variant(s) | press Run".format(len(values))
    else:
        rows, unknown = result
        if unknown:
            note(Level.Warning, "Selection matches nothing for: " + ", ".join(unknown))
        names = list(objectives)
        feasible = [r for r in rows if not failures(r["metrics"], constraints)]
        front = {id(feasible[i]) for i in ifc_impact.pareto(feasible, objectives)} if feasible else set()
        for row in rows:
            reasons = failures(row["metrics"], constraints)
            if reasons:
                Table.append("not feasible | grow {:+g} mm | {}".format(row["grow_mm"], "; ".join(reasons)))
            else:
                Table.append("#{} | grow {:+g} mm | {}{}".format(
                    feasible.index(row), row["grow_mm"], metric_text(row["metrics"], names),
                    " | Pareto" if id(row) in front else ""))
        notes = ["{} evaluated | {} feasible | {} Pareto".format(len(rows), len(feasible), len(front)),
                 "Objectives: " + ", ".join("{} ({})".format(k, v) for k, v in objectives.items())]
        if feasible:
            token = str(option("SelectedScenario", "0")).strip().split(" ")[0]
            index = int(float(token)) if token.replace(".", "", 1).isdigit() else 0
            if not 0 <= index < len(feasible):
                note(Level.Warning, "SelectedScenario {} is out of range. Choose 0 to {}. "
                     "Showing 0.".format(token, len(feasible) - 1))
                index = 0
            chosen = feasible[index]
            SelectedPayload = json.dumps(chosen["payload"])
            notes.append("Selected #{}: grow {:+g} mm | {}{}".format(
                index, chosen["grow_mm"], metric_text(chosen["metrics"], METRICS),
                " | Pareto" if id(chosen) in front else " | dominated"))
            if chosen["grow_mm"] == 0:
                notes.append("  This variant equals the IFC as drawn: the Heatmap shows no change.")
            ghenv.Component.Message = "{} feasible | {} Pareto | #{} selected".format(
                len(feasible), len(front), index)
        else:
            notes.append("No variant meets the Constraints. Relax them or change GrowValues.")
            ghenv.Component.Message = "No feasible variant"
        notes.append("Not evaluated: cost, duration, carbon, structural capacity.")
        notes.append("'Feasible' means the geometric constraints are met, not a structural check.")
        Summary = "\n".join(notes)
except InputError as error:
    note(Level.Error, str(error))
    ghenv.Component.Message = "Check inputs"
