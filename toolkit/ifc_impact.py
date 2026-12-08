"""Design impact for any IFC file (V05). Geometry only.

Pipeline
  load(path)            IFC -> triangle meshes in world metres, matched by GlobalId
  grow(model, sel, mm)  moves every side of the selected elements outwards by mm in plan
  evaluate(model)       exact mesh volumes + pairwise overlaps (voxel sampling) -> net volumes
  compare(a, b)         payload pmi.design_geometry.v1, readable by construction_heatmap

Net volume follows the S4 idea of the frame prototype: where two elements overlap,
the element of higher priority keeps the shared volume
(FOOTING, SLAB > COLUMN > WALL > BEAM > other; ties go to the first ID).
Overlaps are sampled on a voxel lattice, so they carry a sampling error of a few
percent of the overlap itself. Contacts are bounding-box indicators, not exact faces.
No cost, carbon, structural or reinforcement validation.
"""
import hashlib
import os
from itertools import combinations

import numpy as np

SCHEMA = "pmi.design_geometry.v1"
DEFAULT_TYPES = ("IfcColumn", "IfcBeam", "IfcSlab", "IfcWall", "IfcFooting",
                 "IfcMember", "IfcPile", "IfcPlate")
# Order matters: the first matching IFC class wins (IfcWallStandardCase is an IfcWall).
CATEGORIES = (("IfcColumn", "COLUMN", "C"), ("IfcBeam", "BEAM", "B"), ("IfcSlab", "SLAB", "S"),
              ("IfcWall", "WALL", "W"), ("IfcFooting", "FOOTING", "F"),
              ("IfcMember", "MEMBER", "M"), ("IfcPile", "PILE", "P"), ("IfcPlate", "PLATE", "PL"))
PRIORITY = {"FOOTING": 5, "SLAB": 5, "COLUMN": 4, "PILE": 4, "WALL": 3, "BEAM": 2,
            "MEMBER": 1, "PLATE": 1, "OTHER": 0}
CONTACT_TOLERANCE = 0.005   # m, bounding boxes closer than this are "in contact"
MIN_VOLUME = 1e-6           # m3, open or empty meshes below this are skipped
MAX_SAMPLES = 400000        # voxel samples per overlap region

_MODELS = {}      # (path, size, mtime, types) -> model, kept for the Rhino session
_OVERLAPS = {}    # (fingerprint a, fingerprint b) -> m3


# ---------------------------------------------------------------- loading
def _settings(geom):
    settings = geom.settings()
    for name in ("use-world-coords", "USE_WORLD_COORDS"):
        try:
            settings.set(name, True)
            return settings
        except Exception:
            try:
                settings.set(getattr(settings, name), True)
                return settings
            except Exception:
                pass
    raise RuntimeError("This ifcopenshell version cannot return world coordinates.")


def _category(entity):
    for ifc_class, cls, prefix in CATEGORIES:
        if entity.is_a(ifc_class):
            return cls, prefix
    return "OTHER", "E"


def _material(entity):
    try:
        import ifcopenshell.util.element as util
        material = util.get_material(entity)
    except Exception:
        return ""
    if material is None:
        return ""
    for attribute in ("Name", "LayerSetName", "MaterialSetName"):
        value = getattr(material, attribute, None)
        if value:
            return str(value)
    return material.is_a()


def load(path, types=DEFAULT_TYPES):
    """Read an IFC file once per Rhino session (re-read when the file changes)."""
    path = os.path.abspath(str(path).strip().strip('"'))
    if not os.path.isfile(path):
        raise ValueError("IFC file not found: " + path)
    stat = os.stat(path)
    key = (path, stat.st_size, stat.st_mtime, tuple(types))
    if key in _MODELS:
        return _MODELS[key]
    import ifcopenshell
    import ifcopenshell.geom as geom
    ifc = ifcopenshell.open(path)
    products = []
    for ifc_class in types:
        try:
            products += ifc.by_type(ifc_class)
        except RuntimeError:
            raise ValueError("'{}' is not an IFC class of schema {}.".format(ifc_class, ifc.schema))
    products = list({p.id(): p for p in products if p.Representation is not None}.values())
    raw, skipped = [], []
    if products:
        iterator = geom.iterator(_settings(geom), ifc, max(1, (os.cpu_count() or 2) - 1),
                                 include=products)
        if iterator.initialize():
            while True:
                shape = iterator.get()
                entity = ifc.by_id(shape.id)
                verts = np.array(shape.geometry.verts, dtype=float).reshape(-1, 3)
                faces = np.array(shape.geometry.faces, dtype=np.int64).reshape(-1, 3)
                mesh = _clean(verts, faces)
                if mesh is None or _volume(*mesh) < MIN_VOLUME:
                    skipped.append("{} {}".format(entity.is_a(), entity.GlobalId))
                else:
                    raw.append((entity, mesh))
                if not iterator.next():
                    break
    if not raw:
        raise ValueError("No closed solid of type {} found in {}.".format(
            ", ".join(types), os.path.basename(path)))
    model = dict(path=path, schema=ifc.schema, elements={}, skipped=skipped)
    for entity, (verts, faces) in raw:
        cls, prefix = _category(entity)
        model["elements"][entity.GlobalId] = dict(
            guid=entity.GlobalId, ifc_type=entity.is_a(), name=entity.Name or "",
            cls=cls, prefix=prefix, material=_material(entity), verts=verts, faces=faces)
    _label(model["elements"])
    _MODELS[key] = model
    return model


