# -*- coding: utf-8 -*-
"""Đổi tên và đánh số thứ tự Sheet (bản vẽ) hàng loạt."""
import os
import re
import uuid

from pyrevit import revit, DB, forms, script

doc = revit.doc
XAML = os.path.join(os.path.dirname(__file__), "ui.xaml")

# Ký tự Revit không cho dùng trong số / tên sheet
INVALID_CHARS = u'\\:{}[]|;<>?`~'


def natural_key(text):
    parts = re.split(r'(\d+)', text or u"")
    key = []
    for p in parts:
        if p.isdigit():
            key.append((0, int(p), u""))
        else:
            key.append((1, 0, p.lower()))
    return key


def bad_chars(text):
    return u"".join(sorted(set(c for c in text if c in INVALID_CHARS)))


class SheetRow(forms.Reactive):
    def __init__(self, sheet):
        self.sheet = sheet
        self.id = sheet.Id
        self._old_number = sheet.SheetNumber
        self._old_name = sheet.Name
        self._checked = False
        self._new_number = sheet.SheetNumber
        self._new_name = sheet.Name
        self._status = u""
        self.manual_name = None   # tên sửa tay trong bảng

    @forms.reactive
    def checked(self):
        return self._checked

    @checked.setter
    def checked(self, value):
        self._checked = value

    @forms.reactive
    def old_number(self):
        return self._old_number

    @forms.reactive
    def old_name(self):
        return self._old_name

    @forms.reactive
    def new_number(self):
        return self._new_number

    @new_number.setter
    def new_number(self, value):
        self._new_number = value

    @forms.reactive
    def new_name(self):
        return self._new_name

    @new_name.setter
    def new_name(self, value):
        self._new_name = value

    @forms.reactive
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value


