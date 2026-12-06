# -*- coding: utf-8 -*-
"""Xuat cac bang thong ke (schedule) dang chon trong Revit ra file Excel (.xlsx).
Moi bang thong ke thanh mot sheet rieng, giu nguyen thu tu cot va gia tri hien thi trong Revit."""

__title__ = "Xuất\nExcel"
__author__ = "BIM Tools"

import os
import re
import datetime

from pyrevit import revit, DB, forms, script

import xlsxwriter

doc = revit.doc
logger = script.get_logger()

NUM_RE = re.compile(r"^-?\d+([.,]\d+)?$")
BAD_SHEET_CHARS = re.compile(r"[\[\]\:\*\?\/\\]")


# ---------------------------------------------------------------- lay danh sach
class ScheduleItem(forms.TemplateListItem):
    @property
    def name(self):
        return self.item.Name


def collect_schedules():
    result = []
    for v in DB.FilteredElementCollector(doc).OfClass(DB.ViewSchedule):
        if v.IsTemplate:
            continue
        if v.IsTitleblockRevisionSchedule:
            continue
        if v.Name.startswith("<"):  # bang noi bo (vd <Revision Schedule>)
            continue
        result.append(v)
    return sorted(result, key=lambda s: s.Name)


# ---------------------------------------------------------------- doc du lieu
def visible_columns(schedule, section):
    """Tra ve danh sach chi so cot hien thi (bo cot an)."""
    cols = list(range(section.FirstColumnNumber, section.LastColumnNumber + 1))
    try:
        definition = schedule.Definition
        fields = [definition.GetField(fid) for fid in definition.GetFieldOrder()]
        if len(fields) == len(cols):
            return [c for c, f in zip(cols, fields) if not f.IsHidden]
    except Exception:
        pass
    return cols


def read_schedule(schedule):
    table = schedule.GetTableData()
    body = table.GetSectionData(DB.SectionType.Body)
    rows = []
    if body is None:
        return rows
    cols = visible_columns(schedule, body)
    for r in range(body.FirstRowNumber, body.LastRowNumber + 1):
        row = [schedule.GetCellText(DB.SectionType.Body, r, c) for c in cols]
        if any(cell.strip() for cell in row):
            rows.append(row)
    return rows


def header_row_count(schedule):
    try:
        return 1 if schedule.Definition.ShowHeaders else 0
    except Exception:
        return 1


def to_value(text):
    t = text.strip()
    if NUM_RE.match(t):
        try:
            return float(t.replace(",", "."))
        except ValueError:
            pass
    return text


def sheet_name(name, used):
    base = BAD_SHEET_CHARS.sub("_", name).strip("'") or "Sheet"
    base = base[:31]
    cand = base
    i = 2
    while cand.lower() in used:
        suffix = " (%d)" % i
        cand = base[:31 - len(suffix)] + suffix
        i += 1
    used.add(cand.lower())
    return cand


# ---------------------------------------------------------------- ghi Excel
def write_workbook(path, schedules):
    wb = xlsxwriter.Workbook(path)
    f_title = wb.add_format({"bold": True, "font_size": 14})
    f_info = wb.add_format({"italic": True, "font_color": "#666666"})
    f_head = wb.add_format({"bold": True, "bg_color": "#D9E1F2", "border": 1,
                            "text_wrap": True, "valign": "vcenter", "align": "center"})
    f_text = wb.add_format({"border": 1, "valign": "top"})
    f_num = wb.add_format({"border": 1, "valign": "top"})

    used = set()
    summary = []
    for sch in schedules:
        rows = read_schedule(sch)
        ws = wb.add_worksheet(sheet_name(sch.Name, used))
        ncols = max([len(r) for r in rows] or [1])

        ws.write(0, 0, sch.Name, f_title)
        ws.write(1, 0, u"Dự án: %s  |  Xuất lúc: %s" % (
            doc.Title, datetime.datetime.now().strftime("%d/%m/%Y %H:%M")), f_info)

        start = 3
        nhead = min(header_row_count(sch), len(rows))
        widths = [8] * ncols
        for i, row in enumerate(rows):
            for j, cell in enumerate(row):
                if i < nhead:
                    ws.write_string(start + i, j, cell, f_head)
                else:
                    val = to_value(cell)
                    if isinstance(val, float):
                        ws.write_number(start + i, j, val, f_num)
                    else:
                        ws.write_string(start + i, j, cell, f_text)
                widths[j] = max(widths[j], min(len(cell) + 2, 60))
        for j, w in enumerate(widths):
            ws.set_column(j, j, w)
        if nhead:
            ws.freeze_panes(start + nhead, 0)
            if len(rows) > nhead:
                ws.autofilter(start, 0, start + len(rows) - 1, ncols - 1)
        summary.append((sch.Name, len(rows) - nhead))
    wb.close()
    return summary


# ---------------------------------------------------------------- chay
def main():
    schedules = collect_schedules()
    if not schedules:
        forms.alert(u"File đang mở không có bảng thống kê nào.", exitscript=True)

    active_id = doc.ActiveView.Id
    items = [ScheduleItem(s, checked=(s.Id == active_id)) for s in schedules]
    picked = forms.SelectFromList.show(
        items,
        title=u"Chọn bảng thống kê cần xuất Excel",
        button_name=u"Xuất Excel",
        multiselect=True,
        width=600, height=600)
    if not picked:
        script.exit()

    default = re.sub(r'[\\/:*?"<>|]', "_", doc.Title) + "_ThongKe"
    path = forms.save_file(file_ext="xlsx", default_name=default,
                           files_filter="Excel Workbook (*.xlsx)|*.xlsx")
    if not path:
        script.exit()
    if not path.lower().endswith(".xlsx"):
        path += ".xlsx"

    try:
        summary = write_workbook(path, picked)
    except IOError:
        forms.alert(u"Không ghi được file. Có thể file đang mở trong Excel:\n" + path,
                    exitscript=True)

    lines = [u"- %s: %d dòng" % (n, c) for n, c in summary]
    if forms.alert(u"Đã xuất %d bảng thống kê ra:\n%s\n\n%s\n\nMở file ngay?" % (
            len(summary), path, u"\n".join(lines)), yes=True, no=True):
        os.startfile(path)


main()