def _clean(verts, faces):
    if len(verts) == 0 or len(faces) == 0:
        return None
    verts = np.round(verts, 6)
    return verts, faces


def _label(elements, taken=()):
    """Readable IDs (C01, B03, W12...) ordered by storey height, then x, then y."""
    used = set(taken)
    by_prefix = {}
    for element in elements.values():
        if "id" not in element:
            by_prefix.setdefault(element["prefix"], []).append(element)
    for prefix, group in by_prefix.items():
        group.sort(key=lambda e: (round(float(e["verts"][:, 2].min()), 2),
                                  round(float(e["verts"][:, 0].min()), 2),
                                  round(float(e["verts"][:, 1].min()), 2), e["guid"]))
        width = max(2, len(str(len(group) + len(used))))
        number = 1
        for element in group:
            while "{}{:0{}d}".format(prefix, number, width) in used:
                number += 1
            element["id"] = "{}{:0{}d}".format(prefix, number, width)
            used.add(element["id"])
            number += 1


def match(baseline, revised):
    """Give the elements of a revised model the IDs of the baseline (same GlobalId)."""
    known = {g: e["id"] for g, e in baseline["elements"].items()}
    for guid, element in revised["elements"].items():
        element.pop("id", None)
        if guid in known:
            element["id"] = known[guid]
    _label(revised["elements"], taken=known.values())
    return revised


# ---------------------------------------------------------------- selection and change
def select(model, text):
    """'IfcColumn', 'C01, C02', a GlobalId, or 'all'. Returns the GlobalIds and unknown tokens."""
    tokens = [t.strip() for t in str(text or "").replace(";", ",").replace("\n", ",").split(",")]
    chosen, unknown = [], []
    for token in filter(None, tokens):
        low = token.lower()
        hits = [g for g, e in model["elements"].items()
                if low == "all" or e["id"].lower() == low or g == token
                or e["ifc_type"].lower() == low or _is_a(e, low)]
        if not hits:
            unknown.append(token)
        chosen += [g for g in hits if g not in chosen]
    return chosen, unknown


def _is_a(element, low):
    for ifc_class, cls, _ in CATEGORIES:
        if ifc_class.lower() == low and element["cls"] == cls:
            return True
    return False


def grow(model, guids, millimetres, axes="xy"):
    """Copy of the model where each side of the chosen elements moves outwards by millimetres.

    Scaling about the bounding-box centre, per world axis: exact for boxes aligned with
    the axes, approximate for rotated or curved elements.
    """
    delta = float(millimetres) / 1000.0
    elements = dict(model["elements"])
    for guid in guids:
        element = dict(elements[guid])
        verts = element["verts"].copy()
        lo, hi = verts.min(axis=0), verts.max(axis=0)
        centre = (lo + hi) / 2
        for axis, name in enumerate("xyz"):
            if name in axes:
                size = hi[axis] - lo[axis]
                if size + 2 * delta <= 1e-4:
                    raise ValueError("{} would vanish: it is only {:.0f} mm wide in {}.".format(
                        element["id"], size * 1000, name))
                verts[:, axis] = centre[axis] + (verts[:, axis] - centre[axis]) * (size + 2 * delta) / size
        element["verts"] = np.round(verts, 6)
        elements[guid] = element
    return dict(model, elements=elements)


# ---------------------------------------------------------------- geometry
def _volume(verts, faces):
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    return abs(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0)


def _fingerprint(element):
    digest = hashlib.sha1()
    digest.update(np.round(element["verts"], 5).tobytes())
    digest.update(element["faces"].tobytes())
    return digest.hexdigest()[:16]