class SheetRenamer(forms.WPFWindow):
    def __init__(self, sheets):
        self._ready = False
        self._busy = False
        forms.WPFWindow.__init__(self, XAML)
        self.rows = []
        for sh in sorted(sheets, key=lambda s: natural_key(s.SheetNumber)):
            row = SheetRow(sh)
            row.PropertyChanged += self.row_changed
            self.rows.append(row)
        # số của mọi sheet trong dự án (để kiểm tra trùng với sheet không chọn)
        self.all_numbers = {}
        for sh in sheets:
            self.all_numbers[sh.Id.IntegerValue] = sh.SheetNumber
        self.applied = 0
        self._ready = True
        self.refresh_grid()
        self.recompute()

    # ------------------------------------------------------------ helpers
    def _int(self, textbox, default):
        try:
            return int(textbox.Text.strip())
        except Exception:
            return default

    def visible_rows(self):
        flt = (self.tb_filter.Text or u"").strip().lower()
        if not flt:
            return list(self.rows)
        return [r for r in self.rows
                if flt in r.old_number.lower() or flt in r.old_name.lower()]

    def refresh_grid(self, keep_selection=None):
        self.dg.ItemsSource = None
        self.dg.ItemsSource = self.visible_rows()
        if keep_selection:
            for r in keep_selection:
                self.dg.SelectedItems.Add(r)
            self.dg.ScrollIntoView(keep_selection[0])

    def number_text(self, idx):
        start = self._int(self.tb_start, 1)
        step = self._int(self.tb_step, 1)
        digits = max(0, self._int(self.tb_digits, 0))
        n = start + idx * step
        core = str(abs(n)).zfill(digits)
        if n < 0:
            core = u"-" + core
        return u"{}{}{}".format(self.tb_prefix.Text, core, self.tb_suffix.Text)

    def name_text(self, row):
        name = row.old_name
        if self.cb_name.IsChecked:
            find = self.tb_find.Text
            if find:
                flags = 0 if self.cb_matchcase.IsChecked else re.IGNORECASE
                name = re.sub(re.escape(find), lambda m: self.tb_replace.Text, name, flags=flags)
            name = u"{}{}{}".format(self.tb_nprefix.Text, name, self.tb_nsuffix.Text)
            mode = self.cmb_case.SelectedIndex
            if mode == 1:
                name = name.upper()
            elif mode == 2:
                name = name.lower()
            return name
        if row.manual_name is not None:
            return row.manual_name
        return name

    # ------------------------------------------------------------ core
    def recompute(self):
        if not self._ready or self._busy:
            return
        self._busy = True
        try:
            do_num = bool(self.cb_number.IsChecked)
            idx = 0
            for r in self.rows:
                if r.checked:
                    r.new_number = self.number_text(idx) if do_num else r.old_number
                    r.new_name = self.name_text(r)
                    idx += 1
                else:
                    r.new_number = r.old_number
                    r.new_name = r.old_name
            self.tx_num_example.Text = u"Ví dụ: {}, {}, {} ...".format(
                self.number_text(0), self.number_text(1), self.number_text(2))
            self.validate()
        finally:
            self._busy = False

    def validate(self):
        checked = [r for r in self.rows if r.checked]
        checked_ids = set(r.id.IntegerValue for r in checked)
        others = {}
        for sid, num in self.all_numbers.items():
            if sid not in checked_ids:
                others[num.lower()] = num
        seen = {}
        for r in checked:
            seen.setdefault(r.new_number.lower(), []).append(r)
        errors = 0
        changes = 0
        for r in self.rows:
            if not r.checked:
                r.status = u""
                continue
            msg = u""
            num_l = r.new_number.lower()
            if not r.new_number.strip():
                msg = u"Số trống"
            elif not r.new_name.strip():
                msg = u"Tên trống"
            elif bad_chars(r.new_number) or bad_chars(r.new_name):
                msg = u"Ký tự cấm: " + bad_chars(r.new_number + r.new_name)
            elif len(seen.get(num_l, [])) > 1:
                msg = u"Trùng số mới"
            elif num_l in others:
                msg = u"Trùng sheet khác"
            if msg:
                errors += 1
            elif r.new_number != r.old_number or r.new_name != r.old_name:
                changes += 1
                msg = u"Đổi"
            else:
                msg = u"Giữ nguyên"
            r.status = msg
        self.tx_summary.Text = u"Đang tick {} / {} sheet  •  Sẽ thay đổi: {}  •  Lỗi: {}".format(
            len(checked), len(self.rows), changes, errors)
        self.bt_apply.IsEnabled = (errors == 0 and changes > 0)

    # ------------------------------------------------------------ events
    def row_changed(self, sender, args):
        if self._busy or not self._ready:
            return
        if args.PropertyName == "checked":
            self.recompute()
        elif args.PropertyName == "new_name" and not self.cb_name.IsChecked:
            # người dùng sửa tay ô Tên mới
            sender.manual_name = sender.new_name
            if not sender.checked:
                self._busy = True
                sender.checked = True
                self._busy = False
            self.recompute()

    def option_changed(self, sender, args):
        self.recompute()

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

    def sort_number(self, sender, args):
        self.rows.sort(key=lambda r: natural_key(r.old_number))
        self.refresh_grid()
        self.recompute()

    def _move(self, direction):
        sel = [r for r in self.dg.SelectedItems]
        if not sel:
            return
        if self.tb_filter.Text.strip():
            forms.alert(u"Xoá ô Lọc trước khi đổi thứ tự.", title=u"Đổi thứ tự")
            return
        idxs = sorted(self.rows.index(r) for r in sel)
        if direction < 0:
            if idxs[0] == 0:
                return
            for i in idxs:
                self.rows[i - 1], self.rows[i] = self.rows[i], self.rows[i - 1]
        else:
            if idxs[-1] == len(self.rows) - 1:
                return
            for i in reversed(idxs):
                self.rows[i + 1], self.rows[i] = self.rows[i], self.rows[i + 1]
        self.refresh_grid(keep_selection=sel)
        self.recompute()

    def move_up(self, sender, args):
        self._move(-1)

    def move_down(self, sender, args):
        self._move(1)

    def close_click(self, sender, args):
        self.Close()

    def apply_click(self, sender, args):
        self.dg.CommitEdit()
        self.recompute()
        if not self.bt_apply.IsEnabled:
            return
        todo = [r for r in self.rows if r.checked and
                (r.new_number != r.old_number or r.new_name != r.old_name)]
        if not todo:
            return
        if not forms.alert(u"Đổi số/tên cho {} sheet?".format(len(todo)),
                           title=u"Xác nhận", yes=True, no=True):
            return
        tmp_tag = uuid.uuid4().hex[:6]
        failed = []
        with revit.Transaction(u"BIM Tools: Đổi tên & đánh số Sheet"):
            # bước 1: đổi số tạm để không bị trùng khi đảo số giữa các sheet
            for i, r in enumerate(todo):
                if r.new_number != r.old_number:
                    r.sheet.SheetNumber = u"zz_tmp_{}_{}".format(tmp_tag, i)
            # bước 2: gán số và tên mới
            for r in todo:
                try:
                    if r.new_number != r.old_number:
                        r.sheet.SheetNumber = r.new_number
                    if r.new_name != r.old_name:
                        r.sheet.Name = r.new_name
                except Exception as ex:
                    failed.append(u"{} – {}: {}".format(r.old_number, r.old_name, ex))
                    try:
                        r.sheet.SheetNumber = r.old_number
                    except Exception:
                        pass
        self.applied = len(todo) - len(failed)
        # cập nhật lại dữ liệu
        self._ready = False
        for r in self.rows:
            r._old_number = r.sheet.SheetNumber
            r._old_name = r.sheet.Name
            r.OnPropertyChanged("old_number")
            r.OnPropertyChanged("old_name")
            r.manual_name = None
            self.all_numbers[r.id.IntegerValue] = r.sheet.SheetNumber
        self._ready = True
        self.recompute()
        msg = u"Đã đổi {} sheet.".format(self.applied)
        if failed:
            msg += u"\n\nKhông đổi được:\n" + u"\n".join(failed[:15])
        forms.alert(msg, title=u"Kết quả")


sheets = [s for s in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet)
          if not s.IsTemplate]
if not sheets:
    forms.alert(u"Dự án chưa có Sheet nào.", exitscript=True)

win = SheetRenamer(sheets)
# tick sẵn các sheet đang chọn trong Project Browser (nếu có)
sel_ids = set(i.IntegerValue for i in revit.uidoc.Selection.GetElementIds())
if sel_ids:
    win._busy = True
    for r in win.rows:
        if r.id.IntegerValue in sel_ids:
            r.checked = True
    win._busy = False
    win.recompute()
win.show_dialog()
