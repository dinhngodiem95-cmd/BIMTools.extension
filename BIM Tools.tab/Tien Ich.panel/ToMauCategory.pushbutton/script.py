# -*- coding: utf-8 -*-
"""Tô màu theo Category trong view hiện tại, với dải màu tự tạo."""
import os
import clr
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
from System.Windows.Forms import ColorDialog, DialogResult
from System.Drawing import Color as DColor
from System.Windows import Thickness, VerticalAlignment
from System.Windows.Controls import Button, CheckBox, DockPanel, TextBlock, Dock
from System.Windows.Media import SolidColorBrush, Color as WColor, Brushes

from pyrevit import revit, DB, forms, script

doc = revit.doc
view = revit.active_view
XAML = os.path.join(os.path.dirname(__file__), "ui.xaml")
cfg = script.get_config()

# ---------------------------------------------------------------- dải màu có sẵn
PALETTES = [
    (u"Mặc định (tươi)", [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48),
                          (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60), (0, 128, 128),
                          (170, 110, 40), (128, 0, 0)]),
    (u"Pastel", [(255, 179, 186), (255, 223, 186), (255, 255, 186), (186, 255, 201), (186, 225, 255),
                 (218, 191, 255), (255, 204, 229), (204, 255, 229), (229, 229, 204), (204, 229, 255)]),
    (u"Kiến trúc (đất, gỗ, đá)", [(222, 203, 164), (181, 148, 110), (140, 123, 104), (200, 200, 190),
                                   (160, 175, 160), (120, 144, 156), (210, 180, 140), (188, 143, 143),
                                   (176, 196, 222), (245, 222, 179)]),
    (u"Lạnh (xanh – xám)", [(38, 70, 83), (42, 157, 143), (69, 123, 157), (168, 218, 220), (29, 53, 87),
                             (100, 130, 160), (140, 170, 190), (180, 200, 210), (90, 110, 120), (200, 220, 230)]),
    (u"Nóng (đỏ – cam – vàng)", [(230, 57, 70), (244, 162, 97), (233, 196, 106), (231, 111, 81), (255, 183, 3),
                                  (251, 133, 0), (214, 40, 40), (247, 127, 0), (252, 191, 73), (234, 226, 183)]),
]


def parse_colors(text):
    out = []
    for part in (text or u"").split(u";"):
        try:
            r, g, b = [int(x) for x in part.split(u",")]
            out.append((r, g, b))
        except Exception:
            pass
    return out


def colors_text(cols):
    return u";".join(u"{},{},{}".format(*c) for c in cols)


custom = parse_colors(cfg.get_option("custom_palette", ""))
if custom:
    PALETTES.append((u"Tự tạo", custom))
else:
    PALETTES.append((u"Tự tạo", list(PALETTES[0][1])))

# màu riêng từng category đã lưu: "id=r,g,b;..."
saved_cat = {}
for kv in (cfg.get_option("custom_colors", "") or "").split(";"):
    try:
        k, v = kv.split("=")
        saved_cat[int(k)] = tuple(int(x) for x in v.split(","))
    except Exception:
        pass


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
        key = cat.Id.IntegerValue
        if key not in counts:
            counts[key] = [cat, 0]
        counts[key][1] += 1
    return sorted(counts.values(), key=lambda x: x[0].Name)


def brush(rgb):
    return SolidColorBrush(WColor.FromRgb(rgb[0], rgb[1], rgb[2]))


def ask_color(rgb):
    dlg = ColorDialog()
    dlg.FullOpen = True
    dlg.Color = DColor.FromArgb(rgb[0], rgb[1], rgb[2])
    if dlg.ShowDialog() == DialogResult.OK:
        return (int(dlg.Color.R), int(dlg.Color.G), int(dlg.Color.B))
    return None


def lighten(rgb, k):
    return tuple(int(round(c + (255 - c) * k)) for c in rgb)


class Row(object):
    def __init__(self, cat, count, rgb):
        self.cat = cat
        self.count = count
        self.rgb = rgb
        self.own = False      # True = màu chọn riêng (không bị dải màu ghi đè)


