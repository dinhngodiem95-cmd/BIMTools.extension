# -*- coding: utf-8 -*-
"""Mở nhanh 3D cắt theo mặt bằng / mặt cắt / mặt đứng (thay Orient to View)."""
from pyrevit import revit, DB, forms, script

doc = revit.doc
uidoc = revit.uidoc
active = revit.active_view

PLAN_TYPES = [DB.ViewType.FloorPlan, DB.ViewType.CeilingPlan, DB.ViewType.EngineeringPlan,
              DB.ViewType.AreaPlan]
SECT_TYPES = [DB.ViewType.Section, DB.ViewType.Elevation, DB.ViewType.Detail]
MM = 1.0 / 304.8
SKIP_CATS = [int(DB.BuiltInCategory.OST_Cameras), int(DB.BuiltInCategory.OST_SectionBox)]


def is_source(v):
    return (isinstance(v, DB.View) and not v.IsTemplate and
            (v.ViewType in PLAN_TYPES or v.ViewType in SECT_TYPES))


def view_label(v):
    names = {DB.ViewType.FloorPlan: u"Mặt bằng", DB.ViewType.CeilingPlan: u"MB trần",
             DB.ViewType.EngineeringPlan: u"MB kết cấu", DB.ViewType.AreaPlan: u"MB diện tích",
             DB.ViewType.Section: u"Mặt cắt", DB.ViewType.Elevation: u"Mặt đứng",
             DB.ViewType.Detail: u"Chi tiết"}
    return u"{}: {}".format(names.get(v.ViewType, u"View"), v.Name)


# ---------------------------------------------------------------- chọn view nguồn
sources = []
for eid in uidoc.Selection.GetElementIds():       # view chọn trong Project Browser
    e = doc.GetElement(eid)
    if is_source(e):
        sources.append(e)
if not sources and is_source(active):
    sources = [active]
if not sources:
    class VItem(forms.TemplateListItem):
        @property
        def name(self):
            return view_label(self.item)
    allv = [v for v in DB.FilteredElementCollector(doc).OfClass(DB.View) if is_source(v)]
    allv.sort(key=lambda v: (v.ViewType not in PLAN_TYPES, view_label(v)))
    picked = forms.SelectFromList.show([VItem(v) for v in allv], title=u"3D from View – chọn view",
                                       button_name=u"Mở 3D", multiselect=False)
    if not picked:
        script.exit()
    sources = [picked]


# ---------------------------------------------------------------- tính section box
def level_z(view, plane):
    rng = view.GetViewRange()
    lid = rng.GetLevelId(plane)
    lvl = doc.GetElement(lid) if lid and lid.IntegerValue > 0 else None
    if lvl is None:
        return None
    return lvl.ProjectElevation + rng.GetOffset(plane)


def model_extents(view):
    """Khung bao các đối tượng mô hình đang hiện trong view (khi view không bật Crop)."""
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for e in DB.FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType():
        c = e.Category
        if c is None or c.CategoryType != DB.CategoryType.Model or isinstance(e, DB.RevitLinkInstance):
            continue
        if c.Id.IntegerValue in SKIP_CATS:
            continue
        bb = e.get_BoundingBox(None)
        if bb is None:
            continue
        for i, a in enumerate((bb.Min.X, bb.Min.Y, bb.Min.Z)):
            mn[i] = min(mn[i], a)
        for i, a in enumerate((bb.Max.X, bb.Max.Y, bb.Max.Z)):
            mx[i] = max(mx[i], a)
    if mn[0] > mx[0]:
        return None
    pad = 300 * MM
    return DB.XYZ(mn[0] - pad, mn[1] - pad, mn[2]), DB.XYZ(mx[0] + pad, mx[1] + pad, mx[2])


