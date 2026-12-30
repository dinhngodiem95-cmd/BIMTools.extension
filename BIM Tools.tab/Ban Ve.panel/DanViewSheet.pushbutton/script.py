# -*- coding: utf-8 -*-
"""Dàn nhiều view lên Sheet theo lưới (mặc định 3 cột x 2 hàng = 6 view/sheet)."""
import os
import re

from pyrevit import revit, DB, forms

doc = revit.doc
XAML = os.path.join(os.path.dirname(__file__), "ui.xaml")
MM = 1.0 / 304.8

PAPERS = [
    (u"A3 ngang (420 × 297)", 420, 297),
    (u"A3 đứng (297 × 420)", 297, 420),
    (u"A2 ngang (594 × 420)", 594, 420),
    (u"A1 ngang (841 × 594)", 841, 594),
    (u"A0 ngang (1189 × 841)", 1189, 841),
    (u"A4 ngang (297 × 210)", 297, 210),
    (u"A4 đứng (210 × 297)", 210, 297),
    (u"Tùy chỉnh", None, None),
]
STD_SCALES = [1, 2, 5, 10, 20, 25, 50, 75, 100, 150, 200, 250, 500, 1000, 2000, 5000]

KIND_NAMES = {
    DB.ViewType.DraftingView: u"Drafting",
    DB.ViewType.FloorPlan: u"Mặt bằng",
    DB.ViewType.CeilingPlan: u"Trần",
    DB.ViewType.Section: u"Mặt cắt",
    DB.ViewType.Elevation: u"Mặt đứng",
    DB.ViewType.Detail: u"Chi tiết",
    DB.ViewType.AreaPlan: u"Area plan",
    DB.ViewType.EngineeringPlan: u"Kết cấu",
    DB.ViewType.Legend: u"Legend",
    DB.ViewType.ThreeD: u"3D",
}


def natural_key(text):
    return [(0, int(p), u"") if p.isdigit() else (1, 0, p.lower())
            for p in re.split(r'(\d+)', text or u"")]


def to_float(textbox, default):
    try:
        return float(textbox.Text.strip().replace(",", "."))
    except Exception:
        return default


def to_int(textbox, default):
    try:
        return int(textbox.Text.strip())
    except Exception:
        return default


class ViewRow(forms.Reactive):
    def __init__(self, view, on_sheet):
        self.view = view
        self.on_sheet = on_sheet
        self._checked = False
        self._target = on_sheet and (u"Đã có trên sheet " + on_sheet) or u""
        self.kind_type = view.ViewType

    @forms.reactive
    def checked(self):
        return self._checked

    @checked.setter
    def checked(self, value):
        # view đã nằm trên sheet khác thì không cho tick (trừ Legend)
        if value and self.on_sheet and self.kind_type != DB.ViewType.Legend:
            value = False
        self._checked = value

    @property
    def name(self):
        return self.view.Name

    @property
    def kind(self):
        return KIND_NAMES.get(self.kind_type, str(self.kind_type))

    @forms.reactive
    def scale_text(self):
        try:
            return u"1:{}".format(self.view.Scale)
        except Exception:
            return u""

    @forms.reactive
    def target(self):
        return self._target

    @target.setter
    def target(self, value):
        self._target = value


class VpRow(forms.Reactive):
    """Một viewport trên sheet (một ô)."""
    def __init__(self, vp, slot):
        self.vp = vp
        self.view = doc.GetElement(vp.ViewId)
        self.slot = slot
        self._new = None

    @property
    def cur_name(self):
        return self.view.Name

    @property
    def scale_text(self):
        try:
            return u"1:{}".format(self.view.Scale)
        except Exception:
            return u""

    @forms.reactive
    def new_name(self):
        return self._new.name if self._new else u""

    @new_name.setter
    def new_name(self, value):
        pass

    def set_new(self, row):
        self._new = row
        self.OnPropertyChanged("new_name")


class CandItem(object):
    def __init__(self, row):
        self.row = row
        self.label = u"{}   [{} · {}]".format(row.name, row.kind, row.scale_text)


