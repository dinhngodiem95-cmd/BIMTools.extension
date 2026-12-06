# -*- coding: utf-8 -*-
"""Chon dung HOST cua cac doi tuong dang chon (cua, cua so, thiet bi, lo mo, thep, tag...).
Chua chon gi thi tool cho ban pick doi tuong tren man hinh."""

from pyrevit import revit, DB, UI, forms, script
from System.Collections.Generic import List

from bimtools_host import find_hosts, describe

doc = revit.doc
uidoc = revit.uidoc
output = script.get_output()


def pick_elements():
    try:
        refs = uidoc.Selection.PickObjects(
            UI.Selection.ObjectType.Element,
            u"Chọn các đối tượng cần tìm host, xong bấm Finish (hoặc Esc để huỷ)")
    except Exception:
        return []
    return [doc.GetElement(r) for r in refs]


def main():
    elements = [doc.GetElement(i) for i in uidoc.Selection.GetElementIds()]
    elements = [e for e in elements if e is not None and not isinstance(e, DB.ElementType)]
    if not elements:
        elements = pick_elements()
    if not elements:
        script.exit()

    host_ids = List[DB.ElementId]()
    seen = set()
    rows = []
    missing = []
    for el in elements:
        hosts = find_hosts(doc, el)
        if not hosts:
            missing.append(el)
            continue
        for h, note in hosts:
            rows.append([output.linkify(el.Id), describe(doc, el),
                         output.linkify(h.Id), describe(doc, h), note])
            key = h.Id.ToString()
            if key not in seen:
                seen.add(key)
                host_ids.Add(h.Id)

    if host_ids.Count == 0:
        forms.alert(u"Không tìm thấy host cho %d đối tượng đã chọn.\n"
                    u"(Đối tượng không gắn vào host nào, ví dụ family đặt theo Level.)" % len(elements),
                    title=u"Chọn Host")
        script.exit()

    uidoc.Selection.SetElementIds(host_ids)
    try:
        uidoc.ShowElements(host_ids)
    except Exception:
        pass

    # Chi hien bang ket qua khi chon nhieu doi tuong hoac co doi tuong khong co host
    if len(elements) > 1 or missing or any(r[4] for r in rows):
        output.set_title(u"Chọn Host")
        output.print_md(u"### Đã chọn **%d** host của **%d** đối tượng" % (host_ids.Count, len(elements)))
        output.print_table(rows, columns=[u"Id", u"Đối tượng", u"Id host", u"Host", u"Ghi chú"])
        if missing:
            output.print_md(u"**Không có host (%d):**" % len(missing))
            for el in missing:
                print(u"- %s %s" % (output.linkify(el.Id), describe(doc, el)))


main()