def plan_box(view):
    crop = view.CropBox
    t = crop.Transform if view.CropBoxActive else DB.Transform.Identity
    if view.CropBoxActive:
        mn, mx = crop.Min, crop.Max
    else:
        ext = model_extents(view)
        if ext is None:
            mn, mx = crop.Min, crop.Max
            t = crop.Transform
        else:
            mn, mx = ext
    gl = view.GenLevel
    base = gl.ProjectElevation if gl else 0.0
    zs = [z for z in (level_z(view, DB.PlanViewPlane.TopClipPlane),
                      level_z(view, DB.PlanViewPlane.BottomClipPlane),
                      level_z(view, DB.PlanViewPlane.ViewDepthPlane),
                      level_z(view, DB.PlanViewPlane.CutPlane)) if z is not None]
    if view.ViewType == DB.ViewType.CeilingPlan:
        zs.append(base)
    if len(zs) < 2:
        zs = [base - 500 * MM, base + 4000 * MM]
    z0, z1 = min(zs), max(zs)
    if z1 - z0 < 100 * MM:
        z1 = z0 + 3000 * MM
    oz = t.Origin.Z
    box = DB.BoundingBoxXYZ()
    box.Transform = t
    box.Min = DB.XYZ(mn.X, mn.Y, z0 - oz)
    box.Max = DB.XYZ(mx.X, mx.Y, z1 - oz)
    return box


def section_box(view):
    crop = view.CropBox
    box = DB.BoundingBoxXYZ()
    box.Transform = crop.Transform
    mn, mx = crop.Min, crop.Max
    zmin, zmax = mn.Z, mx.Z
    # không có far clip (độ sâu quá lớn) -> lấy tối đa 30 m
    p = view.get_Parameter(DB.BuiltInParameter.VIEWER_BOUND_FAR_CLIPPING)
    if (p and p.AsInteger() == 0) or (zmax - zmin) > 100000 * MM:
        zmin = zmax - 30000 * MM
    if zmax - zmin < 10 * MM:
        zmin = zmax - 3000 * MM
    box.Min = DB.XYZ(mn.X, mn.Y, zmin)
    box.Max = DB.XYZ(mx.X, mx.Y, zmax)
    return box


def orientation(view, box):
    t = box.Transform
    c_loc = (box.Min + box.Max) * 0.5
    center = t.OfPoint(c_loc)
    size = (box.Max - box.Min).GetLength()
    if view.ViewType in PLAN_TYPES:
        # nhìn xiên từ góc Đông-Nam (theo hướng của crop) xuống
        fwd = (t.BasisX.Negate() + t.BasisY - DB.XYZ.BasisZ * 0.8).Normalize()
        if view.ViewType == DB.ViewType.CeilingPlan:
            fwd = (t.BasisX.Negate() + t.BasisY + DB.XYZ.BasisZ * 0.8).Normalize()
    else:
        fwd = view.ViewDirection.Negate()
    side = fwd.CrossProduct(DB.XYZ.BasisZ)
    if side.GetLength() < 1e-6:
        up = t.BasisY
    else:
        up = side.CrossProduct(fwd).Normalize()
        if up.Z < 0:
            up = up.Negate()
    eye = center - fwd * size
    return DB.ViewOrientation3D(eye, up, fwd)


def view3d_type():
    for vft in DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType):
        if vft.ViewFamily == DB.ViewFamily.ThreeDimensional:
            return vft.Id
    return None


def clean(name):
    for ch in u'\\:{}[]|;<>?`~':
        name = name.replace(ch, u"-")
    return name


existing = {}
for v in DB.FilteredElementCollector(doc).OfClass(DB.View3D):
    if not v.IsTemplate:
        existing[v.Name] = v

vft = view3d_type()
if vft is None:
    forms.alert(u"Dự án không có loại view 3D.", exitscript=True)

results = []
with revit.Transaction(u"BIM Tools: 3D from View"):
    for src in sources:
        box = plan_box(src) if src.ViewType in PLAN_TYPES else section_box(src)
        name = clean(u"3D - " + src.Name)
        v3 = existing.get(name)
        if v3 is None:
            v3 = DB.View3D.CreateIsometric(doc, vft)
            try:
                v3.Name = name
            except Exception:
                v3.Name = clean(u"3D - {} ({})".format(src.Name, src.Id.IntegerValue))
            existing[v3.Name] = v3
        if v3.IsLocked:
            try:
                v3.Unlock()
            except Exception:
                pass
        v3.IsSectionBoxActive = True
        v3.SetSectionBox(box)
        try:
            v3.SetOrientation(orientation(src, box))
        except Exception:
            pass
        results.append(v3)

target = results[-1]
uidoc.ActiveView = target
for uv in uidoc.GetOpenUIViews():
    if uv.ViewId == target.Id:
        uv.ZoomToFit()
        break
if len(results) > 1:
    forms.toast(u"Đã tạo/cập nhật {} view 3D.".format(len(results)), title=u"3D from View")
