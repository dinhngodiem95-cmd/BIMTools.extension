# -*- coding: utf-8 -*-
"""Tô màu theo Category trong view hiện tại (override Visibility/Graphics của view)."""
from pyrevit import revit, DB, forms, script

doc = revit.doc
view = revit.active_view
output = script.get_output()

# Bảng màu dễ phân biệt (R, G, B)
PALETTE = [
    (230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48),
    (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60), (250, 190, 190),
    (0, 128, 128), (230, 190, 255), (170, 110, 40), (255, 250, 200), (128, 0, 0),
    (170, 255, 195), (128, 128, 0), (255, 215, 180), (0, 0, 128), (128, 128, 128),
]

# Màu gợi ý cho category hay gặp (giữ cố định giữa các lần chạy)
FIXED = {
    DB.BuiltInCategory.OST_Walls: (230, 190, 140),
    DB.BuiltInCategory.OST_Floors: (160, 160, 160),
    DB.BuiltInCategory.OST_StructuralColumns: (230, 25, 75),
    DB.BuiltInCategory.OST_Columns: (240, 110, 110),
    DB.BuiltInCategory.OST_StructuralFraming: (0, 130, 200),
    DB.BuiltInCategory.OST_Doors: (145, 30, 180),
    DB.BuiltInCategory.OST_Windows: (70, 200, 240),
    DB.BuiltInCategory.OST_CurtainWallPanels: (120, 200, 255),
    DB.BuiltInCategory.OST_CurtainWallMullions: (60, 60, 60),
    DB.BuiltInCategory.OST_Roofs: (170, 110, 40),
    DB.BuiltInCategory.OST_Ceilings: (255, 250, 200),
    DB.BuiltInCategory.OST_Stairs: (245, 130, 48),
    DB.BuiltInCategory.OST_StairsRailing: (128, 128, 0),
    DB.BuiltInCategory.OST_GenericModel: (60, 180, 75),
    DB.BuiltInCategory.OST_StructuralFoundation: (128, 0, 0),
    DB.BuiltInCategory.OST_Furniture: (240, 50, 230),
    DB.BuiltInCategory.OST_PlumbingFixtures: (0, 128, 128),
    DB.BuiltInCategory.OST_Ramps: (255, 215, 180),
}

FIXED_INT = dict((int(k), v) for k, v in FIXED.items())


def solid_fill_id():
    for fp in DB.FilteredElementCollector(doc).OfClass(DB.FillPatternElement):
        pat = fp.GetFillPattern()
        if pat.IsSolidFill and pat.Target == DB.FillPatternTarget.Drafting:
            return fp.Id
    return DB.ElementId.InvalidElementId


def categories_in_view():
    counts = {}
    for e in DB.FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType():
        cat = e.Category
        if cat is None or cat.CategoryType != DB.CategoryType.Model:
            continue
        if cat.Parent is not None:
            cat = cat.Parent
        if not cat.AllowsBoundParameters and cat.Id.IntegerValue > 0:
            continue
        key = cat.Id.IntegerValue
        if key not in counts:
            counts[key] = [cat, 0]
        counts[key][1] += 1
    return sorted(counts.values(), key=lambda x: x[0].Name)


def swatch(rgb):
    return '<span style="display:inline-block;width:40px;height:14px;background:rgb({},{},{});border:1px solid #444"></span>'.format(*rgb)


# ---------------------------------------------------------------- kiểm tra view
if view.ViewTemplateId != DB.ElementId.InvalidElementId:
    tpl = doc.GetElement(view.ViewTemplateId)
    forms.alert(u"View \"{}\" đang gắn View Template \"{}\" nên không đổi được màu.\n"
                u"Bỏ View Template của view (Properties → View Template → <None>) rồi chạy lại.".format(view.Name, tpl.Name),
                title=u"Tô màu Category", exitscript=True)

A_AUTO = u"Tô màu theo Category"
A_PICK = u"Tô màu – tự chọn màu từng Category"
A_CLEAR = u"Xóa màu đã tô"
action = forms.CommandSwitchWindow.show(
    [A_AUTO, A_PICK, A_CLEAR],
    message=u"View: {}".format(view.Name))
if not action:
    script.exit()

