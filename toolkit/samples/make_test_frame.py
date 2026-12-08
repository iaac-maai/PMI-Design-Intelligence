"""Builds a small concrete frame IFC (2 x 1 bays, 1 storey) for testing V05."""
import sys
import numpy as np
import ifcopenshell, ifcopenshell.api as api
out = sys.argv[1]
f = api.run("project.create_file", version="IFC4")
project = api.run("root.create_entity", f, ifc_class="IfcProject", name="PMI test frame")
api.run("unit.assign_unit", f)  # metres
ctx = api.run("context.add_context", f, context_type="Model")
body = api.run("context.add_context", f, context_type="Model", context_identifier="Body",
               target_view="MODEL_VIEW", parent=ctx)
site = api.run("root.create_entity", f, ifc_class="IfcSite", name="Site")
bldg = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Frame")
storey = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Level 1")
api.run("aggregate.assign_object", f, relating_object=project, products=[site])
api.run("aggregate.assign_object", f, relating_object=site, products=[bldg])
api.run("aggregate.assign_object", f, relating_object=bldg, products=[storey])
concrete = api.run("material.add_material", f, name="C30/37", category="concrete")

def box(cls, name, lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    e = api.run("root.create_entity", f, ifc_class=cls, name=name)
    size = (hi - lo) * 1000  # profile and depth in file units (mm); placement in metres
    prof = f.create_entity("IfcRectangleProfileDef", ProfileType="AREA", XDim=float(size[0]), YDim=float(size[1]))
    rep = api.run("geometry.add_profile_representation", f, context=body, profile=prof, depth=float(size[2]) / 1000)  # depth is taken in metres
    api.run("geometry.assign_representation", f, product=e, representation=rep)
    m = np.eye(4); m[:3, 3] = [(lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]]
    api.run("geometry.edit_object_placement", f, product=e, matrix=m)
    api.run("spatial.assign_container", f, relating_structure=storey, products=[e])
    api.run("material.assign_material", f, products=[e], material=concrete)
    return e

H, sx, sy, c, bw, bd, t = 3.5, 6.0, 6.0, 0.4, 0.3, 0.5, 0.2
for i in range(3):
    for j in range(2):
        x, y = i*sx, j*sy
        box("IfcColumn", "Column", (x-c/2, y-c/2, 0), (x+c/2, y+c/2, H-t))
for j in range(2):
    for i in range(2):
        box("IfcBeam", "Beam X", (i*sx, j*sy-bw/2, H-t-bd), ((i+1)*sx, j*sy+bw/2, H-t))
for i in range(3):
    box("IfcBeam", "Beam Y", (i*sx-bw/2, 0, H-t-bd), (i*sx+bw/2, sy, H-t))
box("IfcSlab", "Slab", (-0.2, -0.2, H-t), (2*sx+0.2, sy+0.2, H))
open(out, "w", encoding="utf-8").write(f.to_string())
print("written", out)
