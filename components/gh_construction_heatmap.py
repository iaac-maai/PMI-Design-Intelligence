#! python 3
"""PMI Construction Impact Heatmap (V05). Rhino 8 Grasshopper Python 3 script mode.

Draws the comparison directly in the Rhino viewport: coloured members (the real IFC
meshes when the Engine reads an IFC), labels,
contact rings, highlight outlines and an on-screen legend. No Custom Preview or
Text Tag is needed.

Visible inputs : Payload (Engine.Payload or Optimizer.SelectedPayload), Mode, Highlight
Visible output : Legend
Mode           : 0 classification, 1 gross volume, 2 net volume, 3 net volume change,
                 4 net volume change %, 5 contacts. A number or one of these names.

Advanced ports. Zoom in on the component, click (+) and type the exact name:
  inputs  Toolkit, Filter, Transparency, ShowLabels, ShowLegend, ShowContacts,
          ShowBaseline, Palette
  outputs Geometry, Colors, Materials, ElementIDs, LabelPoints, LabelText,
          ContactMarks, ContactMaterial, GhostGeometry, GhostMaterial,
          HighlightGeometry, HighlightMaterial (for baking or custom previews)
"""
from math import isfinite
from pathlib import Path
import json
import sys

import Rhino
import clr

clr.AddReference("Grasshopper")
import Grasshopper
from Grasshopper.Kernel import GH_RuntimeMessageLevel as Level
from Grasshopper.Kernel.Types import GH_Material
from System.Drawing import Color

# ifc_impact.py is new in V05: an older toolkit folder without it is skipped.
TOOLKIT_FILES = ("design_impact.py", "construction_heatmap.py", "ifc_impact.py",
                 "rhino_preview.py")
MODE_NAMES = {
    "classification": 0, "class": 0, "change": 0,
    "gross": 1, "gross volume": 1,
    "net": 2, "net volume": 2,
    "net change": 3, "net delta": 3, "delta": 3, "net volume change": 3,
    "percent": 4, "%": 4, "net change %": 4, "net delta %": 4,
    "contacts": 5, "contact": 5,
}
SHORT_NAMES = ("Classification", "Gross volume", "Net volume", "Net volume change",
               "Net volume change %", "Contacts", "Cost (not available)",
               "Duration (not available)", "Carbon (not available)")


class InputError(Exception):
    """A problem the user can fix on the canvas."""


class Waiting(Exception):
    """Nothing to show yet. Not an error."""


def option(name, default=None):
    """Value of an input port, or the default when the port is absent or empty."""
    value = globals().get(name)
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
                note(Level.Warning, "The Toolkit input is missing or older than V05 "
                     "(no ifc_impact.py). Using " + str(folder)
                     + ". You can delete the Toolkit wire.")
            return str(folder.resolve())
    raise InputError("Toolkit folder not found. Copy the repository's toolkit folder into the "
                     "Grasshopper User Object folder, or save this .gh file in the repository's "
                     "grasshopper folder, or add a Toolkit input (zoom in, click +) with its path.")


def read_mode(value):
    if value is None:
        return 0
    text = str(value).strip().lower()
    if text in MODE_NAMES:
        return MODE_NAMES[text]
    head = text.split()[0].rstrip(".:-") if text else ""
    try:
        number = float(head)
    except ValueError:
        raise InputError("Mode '{}' is not recognised. Use 0 classification, 1 gross, 2 net, "
                         "3 net change, 4 percent or 5 contacts.".format(value))
    if number != int(number) or not 0 <= number <= 8:
        raise InputError("Mode must be a whole number from 0 to 5 (6-8 are placeholders).")
    return int(number)


def id_list(text):
    """Accept 'c01, B01' or 'C01;B01' and return the canonical comma list."""
    if not text:
        return ""
    tokens = str(text).replace(";", ",").replace("\n", ",").split(",")
    return ",".join(t.strip().upper() for t in tokens if t.strip())


def as_bool(name, default):
    value = option(name)
    return default if value is None else bool(value)


def display_material(rgb, transparency=0.0):
    return Rhino.Display.DisplayMaterial(Color.FromArgb(*rgb), transparency)


def gh_material(rgb, transparency=0.0):
    display = display_material(rgb, transparency)
    try:
        # GH_Material copies the display material.
        return GH_Material(display)
    finally:
        display.Dispose()


def swatch(line):
    """Legend lines end with '#RRGGBB' when they describe a colour."""
    head, _, code = line.rpartition(" #")
    if head and len(code) == 6:
        try:
            return head, Color.FromArgb(int(code[0:2], 16), int(code[2:4], 16), int(code[4:6], 16))
        except ValueError:
            pass
    return line, None