def viewport_rows(sheet):
    vps = [doc.GetElement(i) for i in sheet.GetAllViewports()]
    vps = [v for v in vps if v is not None]
    def key(vp):
        c = vp.GetBoxCenter()
        return (-int(round(c.Y / MM / 40.0)), c.X)
    vps.sort(key=key)
    return [VpRow(vp, i + 1) for i, vp in enumerate(vps)]


def collect_views():
    placed = {}
    for vp in DB.FilteredElementCollector(doc).OfClass(DB.Viewport):
        sh = doc.GetElement(vp.SheetId)
        placed[vp.ViewId.IntegerValue] = sh.SheetNumber if sh else u"?"
    rows = []
    for v in DB.FilteredElementCollector(doc).OfClass(DB.View):
        if v.IsTemplate or v.ViewType not in KIND_NAMES:
            continue
        if isinstance(v, DB.ViewSheet):
            continue
        rows.append(ViewRow(v, placed.get(v.Id.IntegerValue)))
    rows.sort(key=lambda r: natural_key(r.name))
    return rows


class ViewPlacer(forms.WPFWindow):
    def __init__(self):
        self._ready = False
        self._busy = False
        forms.WPFWindow.__init__(self, XAML)
        self.rows = collect_views()
        for r in self.rows:
            r.PropertyChanged += self.row_changed

        # khung tên
        self.tb_symbols = [None]
        names = [u"(Không có khung tên)"]
        for s in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_TitleBlocks)\
                .WhereElementIsElementType():
            self.tb_symbols.append(s)
            names.append(u"{} : {}".format(s.FamilyName, s.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()))
        self.cmb_tb.ItemsSource = names
        self.cmb_tb.SelectedIndex = 0
        self.cmb_paper.ItemsSource = [p[0] for p in PAPERS]
        self.cmb_paper.SelectedIndex = 0
        kinds = [u"Drafting", u"Tất cả"]
        self.cmb_vtype.ItemsSource = kinds
        self.cmb_vtype.SelectedIndex = 0
        self.tb_area = None   # vùng khung tên đo được (minX, minY, maxX, maxY) mm
        # --- tab Thay view
        self.sheets = sorted([sh for sh in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)
                              if not sh.IsPlaceholder and sh.GetAllViewports().Count > 0],
                             key=lambda sh: natural_key(sh.SheetNumber))
        self.cmb_sheet.ItemsSource = [u"{} - {}".format(sh.SheetNumber, sh.Name) for sh in self.sheets]
        self.cmb_ctype.ItemsSource = [u"Drafting", u"Tất cả"]
        self.cmb_ctype.SelectedIndex = 0
        self.vp_rows = []
        self._ready = True
        self.refresh_grid()
        self.recompute()
        if self.sheets:
            act = revit.uidoc.ActiveView
            idx = 0
            for i, sh in enumerate(self.sheets):
                if sh.Id == act.Id:
                    idx = i
            self.cmb_sheet.SelectedIndex = idx
        self.refresh_candidates()

    # ---------------------------------------------------------------- vùng giấy
    def measure_titleblock(self, symbol):
        """Đo kích thước khung tên bằng sheet tạm (hoàn tác ngay)."""
        t = DB.Transaction(doc, "do khung ten")
        t.Start()
        try:
            if not symbol.IsActive:
                symbol.Activate()
            sh = DB.ViewSheet.Create(doc, symbol.Id)
            doc.Regenerate()
            tb = DB.FilteredElementCollector(doc, sh.Id)\
                .OfCategory(DB.BuiltInCategory.OST_TitleBlocks).FirstElement()
            bb = tb.get_BoundingBox(sh)
            return (bb.Min.X / MM, bb.Min.Y / MM, bb.Max.X / MM, bb.Max.Y / MM)
        except Exception:
            return None
        finally:
            t.RollBack()

    def area(self):
        if self.tb_area:
            return self.tb_area
        return (0.0, 0.0, to_float(self.tb_pw, 420), to_float(self.tb_ph, 297))

    def cells(self):
        x0, y0, x1, y1 = self.area()
        cols = max(1, to_int(self.tb_cols, 3))
        rows = max(1, to_int(self.tb_rows, 2))
        ml, mr = to_float(self.tb_ml, 0), to_float(self.tb_mr, 0)
        mt, mb = to_float(self.tb_mt, 0), to_float(self.tb_mb, 0)
        gap = to_float(self.tb_gap, 0)
        w = (x1 - x0 - ml - mr - gap * (cols - 1)) / cols
        h = (y1 - y0 - mt - mb - gap * (rows - 1)) / rows
        res = []
        for r in range(rows):
            for c in range(cols):
                cx = x0 + ml + c * (w + gap) + w / 2.0
                cy = y1 - mt - r * (h + gap) - h / 2.0
                res.append((cx, cy, w, h))
        return res, w, h

    # ---------------------------------------------------------------- bảng
    def visible_rows(self):
        flt = (self.tb_filter.Text or u"").strip().lower()
        only_draft = self.cmb_vtype.SelectedIndex == 0
        out = []
        for r in self.rows:
            if only_draft and r.kind_type != DB.ViewType.DraftingView:
                continue
            if flt and flt not in r.name.lower():
                continue
            out.append(r)
        return out

    def refresh_grid(self, keep=None):
        self.dg.ItemsSource = None
        self.dg.ItemsSource = self.visible_rows()
        if keep:
            for r in keep:
                self.dg.SelectedItems.Add(r)
            self.dg.ScrollIntoView(keep[0])

    def sheet_number(self, i):
        n = to_int(self.tb_start, 1) + i
        return u"{}{}".format(self.tb_prefix.Text, str(n).zfill(max(0, to_int(self.tb_digits, 0))))

    def sheet_name(self, i, first_view):
        return self.tb_name.Text.replace(u"{n}", str(to_int(self.tb_start, 1) + i))\
            .replace(u"{v}", first_view.Name if first_view else u"")

    def recompute(self):
        if not self._ready or self._busy:
            return
        self._busy = True
        try:
            cells, w, h = self.cells()
            per = len(cells)
            self.tx_cell.Text = u"Mỗi sheet {} ô, mỗi ô {:.0f} × {:.0f} mm".format(per, w, h)
            if w <= 0 or h <= 0:
                self.tx_cell.Text = u"Lề/khoảng hở quá lớn so với khổ giấy!"
            idx = 0
            for r in self.rows:
                if r.checked:
                    s, c = divmod(idx, per)
                    r.target = u"{}  ô {}".format(self.sheet_number(s), c + 1)
                    idx += 1
                elif r.on_sheet:
                    r.target = u"Đã có trên sheet " + r.on_sheet
                else:
                    r.target = u""
            n_sheets = (idx + per - 1) // per if per else 0
            self.tx_sheets.Text = u"Sẽ tạo {} sheet: {} … {}".format(
                n_sheets, self.sheet_number(0), self.sheet_number(max(0, n_sheets - 1))) if n_sheets else u""
            self.tx_summary.Text = u"Đang tick {} view  •  {} view/sheet  •  {} sheet".format(idx, per, n_sheets)
            self.bt_apply.IsEnabled = idx > 0 and w > 0 and h > 0
        finally:
            self._busy = False

    # ---------------------------------------------------------------- sự kiện
    def row_changed(self, sender, args):
        if args.PropertyName == "checked" and not self._busy:
            self.recompute()

    def option_changed(self, sender, args):
        if not self._ready:
            return
        if sender == self.cmb_tb:
            sym = self.tb_symbols[self.cmb_tb.SelectedIndex] if self.cmb_tb.SelectedIndex >= 0 else None
            self.tb_area = self.measure_titleblock(sym) if sym else None
            if self.tb_area:
                x0, y0, x1, y1 = self.tb_area
                self._busy = True
                self.tb_pw.Text = u"{:.0f}".format(x1 - x0)
                self.tb_ph.Text = u"{:.0f}".format(y1 - y0)
                self._busy = False
            self.cmb_paper.IsEnabled = self.tb_area is None
            self.tb_pw.IsEnabled = self.tb_area is None
            self.tb_ph.IsEnabled = self.tb_area is None
        self.recompute()

    def paper_changed(self, sender, args):
        if not self._ready:
            return
        p = PAPERS[self.cmb_paper.SelectedIndex]
        if p[1]:
            self._busy = True
            self.tb_pw.Text = str(p[1])
            self.tb_ph.Text = str(p[2])
            self._busy = False
        self.recompute()

    def vtype_changed(self, sender, args):
        if self._ready:
            self.refresh_grid()

    def filter_changed(self, sender, args):
        if self._ready:
            self.refresh_grid()

    def check_visible(self, sender, args):
        self._busy = True
        for r in self.visible_rows():
            r.checked = True
        self._busy = False
        self.recompute()

    def uncheck_all(self, sender, args):
        self._busy = True
        for r in self.rows:
            r.checked = False
        self._busy = False
        self.recompute()

    def _move(self, direction):
        sel = [r for r in self.dg.SelectedItems]
        if not sel:
            return
        vis = self.visible_rows()
        idxs = sorted(self.rows.index(r) for r in sel)
        order = sorted(sel, key=lambda r: self.rows.index(r), reverse=(direction > 0))
        for r in order:
            i = self.rows.index(r)
            # tìm dòng đang hiện kế bên để đổi chỗ
            j = i + direction
            while 0 <= j < len(self.rows) and self.rows[j] not in vis:
                j += direction
            if not (0 <= j < len(self.rows)) or self.rows[j] in sel:
                continue
            self.rows[i], self.rows[j] = self.rows[j], self.rows[i]
        self.refresh_grid(keep=sel)
        self.recompute()

    def move_up(self, sender, args):
        self._move(-1)

    def move_down(self, sender, args):
        self._move(1)

    def close_click(self, sender, args):
        self.Close()

    # ================================================================ THAY VIEW
    def current_sheet(self):
        i = self.cmb_sheet.SelectedIndex
        return self.sheets[i] if 0 <= i < len(self.sheets) else None

    def load_sheet(self):
        sh = self.current_sheet()
        self.vp_rows = viewport_rows(sh) if sh else []
        self.dg_vp.ItemsSource = None
        self.dg_vp.ItemsSource = self.vp_rows
        self.update_rsum()

    def refresh_candidates(self):
        flt = (self.tb_cfilter.Text or u"").strip().lower()
        only_draft = self.cmb_ctype.SelectedIndex == 0
        used = set(id(r._new) for r in self.vp_rows if r._new)
        items = []
        for r in self.rows:
            if r.on_sheet and r.kind_type != DB.ViewType.Legend:
                continue
            if only_draft and r.kind_type != DB.ViewType.DraftingView:
                continue
            if flt and flt not in r.name.lower():
                continue
            if id(r) in used:
                continue
            items.append(CandItem(r))
        self.lb_cand.ItemsSource = items

    def update_rsum(self):
        n = len([r for r in self.vp_rows if r._new])
        self.tx_rsum.Text = u"Sheet có {} view  •  Sẽ thay: {}".format(len(self.vp_rows), n)
        self.bt_replace.IsEnabled = n > 0

    def sheet_changed(self, sender, args):
        if self._ready:
            self.load_sheet()
            self.refresh_candidates()

    def cand_filter_changed(self, sender, args):
        if self._ready:
            self.refresh_candidates()

    def assign_click(self, sender, args):
        vp_row = self.dg_vp.SelectedItem
        cand = self.lb_cand.SelectedItem
        if vp_row is None or cand is None:
            forms.alert(u"Chọn 1 ô bên trái và 1 view mới bên phải.", title=u"Thay view")
            return
        vp_row.set_new(cand.row)
        self.refresh_candidates()
        self.update_rsum()

    def unassign_click(self, sender, args):
        vp_row = self.dg_vp.SelectedItem
        if vp_row is not None:
            vp_row.set_new(None)
            self.refresh_candidates()
            self.update_rsum()

    def replace_click(self, sender, args):
        sh = self.current_sheet()
        todo = [r for r in self.vp_rows if r._new]
        if not sh or not todo:
            return
        lines = u"\n".join(u"Ô {}: {}  →  {}".format(r.slot, r.cur_name, r._new.name) for r in todo)
        if not forms.alert(u"Thay {} view trên sheet {}?\n\n{}".format(len(todo), sh.SheetNumber, lines),
                           title=u"Xác nhận", yes=True, no=True):
            return
        fit = bool(self.cb_r_fit.IsChecked)
        done, rescaled, too_big, failed = 0, [], [], []
        with revit.Transaction(u"BIM Tools: Thay view trên Sheet"):
            info = []
            for r in todo:
                vp = r.vp
                ol = vp.GetBoxOutline()
                info.append((r, vp.GetBoxCenter(), vp.GetTypeId(),
                             (ol.MaximumPoint.X - ol.MinimumPoint.X) / MM,
                             (ol.MaximumPoint.Y - ol.MinimumPoint.Y) / MM))
            # gỡ view cũ trước
            for r, c, t, w, h in info:
                doc.Delete(r.vp.Id)
            doc.Regenerate()
            for r, center, vtype, w, h in info:
                v = r._new.view
                if not DB.Viewport.CanAddViewToSheet(doc, sh.Id, v.Id):
                    failed.append(v.Name)
                    # đặt lại view cũ để không mất
                    if DB.Viewport.CanAddViewToSheet(doc, sh.Id, r.view.Id):
                        old = DB.Viewport.Create(doc, sh.Id, r.view.Id, center)
                        old.ChangeTypeId(vtype)
                    continue
                nvp = DB.Viewport.Create(doc, sh.Id, v.Id, center)
                try:
                    nvp.ChangeTypeId(vtype)
                except Exception:
                    pass
                doc.Regenerate()
                ol = nvp.GetBoxOutline()
                bw = (ol.MaximumPoint.X - ol.MinimumPoint.X) / MM
                bh = (ol.MaximumPoint.Y - ol.MinimumPoint.Y) / MM
                if bw > w + 0.5 or bh > h + 0.5:
                    if fit and v.ViewType != DB.ViewType.Legend:
                        need = v.Scale * max(bw / w, bh / h)
                        new = next((sc for sc in STD_SCALES if sc >= need), None)
                        if new:
                            oldsc = v.Scale
                            v.Scale = new
                            doc.Regenerate()
                            rescaled.append(u"{} (1:{} → 1:{})".format(v.Name, oldsc, new))
                    else:
                        too_big.append(u"{} ({:.0f}×{:.0f} mm, ô cũ {:.0f}×{:.0f})".format(v.Name, bw, bh, w, h))
                nvp.SetBoxCenter(center)
                # cập nhật trạng thái danh sách tab 1
                r._new.on_sheet = sh.SheetNumber
                for vr in self.rows:
                    if vr.view.Id == r.view.Id:
                        vr.on_sheet = None
                done += 1
        self.load_sheet()
        self.refresh_candidates()
        self.recompute()
        msg = u"Đã thay {} view trên sheet {}.".format(done, sh.SheetNumber)
        if rescaled:
            msg += u"\n\nĐã đổi tỉ lệ cho vừa:\n" + u"\n".join(rescaled)
        if too_big:
            msg += u"\n\nView mới to hơn khung view cũ:\n" + u"\n".join(too_big)
        if failed:
            msg += u"\n\nKhông đặt được:\n" + u"\n".join(failed)
        forms.alert(msg, title=u"Kết quả")

    # ---------------------------------------------------------------- thực hiện
    def apply_click(self, sender, args):
        todo = [r for r in self.rows if r.checked]
        if not todo:
            return
        cells, cw, ch = self.cells()
        per = len(cells)
        n_sheets = (len(todo) + per - 1) // per
        if not forms.alert(u"Tạo {} sheet và đặt {} view?".format(n_sheets, len(todo)),
                           title=u"Xác nhận", yes=True, no=True):
            return
        sym = self.tb_symbols[self.cmb_tb.SelectedIndex] if self.cmb_tb.SelectedIndex > 0 else None
        existing = set(s.SheetNumber.lower() for s in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet))
        autoscale = bool(self.cb_autoscale.IsChecked)
        made, placed, rescaled, too_big, failed = [], 0, [], [], []

        nk = 0
        with revit.Transaction(u"BIM Tools: Dàn view lên Sheet"):
            if sym and not sym.IsActive:
                sym.Activate()
            for s in range(n_sheets):
                group = todo[s * per:(s + 1) * per]
                sheet = DB.ViewSheet.Create(doc, sym.Id if sym else DB.ElementId.InvalidElementId)
                # số sheet không trùng với sheet đã có
                num = self.sheet_number(nk)
                while num.lower() in existing:
                    nk += 1
                    num = self.sheet_number(nk)
                nk += 1
                existing.add(num.lower())
                sheet.SheetNumber = num
                try:
                    sheet.Name = self.sheet_name(s, group[0].view)
                except Exception:
                    pass
                made.append(num)
                doc.Regenerate()
                # vùng đặt: theo khung tên thật trên sheet
                if sym:
                    tb = DB.FilteredElementCollector(doc, sheet.Id)\
                        .OfCategory(DB.BuiltInCategory.OST_TitleBlocks).FirstElement()
                    bb = tb.get_BoundingBox(sheet) if tb else None
                    if bb:
                        self.tb_area = (bb.Min.X / MM, bb.Min.Y / MM, bb.Max.X / MM, bb.Max.Y / MM)
                    cells, cw, ch = self.cells()
                for i, r in enumerate(group):
                    cx, cy, w, h = cells[i]
                    center = DB.XYZ(cx * MM, cy * MM, 0)
                    v = r.view
                    if not DB.Viewport.CanAddViewToSheet(doc, sheet.Id, v.Id):
                        failed.append(v.Name)
                        continue
                    vp = DB.Viewport.Create(doc, sheet.Id, v.Id, center)
                    doc.Regenerate()
                    ol = vp.GetBoxOutline()
                    bw = (ol.MaximumPoint.X - ol.MinimumPoint.X) / MM
                    bh = (ol.MaximumPoint.Y - ol.MinimumPoint.Y) / MM
                    if (bw > w or bh > h) and w > 0 and h > 0:
                        if autoscale and v.ViewType != DB.ViewType.Legend:
                            need = v.Scale * max(bw / w, bh / h)
                            new = next((sc for sc in STD_SCALES if sc >= need), None)
                            if new:
                                old = v.Scale
                                v.Scale = new
                                doc.Regenerate()
                                rescaled.append(u"{} (1:{} → 1:{})".format(v.Name, old, new))
                            else:
                                too_big.append(v.Name)
                        else:
                            too_big.append(u"{} ({:.0f}×{:.0f} mm)".format(v.Name, bw, bh))
                    vp.SetBoxCenter(center)
                    r.on_sheet = num
                    r._checked = False
                    r.OnPropertyChanged("checked")
                    r.OnPropertyChanged("scale_text")
                    placed += 1

        self.recompute()
        # cập nhật danh sách sheet ở tab Thay view
        self.sheets = sorted([sh for sh in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)
                              if not sh.IsPlaceholder and sh.GetAllViewports().Count > 0],
                             key=lambda sh: natural_key(sh.SheetNumber))
        self.cmb_sheet.ItemsSource = [u"{} - {}".format(sh.SheetNumber, sh.Name) for sh in self.sheets]
        if self.sheets:
            self.cmb_sheet.SelectedIndex = 0
        self.refresh_candidates()
        msg = u"Đã tạo {} sheet ({} … {}), đặt {} view.".format(
            len(made), made[0] if made else u"", made[-1] if made else u"", placed)
        if rescaled:
            msg += u"\n\nĐã đổi tỉ lệ cho vừa ô:\n" + u"\n".join(rescaled[:15])
        if too_big:
            msg += u"\n\nView lớn hơn ô (cần chỉnh tay):\n" + u"\n".join(too_big[:15])
        if failed:
            msg += u"\n\nKhông đặt được (đã có trên sheet khác?):\n" + u"\n".join(failed[:15])
        forms.alert(msg, title=u"Kết quả")


win = ViewPlacer()
sel_ids = set(i.IntegerValue for i in revit.uidoc.Selection.GetElementIds())
# đang chọn viewport trên sheet -> mở thẳng tab Thay view, chọn sẵn ô đó
sel_vps = [doc.GetElement(DB.ElementId(i)) for i in sel_ids]
sel_vps = [e for e in sel_vps if isinstance(e, DB.Viewport)]
if sel_vps:
    vp0 = sel_vps[0]
    for i, sh in enumerate(win.sheets):
        if sh.Id == vp0.SheetId:
            win.cmb_sheet.SelectedIndex = i
    for r in win.vp_rows:
        if r.vp.Id == vp0.Id:
            win.dg_vp.SelectedItem = r
    win.tabs.SelectedIndex = 1
elif sel_ids:
    win._busy = True
    for r in win.rows:
        if r.view.Id.IntegerValue in sel_ids:
            r.checked = True
    win._busy = False
    win.recompute()
win.show_dialog()