class ColorWindow(forms.WPFWindow):
    def __init__(self, cats):
        self._ready = False
        forms.WPFWindow.__init__(self, XAML)
        self.tx_view.Text = u"View: {}".format(view.Name)
        self.cmb_pal.ItemsSource = [p[0] for p in PALETTES]
        last = cfg.get_option("last_palette", PALETTES[0][0])
        names = [p[0] for p in PALETTES]
        self.cmb_pal.SelectedIndex = names.index(last) if last in names else 0
        self.palette = list(PALETTES[self.cmb_pal.SelectedIndex][1])
        try:
            self.sl_light.Value = float(cfg.get_option("lightness", "40"))
        except Exception:
            pass
        self.rows = []
        for i, (cat, n) in enumerate(cats):
            cid = cat.Id.IntegerValue
            r = Row(cat, n, saved_cat.get(cid) or self.palette[i % len(self.palette)])
            r.own = cid in saved_cat
            self.rows.append(r)
        self.build_palette()
        self.build_rows()
        self._ready = True
        self.light_changed(None, None)

    # ---------------- giao diện
    def build_palette(self):
        self.wp_pal.Children.Clear()
        for i, rgb in enumerate(self.palette):
            b = Button()
            b.Width = 34
            b.Height = 24
            b.Margin = Thickness(2)
            b.Background = brush(rgb)
            b.Tag = i
            b.ToolTip = u"Màu {}: {},{},{} – bấm để sửa".format(i + 1, *rgb)
            b.Click += self.pal_swatch_click
            self.wp_pal.Children.Add(b)
        add = Button()
        add.Content = u"+"
        add.Width = 30
        add.ToolTip = u"Thêm màu vào dải"
        add.Click += self.pal_add_click
        self.wp_pal.Children.Add(add)
        if len(self.palette) > 1:
            rm = Button()
            rm.Content = u"–"
            rm.Width = 30
            rm.ToolTip = u"Bớt màu cuối của dải"
            rm.Click += self.pal_remove_click
            self.wp_pal.Children.Add(rm)

    def build_rows(self):
        self.sp_rows.Children.Clear()
        for r in self.rows:
            dp = DockPanel()
            dp.Margin = Thickness(2)
            cb = CheckBox()
            cb.IsChecked = True
            cb.Margin = Thickness(3, 0, 6, 0)
            cb.VerticalAlignment = VerticalAlignment.Center
            r.cb = cb
            DockPanel.SetDock(cb, Dock.Left)
            dp.Children.Add(cb)
            sw = Button()
            sw.Width = 60
            sw.Height = 22
            sw.Background = brush(r.rgb)
            sw.Tag = r
            sw.ToolTip = u"Bấm để chọn màu riêng"
            sw.Click += self.row_swatch_click
            r.sw = sw
            DockPanel.SetDock(sw, Dock.Left)
            dp.Children.Add(sw)
            tb = TextBlock()
            tb.Text = u"{}  ({})".format(r.cat.Name, r.count)
            r.tb = tb
            dp.Children.Add(tb)
            self.sp_rows.Children.Add(dp)
        self.refresh_row_labels()

    def refresh_row_labels(self):
        for r in self.rows:
            r.sw.Background = brush(r.rgb)
            r.tb.Text = u"{}  ({}){}".format(r.cat.Name, r.count, u"   • màu riêng" if r.own else u"")

    # ---------------- sự kiện dải màu
    def pal_changed(self, sender, args):
        if not self._ready:
            return
        self.palette = list(PALETTES[self.cmb_pal.SelectedIndex][1])
        self.build_palette()

    def pal_swatch_click(self, sender, args):
        i = sender.Tag
        c = ask_color(self.palette[i])
        if c:
            self.palette[i] = c
            self.build_palette()

    def pal_add_click(self, sender, args):
        c = ask_color((200, 200, 200))
        if c:
            self.palette.append(c)
            self.build_palette()

    def pal_remove_click(self, sender, args):
        if len(self.palette) > 1:
            self.palette.pop()
            self.build_palette()

    def apply_palette(self, sender, args):
        """Gán lại màu dải cho mọi category (kể cả màu riêng)."""
        for i, r in enumerate(self.rows):
            r.rgb = self.palette[i % len(self.palette)]
            r.own = False
        self.refresh_row_labels()

    def save_custom(self, sender, args):
        cfg.custom_palette = colors_text(self.palette)
        script.save_config()
        PALETTES[-1] = (u"Tự tạo", list(self.palette))
        self._ready = False
        self.cmb_pal.ItemsSource = [p[0] for p in PALETTES]
        self.cmb_pal.SelectedIndex = len(PALETTES) - 1
        self._ready = True
        forms.alert(u"Đã lưu dải {} màu thành 'Tự tạo'.".format(len(self.palette)), title=u"Dải màu")

    # ---------------- sự kiện category
    def row_swatch_click(self, sender, args):
        r = sender.Tag
        c = ask_color(r.rgb)
        if c:
            r.rgb = c
            r.own = True
            self.refresh_row_labels()

    def light_changed(self, sender, args):
        if self._ready:
            self.tx_light.Text = u"{:.0f} %".format(self.sl_light.Value)

    # ---------------- thực hiện
    def apply_click(self, sender, args):
        k = self.sl_light.Value / 100.0
        solid = solid_fill_id()
        n = 0
        with revit.Transaction(u"BIM Tools: Tô màu Category"):
            for r in self.rows:
                if not r.cb.IsChecked:
                    continue
                rgb = lighten(r.rgb, k)
                col = DB.Color(rgb[0], rgb[1], rgb[2])
                o = DB.OverrideGraphicSettings()
                o.SetSurfaceForegroundPatternId(solid)
                o.SetSurfaceForegroundPatternColor(col)
                o.SetCutForegroundPatternId(solid)
                o.SetCutForegroundPatternColor(col)
                try:
                    view.SetCategoryOverrides(r.cat.Id, o)
                    n += 1
                except Exception:
                    pass
        # nhớ lựa chọn
        own = dict(saved_cat)
        for r in self.rows:
            cid = r.cat.Id.IntegerValue
            if r.own:
                own[cid] = r.rgb
            elif cid in own:
                del own[cid]
        cfg.custom_colors = u";".join(u"{}={},{},{}".format(k2, *v) for k2, v in own.items())
        cfg.last_palette = PALETTES[self.cmb_pal.SelectedIndex][0]
        cfg.lightness = str(int(self.sl_light.Value))
        script.save_config()
        forms.alert(u"Đã tô màu {} category.".format(n), title=u"Tô màu Category")

    def clear_click(self, sender, args):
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
        forms.alert(u"Đã xóa màu {} category.".format(n), title=u"Tô màu Category")

    def close_click(self, sender, args):
        self.Close()


if view.ViewTemplateId != DB.ElementId.InvalidElementId:
    tpl = doc.GetElement(view.ViewTemplateId)
    forms.alert(u"View '{}' đang gắn View Template '{}' nên không đổi được màu.\n"
                u"Bỏ View Template (Properties → View Template → <None>) rồi chạy lại.".format(view.Name, tpl.Name),
                title=u"Tô màu Category", exitscript=True)

cats = categories_in_view()
if not cats:
    forms.alert(u"Không có đối tượng mô hình nào trong view.", exitscript=True)

ColorWindow(cats).show_dialog()