Geometry, Colors, Materials, ElementIDs = [], [], [], []
LabelPoints, LabelText, ContactMarks = [], [], []
GhostGeometry, HighlightGeometry = [], []
ContactMaterial = GhostMaterial = HighlightMaterial = None
Legend = ""
ghenv.Component.Message = ""
preview = None

try:
    root = find_toolkit(option("Toolkit"))
    if root not in sys.path:
        sys.path.insert(0, root)
    from construction_heatmap import build_preview
    from rhino_units import metres_to_model
    import rhino_preview
    if getattr(rhino_preview, "VERSION", 4) < 6:
        import importlib
        for old in getattr(rhino_preview, "_CONDUITS", {}).values():
            old.Enabled = False  # V04 drawings would otherwise stay on screen
        rhino_preview = importlib.reload(rhino_preview)

    preview = rhino_preview.preview_for(ghenv.Component)
    preview.clear_data()

    payload_text = option("Payload")
    if payload_text is None or not str(payload_text).strip():
        note(Level.Warning, "No Payload yet. Connect the Engine's Payload, or the Optimizer's "
             "SelectedPayload after pressing Run.")
        ghenv.Component.Message = "Waiting for Payload"
        raise Waiting()
    payload_text = str(payload_text)
    try:
        payload = json.loads(payload_text)
    except ValueError:
        raise InputError("Payload is not a PMI comparison. Connect Engine.Payload or "
                         "Optimizer.SelectedPayload, not Summary or Table.")
    valid_ids = sorted(r.get("id", "") for r in payload.get("elements", [])
                       if isinstance(r, dict)) if isinstance(payload, dict) else []

    mode = read_mode(option("Mode"))
    if mode >= 6:
        note(Level.Warning, SHORT_NAMES[mode] + ": this prototype has no cost, duration "
             "or carbon data. Every member is shown as unavailable.")
    transparency = float(option("Transparency", 0.15))
    if not isfinite(transparency) or not 0 <= transparency <= 1:
        raise InputError("Transparency must be between 0 (opaque) and 1 (invisible).")
    filter_ids, highlight_ids = id_list(option("Filter")), id_list(option("Highlight"))
    # A Highlight left over from another model must not stop the drawing.
    missing = [i for i in highlight_ids.split(",") if i and i not in valid_ids]
    if missing:
        note(Level.Warning, "Highlight: no element {} in this model. Examples: {}".format(
            ", ".join(missing), ", ".join(valid_ids[:6])))
        highlight_ids = ",".join(i for i in highlight_ids.split(",") if i in valid_ids)
    try:
        entries, legend, palette, prior_boxes = build_preview(
            payload_text, mode, filter_ids, highlight_ids, option("Palette", ""),
            as_bool("ShowBaseline", False))
    except ValueError as error:
        message = str(error)
        if message.startswith("Unknown PMI IDs"):
            message += ". Valid IDs: " + ", ".join(valid_ids)
        elif message.startswith("Expected pmi.design_geometry"):
            message = ("Payload is not a PMI comparison. Connect Engine.Payload or "
                       "Optimizer.SelectedPayload.")
        raise InputError(message)
    scale = metres_to_model(Rhino)
    G = Rhino.Geometry

    def point(x, y, z):
        return G.Point3d(x * scale, y * scale, z * scale)

    def bounds(box):
        return G.BoundingBox(point(*box["lo"]), point(*box["hi"]))

    def mesh_of(box):
        """The element's own IFC mesh when the payload has one, else its bounding box."""
        data = box.get("mesh")
        if not data:
            return G.Mesh.CreateFromBox(bounds(box), 1, 1, 1)
        mesh = G.Mesh()
        v = data["v"]
        for i in range(0, len(v), 3):
            mesh.Vertices.Add(v[i] * scale, v[i + 1] * scale, v[i + 2] * scale)
        f = data["f"]
        for i in range(0, len(f), 3):
            mesh.Faces.AddFace(f[i], f[i + 1], f[i + 2])
        mesh.Normals.ComputeNormals()
        mesh.Compact()
        return mesh

    def creases(mesh):
        """Edges between faces that are not coplanar: the outline without triangle seams."""
        mesh.FaceNormals.ComputeFaceNormals()
        edges, normals, lines = mesh.TopologyEdges, mesh.FaceNormals, []
        for i in range(edges.Count):
            faces = edges.GetConnectedFaces(i)
            if len(faces) != 2 or normals[faces[0]] * normals[faces[1]] < 0.985:
                lines.append(edges.EdgeLine(i))
        return lines

    def add_mesh(box, material):
        mesh = mesh_of(box)
        if "mesh" in box:
            preview.meshes.append((mesh, material, None))
            preview.lines.append((creases(mesh), edge))
        else:
            preview.meshes.append((mesh, material, edge))
        return mesh

    def top_anchor(box):
        lo, hi = box["lo"], box["hi"]
        lift = min(0.06, min(hi[i] - lo[i] for i in (0, 1)) * 0.2)
        return point((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + lift)

    show_labels = as_bool("ShowLabels", True)
    show_contacts = as_bool("ShowContacts", True)
    show_legend = as_bool("ShowLegend", True)
    edge = Color.FromArgb(70, 75, 85)
    # Large IFC models: label only what changed, so the view stays readable.
    classification = {r["id"]: r["classification"] for r in payload.get("elements", [])}
    crowded = len(entries) > 30
    if crowded and show_labels:
        note(Level.Remark, "{} elements: labels are shown only on changed or highlighted "
             "elements.".format(len(entries)))
    for entry in entries:
        box = bounds(entry["box"])
        rgb = entry["color"]
        mesh = add_mesh(entry["box"], display_material(rgb, transparency))
        Geometry.append(mesh if "mesh" in entry["box"] else box.ToBrep())
        Colors.append(Color.FromArgb(*rgb))
        Materials.append(gh_material(rgb, transparency))
        ElementIDs.append(entry["id"])
        preview.box = G.BoundingBox.Union(preview.box, box)
        if crowded and classification.get(entry["id"]) == "unchanged" and not entry["highlighted"]:
            continue
        if show_labels:
            LabelPoints.append(top_anchor(entry["box"]))
            LabelText.append(entry["label"])
            preview.labels.append((LabelPoints[-1], entry["label"]))

    contact_rgb = palette["contact"]
    if show_contacts:
        for entry in entries:
            if entry["contact_changed"] and not (
                crowded and classification.get(entry["id"]) == "unchanged"):
                box = entry["box"]
                radius = min(0.25, min(b - a for a, b in zip(box["lo"][:2], box["hi"][:2])) * 0.4)
                ring = G.Circle(top_anchor(box), radius * scale).ToNurbsCurve()
                ContactMarks.append(ring)
                preview.curves.append((ring, Color.FromArgb(*contact_rgb), 3))
        if ContactMarks:
            legend.append("Rings | changed geometric contacts #{:02X}{:02X}{:02X}".format(*contact_rgb))
    ContactMaterial = gh_material(contact_rgb)

    for prior in prior_boxes:
        ghost = bounds(prior)
        ghost_mesh = add_mesh(prior, display_material(palette["ghost"], 0.82))
        GhostGeometry.append(ghost_mesh if "mesh" in prior else ghost.ToBrep())
        preview.box = G.BoundingBox.Union(preview.box, ghost)
    GhostMaterial = gh_material(palette["ghost"], 0.82)

    highlight_colour = Color.FromArgb(*palette["highlight"])
    for entry in entries:
        if entry["highlighted"]:
            for curve in bounds(entry["box"]).ToBrep().DuplicateEdgeCurves():
                HighlightGeometry.append(curve)
                preview.curves.append((curve, highlight_colour, 4))
    HighlightMaterial = gh_material(palette["highlight"])

    total = payload.get("net_delta_m3")
    total_text = "total net {:+.3f} m³".format(total) if isinstance(total, (int, float)) else ""
    if total_text:
        legend.insert(1, "Whole model: " + total_text)
    if show_legend:
        Legend = "\n".join(legend)
        preview.legend = [swatch(line) for line in legend]

    # A new model (another IFC file) is framed once in the active Rhino view.
    source = json.dumps(payload.get("source", "frame"))
    if getattr(preview, "source", None) != source and preview.box.IsValid:
        preview.source = source
        view = Rhino.RhinoDoc.ActiveDoc.Views.ActiveView
        if view is not None:
            view.ActiveViewport.ZoomBoundingBox(preview.box)
            view.Redraw()

    status = ["Mode {}: {}".format(mode, SHORT_NAMES[mode])]
    if filter_ids:
        status.append("{} shown".format(len(entries)))
    if total_text:
        status.append(total_text)
    ghenv.Component.Message = " | ".join(status)
except Waiting:
    pass
except (InputError, ValueError) as error:
    if preview is not None:
        preview.clear_data()
    note(Level.Error, str(error))
    ghenv.Component.Message = "Check inputs"
