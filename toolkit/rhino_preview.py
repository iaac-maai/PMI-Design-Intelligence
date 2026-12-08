"""Viewport preview for the PMI Heatmap, so no Custom Preview or Text Tag is needed.

One display conduit per Heatmap component. The conduit checks at every redraw that
its component still exists, is enabled and belongs to the active Grasshopper
document, so deleting or disabling the component also hides the drawing.
This module is imported once per Rhino session, which keeps the conduit class stable.
"""
import Rhino
import Grasshopper
from System.Drawing import Color, Rectangle

VERSION = 6  # the Heatmap reloads an older copy of this module left by V04
TEXT = Color.FromArgb(35, 38, 45)


class HeatmapConduit(Rhino.Display.DisplayConduit):
    __namespace__ = "PMI.DesignIntelligence"

    def __init__(self):
        super().__init__()
        self.component = None
        self.clear_data()

    def clear_data(self):
        self.meshes = []      # (mesh, DisplayMaterial, edge colour or None)
        self.lines = []       # (Line[] crease edges of an IFC mesh, colour)
        self.curves = []      # (curve, colour, thickness)
        self.labels = []      # (point, text)
        self.legend = []      # (text, swatch colour or None)
        self.box = Rhino.Geometry.BoundingBox.Empty

    def _visible(self):
        component = self.component
        try:
            document = component.OnPingDocument()
            # Preview on/off is ignored on purpose: with it on, Grasshopper would also
            # draw the advanced Geometry outputs a second time. Disable the component
            # (Ctrl+E) to hide the drawing.
            if document is None or component.Locked:
                return False
            canvas = Grasshopper.Instances.ActiveCanvas
            return (canvas is not None and canvas.Document is not None
                    and canvas.Document.DocumentID == document.DocumentID)
        except Exception:
            return False

    def CalculateBoundingBox(self, e):
        if self.box.IsValid and self._visible():
            e.IncludeBoundingBox(self.box)

    def CalculateBoundingBoxZoomExtents(self, e):
        """So the Rhino command ZoomExtents (ZE) frames the Heatmap drawing."""
        if self.box.IsValid and self._visible():
            e.IncludeBoundingBox(self.box)

    def PostDrawObjects(self, e):
        if not self._visible():
            return
        for mesh, material, edge in self.meshes:
            e.Display.DrawMeshShaded(mesh, material)
            if edge is not None:
                e.Display.DrawMeshWires(mesh, edge)
        for lines, colour in self.lines:
            e.Display.DrawLines(lines, colour)
        for curve, colour, thickness in self.curves:
            e.Display.DrawCurve(curve, colour, thickness)

    def DrawForeground(self, e):
        if not self._visible():
            return
        for point, text in self.labels:
            e.Display.Draw2dText(text, TEXT, point, True, 13)
        y = 48  # below the viewport title tab
        for text, swatch in self.legend:
            x = 20
            if swatch is not None:
                e.Display.Draw2dRectangle(Rectangle(x, y - 6, 12, 12), TEXT, 1, swatch)
                x += 20
            e.Display.Draw2dText(text, TEXT, Rhino.Geometry.Point2d(x, y), False, 13)
            y += 20


_CONDUITS = {}


def preview_for(component):
    """Return the conduit of this component, creating and enabling it once."""
    key = str(component.InstanceGuid)
    conduit = _CONDUITS.get(key)
    if conduit is None:
        conduit = HeatmapConduit()
        _CONDUITS[key] = conduit
    conduit.component = component
    conduit.Enabled = True
    return conduit


def clear(component):
    conduit = _CONDUITS.get(str(component.InstanceGuid))
    if conduit is not None:
        conduit.clear_data()