def _inside(points, tris):
    """Ray parity test along +z. points (n,3), tris (t,3,3)."""
    if len(tris) == 0:
        return np.zeros(len(points), dtype=bool)
    x, y, z = (tris[:, :, k] for k in range(3))
    det = (y[:, 1] - y[:, 2]) * (x[:, 0] - x[:, 2]) + (x[:, 2] - x[:, 1]) * (y[:, 0] - y[:, 2])
    keep = np.abs(det) > 1e-14
    x, y, z, det = x[keep], y[keep], z[keep], det[keep]
    result = np.zeros(len(points), dtype=bool)
    step = max(1, 3000000 // max(1, len(det)))
    for start in range(0, len(points), step):
        p = points[start:start + step]
        px, py, pz = p[:, :1], p[:, 1:2], p[:, 2:3]
        l1 = ((y[:, 1] - y[:, 2]) * (px - x[:, 2]) + (x[:, 2] - x[:, 1]) * (py - y[:, 2])) / det
        l2 = ((y[:, 2] - y[:, 0]) * (px - x[:, 2]) + (x[:, 0] - x[:, 2]) * (py - y[:, 2])) / det
        l3 = 1 - l1 - l2
        hit = (l1 > 0) & (l2 > 0) & (l3 > 0)
        height = l1 * z[:, 0] + l2 * z[:, 1] + l3 * z[:, 2]
        result[start:start + step] = ((hit & (height > pz)).sum(axis=1) % 2) == 1
    return result


def _samples(lo, hi):
    """Voxel centres of a fixed world lattice inside [lo, hi], and the voxel volume."""
    size = np.maximum(hi - lo, 1e-9)
    step = 0.02
    while np.prod(np.ceil(size / step)) > MAX_SAMPLES:
        step *= 2
    # A fixed odd offset keeps sample points off the vertices of round-numbered models.
    offset = np.array([0.5003, 0.5007, 0.5011]) * step
    axes = []
    for k in range(3):
        first = np.floor((lo[k] - offset[k]) / step) + 1
        last = np.floor((hi[k] - offset[k]) / step)
        values = np.arange(first, last + 1) * step + offset[k]
        if len(values) == 0:
            return None, 0.0
        axes.append(values)
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    return grid, step ** 3


def _overlap(a, b, box_a, box_b):
    key = (a["fingerprint"], b["fingerprint"])
    if key not in _OVERLAPS:
        lo, hi = np.maximum(box_a[0], box_b[0]), np.minimum(box_a[1], box_b[1])
        volume = 0.0
        points, cell = _samples(lo, hi)
        if points is not None:
            tris_a, tris_b = a["verts"][a["faces"]], b["verts"][b["faces"]]
            near = lambda t: t[(t[:, :, 0].max(1) >= lo[0]) & (t[:, :, 0].min(1) <= hi[0])
                               & (t[:, :, 1].max(1) >= lo[1]) & (t[:, :, 1].min(1) <= hi[1])
                               & (t[:, :, 2].max(1) >= lo[2])]
            inside = _inside(points, near(tris_a))
            if inside.any():
                inside[inside] = _inside(points[inside], near(tris_b))
            volume = float(inside.sum()) * cell
        _OVERLAPS[key] = _OVERLAPS[key[::-1]] = volume
    return _OVERLAPS[key]


def _contact_patch(box_a, box_b):
    """Bounding-box contact: the thinnest axis of the shared box is the contact axis."""
    lo, hi = np.maximum(box_a[0], box_b[0]), np.minimum(box_a[1], box_b[1])
    gap = hi - lo
    if (gap < -CONTACT_TOLERANCE).any():
        return None
    axis = int(np.argmin(gap))
    lo, hi = [round(float(v), 6) for v in lo], [round(float(v), 6) for v in hi]
    middle = round((lo[axis] + hi[axis]) / 2, 6)
    lo[axis] = hi[axis] = middle
    area = float(np.prod([max(0.0, hi[k] - lo[k]) for k in range(3) if k != axis]))
    if area <= 1e-6:
        return None
    return dict(axis=axis, lo=lo, hi=hi, area_m2=round(area, 6))


def evaluate(model):
    """Gross, net and contacts for every element, in the shape of design_impact.evaluate."""
    items = []
    for guid, element in model["elements"].items():
        element = dict(element)
        element["fingerprint"] = _fingerprint(element)
        lo, hi = element["verts"].min(axis=0), element["verts"].max(axis=0)
        items.append((element, (lo, hi)))
    items.sort(key=lambda item: item[0]["id"])
    lost = {e["id"]: 0.0 for e, _ in items}
    contacts, overlaps = [], []
    for (a, box_a), (b, box_b) in combinations(items, 2):
        if ((box_a[0] > box_b[1] + CONTACT_TOLERANCE).any()
                or (box_b[0] > box_a[1] + CONTACT_TOLERANCE).any()):
            continue
        patch = _contact_patch(box_a, box_b)
        shared = _overlap(a, b, box_a, box_b)
        if shared > 0:
            overlaps.append(dict(ids=[a["id"], b["id"]], volume_m3=round(shared, 9)))
            loser = b if PRIORITY[a["cls"]] >= PRIORITY[b["cls"]] else a
            lost[loser["id"]] += shared
        if patch is not None:
            contacts.append(dict(ids=[a["id"], b["id"]], patches=[patch], area_m2=patch["area_m2"]))
    elements = {}
    for element, (lo, hi) in items:
        gross = _volume(element["verts"], element["faces"])
        net = max(0.0, gross - lost[element["id"]])
        size = hi - lo
        elements[element["id"]] = dict(
            cls=element["cls"], lo=[round(float(v), 6) for v in lo],
            hi=[round(float(v), 6) for v in np.maximum(hi, lo + 1e-6)],
            material=element["material"], fingerprint=element["fingerprint"],
            guid=element["guid"], ifc_type=element["ifc_type"], name=element["name"],
            gross_m3=round(gross, 9), net_m3=round(net, 9),
            surface_indicator_m2=round(float(2 * (size[0]*size[1] + size[1]*size[2] + size[0]*size[2])), 6),
            mesh=dict(v=[round(float(v), 4) for v in element["verts"].ravel()],
                      f=[int(i) for i in element["faces"].ravel()]))
    digest = hashlib.sha1("".join(sorted(e["fingerprint"] for e in elements.values())).encode())
    return dict(id="ifc-" + digest.hexdigest()[:12], source=os.path.basename(model["path"]),
                elements=elements,
                gross_m3=sum(e["gross_m3"] for e in elements.values()),
                net_m3=sum(e["net_m3"] for e in elements.values()),
                contacts=contacts, overlaps=overlaps)


def compare(baseline, revision):
    """Same rows as design_impact.compare, so the Heatmap reads it unchanged."""
    from design_impact import compare as frame_compare
    payload = frame_compare(baseline, revision)
    payload["source"] = dict(baseline=baseline.get("source"), revision=revision.get("source"))
    payload["warnings"] = [
        "Net volume: overlaps sampled on a voxel lattice, priority FOOTING/SLAB > COLUMN > "
        "WALL > BEAM > other.",
        "Contacts are bounding-box indicators, not exact contact faces.",
        "Geometry only: no cost, carbon, structural or reinforcement validation."]
    return payload


def impact(path, revised_path="", selection="", millimetres=0.0, axes="xy",
           types=DEFAULT_TYPES):
    """One call for the Engine: returns (payload, info)."""
    base = load(path, types)
    info = dict(selected=[], unknown=[], skipped=len(base["skipped"]), mode="grow")
    if revised_path and str(revised_path).strip():
        other = match(base, load(revised_path, types))
        info["mode"] = "two files"
        return compare(evaluate(base), evaluate(other)), info
    guids, unknown = select(base, selection)
    info["selected"] = [base["elements"][g]["id"] for g in guids]
    info["unknown"] = unknown
    after = grow(base, guids, millimetres, axes) if guids and millimetres else base
    return compare(evaluate(base), evaluate(after)), info


def variants(path, selection, values_mm, axes="xy", types=DEFAULT_TYPES):
    """Optimizer: one payload and metrics per growth value."""
    base = load(path, types)
    guids, unknown = select(base, selection)
    if not guids:
        raise ValueError("Selection '{}' matches no element.".format(selection))
    reference = evaluate(base)
    rows = []
    for mm in values_mm:
        after = evaluate(grow(base, guids, mm, axes) if mm else base)
        payload = compare(reference, after)
        plan = 0.0
        for guid in guids:
            e = after["elements"][base["elements"][guid]["id"]]
            plan += (e["hi"][0] - e["lo"][0]) * (e["hi"][1] - e["lo"][1])
        counts = {}
        for row in payload["elements"]:
            counts[row["classification"]] = counts.get(row["classification"], 0) + 1
        rows.append(dict(grow_mm=mm, payload=payload, metrics=dict(
            net_delta_m3=payload["net_delta_m3"], net_m3=after["net_m3"],
            indirect=counts.get("indirect", 0), plan_area_m2=plan)))
    return rows, unknown


def pareto(rows, objectives):
    """Indices of rows not dominated on the given {metric: 'min'|'max'} objectives."""
    sign = {k: (1 if v == "min" else -1) for k, v in objectives.items()}
    vectors = [[sign[k] * r["metrics"][k] for k in sign] for r in rows]
    front = []
    for i, v in enumerate(vectors):
        dominated = any(all(a <= b + 1e-12 for a, b in zip(w, v))
                        and any(a < b - 1e-12 for a, b in zip(w, v))
                        for j, w in enumerate(vectors) if j != i)
        if not dominated:
            front.append(i)
    return front