if action == A_CLEAR:
    # Xoá màu của MỌI category mô hình đang được tô trong view (không cần chọn)
    n = 0
    with revit.Transaction(u"BIM Tools: Xóa màu Category"):
        for c in doc.Settings.Categories:
            if c.CategoryType != DB.CategoryType.Model:
                continue
            try:
                o = view.GetCategoryOverrides(c.Id)
                if o.SurfaceForegroundPatternColor.IsValid or o.CutForegroundPatternColor.IsValid:
                    view.SetCategoryOverrides(c.Id, DB.OverrideGraphicSettings())
                    n += 1
            except Exception:
                pass
    forms.alert(u"Đã xóa màu {} category trong view "{}".".format(n, view.Name))
    script.exit()

cats = categories_in_view()
if not cats:
    forms.alert(u"Không có đối tượng mô hình nào trong view.", exitscript=True)

class CatItem(forms.TemplateListItem):
    def __init__(self, cat, count):
        forms.TemplateListItem.__init__(self, cat, checked=True)
        self._label = u"{} ({})".format(cat.Name, count)

    @property
    def name(self):
        return self._label


items = [CatItem(c, n) for c, n in cats]
picked = forms.SelectFromList.show(items, title=action + u" – chọn Category", multiselect=True,
                                   button_name=u"Thực hiện")
if not picked:
    script.exit()



LEVELS = [(u"Nhạt (khuyên dùng)", 0.45), (u"Rất nhạt", 0.7), (u"Đậm (màu gốc)", 0.0)]
lv = forms.CommandSwitchWindow.show([x[0] for x in LEVELS], message=u"Mức độ màu")
if not lv:
    script.exit()
light = dict(LEVELS)[lv]


def lighten(rgb, k):
    return tuple(int(round(c + (255 - c) * k)) for c in rgb)


# màu người dùng đã chọn ở các lần trước (lưu trong cấu hình pyRevit)
cfg = script.get_config()
saved = {}
try:
    for kv in (cfg.get_option("custom_colors", "") or "").split(";"):
        if kv:
            k, v = kv.split("=")
            saved[int(k)] = tuple(int(x) for x in v.split(","))
except Exception:
    saved = {}


def pick_color(title, rgb):
    import clr
    clr.AddReference("System.Windows.Forms")
    clr.AddReference("System.Drawing")
    from System.Windows.Forms import ColorDialog, DialogResult
    from System.Drawing import Color as DColor
    dlg = ColorDialog()
    dlg.FullOpen = True
    dlg.Color = DColor.FromArgb(rgb[0], rgb[1], rgb[2])
    forms.alert(u"Chọn màu cho: {}".format(title), title=u"Tô màu Category", warn_icon=False)
    if dlg.ShowDialog() == DialogResult.OK:
        return (dlg.Color.R, dlg.Color.G, dlg.Color.B)
    return None

solid = solid_fill_id()
used = set(FIXED.values())
spare = [p for p in PALETTE if p not in used]
legend = []
with revit.Transaction(u"BIM Tools: Tô màu Category"):
    i = 0
    for c in picked:
        cid = c.Id.IntegerValue
        rgb = saved.get(cid) or FIXED_INT.get(cid)
        if rgb is None:
            rgb = spare[i % len(spare)] if spare else PALETTE[i % len(PALETTE)]
            i += 1
        if action == A_PICK:
            chosen = pick_color(c.Name, rgb)
            if chosen:
                rgb = chosen
                saved[cid] = chosen
        if cid in saved and saved[cid] == rgb:
            final = rgb          # màu tự chọn: giữ đúng màu người dùng chọn
        else:
            final = lighten(rgb, light)
        rgb = final
        col = DB.Color(rgb[0], rgb[1], rgb[2])
        ogs = DB.OverrideGraphicSettings()
        ogs.SetSurfaceForegroundPatternId(solid)
        ogs.SetSurfaceForegroundPatternColor(col)
        ogs.SetCutForegroundPatternId(solid)
        ogs.SetCutForegroundPatternColor(col)
        try:
            view.SetCategoryOverrides(c.Id, ogs)
            legend.append((c.Name, rgb))
        except Exception:
            pass

if action == A_PICK:
    cfg.custom_colors = u";".join(u"{}={},{},{}".format(k, *v) for k, v in saved.items())
    script.save_config()

output.print_md(u"### Màu theo Category – view *{}*".format(view.Name))
for name, rgb in legend:
    output.print_html(u'{} &nbsp; {}'.format(swatch(rgb), name))
output.print_md(u"\n*Chạy lại nút và chọn **Xóa màu đã tô** để trả về như cũ.*")
