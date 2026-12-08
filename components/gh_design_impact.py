#! python 3
# r: ifcopenshell==0.8.4.post1
"""PMI Design Impact Engine (V05, any IFC). Rhino 8 Grasshopper Python 3 script mode.

Reads any IFC file, enlarges the selected elements and reports what changed:
direct (the edited elements), indirect (neighbours whose net volume changed)
and unchanged.

Visible inputs  : IFC (file path; empty = the toolkit's sample frame),
                  Selection (e.g. IfcColumn, IfcBeam, C01, a GlobalId, all),
                  GrowMm (each side of the selection moves outwards in plan, mm)
Visible outputs : Payload (to the Heatmap), Summary

Advanced ports. Zoom in on the component, click (+) and type the exact name:
  inputs  Toolkit, Revised (second IFC: compares two files, ignores Selection/GrowMm),
          Axes (default "xy"; "xyz" also grows the height), Types (IFC classes read)
"""
from math import isfinite
from pathlib import Path
import json
import sys

import clr

clr.AddReference("Grasshopper")
import Grasshopper
from Grasshopper.Kernel import GH_RuntimeMessageLevel as Level

TOOLKIT_FILES = ("ifc_impact.py", "design_impact.py", "construction_heatmap.py",
                 "rhino_preview.py")
SAMPLE = Path("samples") / "pmi_test_frame.ifc"


class InputError(Exception):
    """A problem the user can fix on the canvas."""


def option(name, default=None):
    """Value of an input port, or the default when the port is absent or empty."""
    value = globals().get(name)
    if isinstance(value, str) and not value.strip():
        return default
    return default if value is None else value


def note(level, text):
    ghenv.Component.AddRuntimeMessage(level, text)


def find_toolkit(value):
    """Wired folder, else toolkit/ next to the saved .gh file or in the User Object folder."""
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
            if given and folder not in candidates[:2]:
                note(Level.Warning, "The Toolkit input is missing or older than V05. Using "
                     + str(folder))
            return folder.resolve()
    raise InputError("Toolkit V05 not found (it needs ifc_impact.py). Save this .gh file in the "
                     "repository's grasshopper folder, or copy the toolkit folder into the "
                     "Grasshopper User Object folder.")


def ifc_path(value, root, name):
    text = str(value).strip().strip('"')
    path = Path(text)
    if not path.is_absolute():
        document = ghenv.Component.OnPingDocument()
        if document is not None and document.FilePath:
            path = Path(document.FilePath).parent / path
    if not path.is_file():
        raise InputError("{} file not found: {}".format(name, text))
    if path.suffix.lower() != ".ifc":
        raise InputError("{} must be an .ifc file (IFC2X3, IFC4 or IFC4X3), not {}.".format(
            name, path.suffix or "a folder"))
    return str(path)


Payload = ""
Summary = ""
ghenv.Component.Message = ""

try:
    root = find_toolkit(option("Toolkit"))
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        import ifc_impact
    except ImportError as error:
        raise InputError("ifcopenshell is not installed in Rhino's Python ({}). Open this "
                         "script once (double-click) so Rhino installs it, then press OK."
                         .format(error))

    if option("IFC") is None:
        path = str(root / SAMPLE)
        note(Level.Remark, "No IFC connected: using the sample frame " + SAMPLE.name
             + ". Connect a File Path with your .ifc.")
    else:
        path = ifc_path(option("IFC"), root, "IFC")
    revised = option("Revised")
    revised = ifc_path(revised, root, "Revised") if revised is not None else ""

    grow = option("GrowMm", 0.0)
    try:
        grow = float(grow)
    except (TypeError, ValueError):
        raise InputError("GrowMm must be a number of millimetres, e.g. 100.")
    if not isfinite(grow) or abs(grow) > 2000:
        raise InputError("GrowMm must be between -2000 and 2000 mm.")
    if 0 < abs(grow) < 1:
        note(Level.Warning, "GrowMm is {:g} mm. Enter millimetres (e.g. 100), not metres."
             .format(grow))
    axes = str(option("Axes", "xy")).lower()
    if not axes or set(axes) - set("xyz"):
        raise InputError("Axes must use the letters x, y, z, e.g. xy or xyz.")
    types = option("Types")
    types = ([t.strip() for t in str(types).replace(";", ",").split(",") if t.strip()]
             if types is not None else ifc_impact.DEFAULT_TYPES)
    selection = option("Selection", "IfcColumn")

    try:
        result, info = ifc_impact.impact(path, revised, selection, grow, axes, tuple(types))
    except ValueError as error:
        raise InputError(str(error))

    rows = result["elements"]
    counts = {}
    for row in rows:
        counts[row["classification"]] = counts.get(row["classification"], 0) + 1
    if info["mode"] == "grow":
        if info["unknown"]:
            present = sorted({e["ifc_type"] for e in result["revision"]["elements"].values()})
            note(Level.Warning, "Selection matches nothing for: {}. This file contains: {}. "
                 "You can also type IDs such as {}.".format(
                     ", ".join(info["unknown"]), ", ".join(present),
                     ", ".join(sorted(result["revision"]["elements"])[:3])))
        if not info["selected"]:
            note(Level.Warning, "Nothing selected: the comparison shows no change.")
    if info["skipped"]:
        note(Level.Remark, "{} element(s) without a closed solid were skipped.".format(
            info["skipped"]))

    Payload = json.dumps(result)
    revision = result["revision"]["elements"]
    lines = ["Source: " + Path(path).name + (" vs " + Path(revised).name if revised else ""),
             "{} elements read | net change {:+.3f} m³".format(len(rows), result["net_delta_m3"]),
             "{} direct | {} indirect | {} unchanged{}".format(
                 counts.get("direct", 0), counts.get("indirect", 0), counts.get("unchanged", 0),
                 "".join(" | {} {}".format(counts[k], k) for k in ("added", "removed") if counts.get(k)))]
    if info["mode"] == "grow":
        lines.append("Selection: {} ({} element(s)) grown {:+g} mm in {}".format(
            selection, len(info["selected"]), grow, axes))
    changed = [r for r in rows if r["classification"] != "unchanged"]
    changed.sort(key=lambda r: -abs(r["net_delta_m3"]))
    for row in changed[:25]:
        element = revision.get(row["id"]) or result["baseline"]["elements"][row["id"]]
        lines.append("  {} {} {} | {:+.3f} m³{}".format(
            row["id"], row["classification"], element.get("ifc_type", ""), row["net_delta_m3"],
            " | contact changed" if row["contact_changed"] else ""))
    if len(changed) > 25:
        lines.append("  ... and {} more".format(len(changed) - 25))
    lines += ["Geometry only: overlaps sampled on a voxel lattice, contacts from bounding boxes.",
              "No cost, carbon, structural or reinforcement validation."]
    Summary = "\n".join(lines)
    ghenv.Component.Message = "Net {:+.3f} m³ | {} direct | {} indirect".format(
        result["net_delta_m3"], counts.get("direct", 0), counts.get("indirect", 0))
except InputError as error:
    note(Level.Error, str(error))
    ghenv.Component.Message = "Check inputs"
