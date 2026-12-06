# -*- coding: utf-8 -*-
"""Chon tat ca doi tuong dang GAN tren cac host dang chon
(tuong -> cua, cua so, lo mo; san/tran -> thiet bi face-based...)."""

from pyrevit import revit, DB, UI, forms, script
from System.Collections.Generic import List

from bimtools_host import find_hosted, describe

doc = revit.doc
uidoc = revit.uidoc
output = script.get_output()


def pick_elements():
    try:
        refs = uidoc.Selection.PickObjects(
            UI.Selection.ObjectType.Element,
            u"Chọn host (tường, sàn, trần...), xong bấm Finish (hoặc Esc để huỷ)")
    except Exception:
        return []
    return [doc.GetElement(r) for r in refs]


def main():
    hosts = [doc.GetElement(i) for i in uidoc.Selection.GetElementIds()]
    hosts = [e for e in hosts if e is not None and not isinstance(e, DB.ElementType)]
    if not hosts:
        hosts = pick_elements()
    if not hosts:
        script.exit()

    ids = List[DB.ElementId]()
    seen = set()
    rows = []
    for h in hosts:
        for el in find_hosted(doc, h):
            key = el.Id.ToString()
            if key in seen:
                continue
            seen.add(key)
            ids.Add(el.Id)
            rows.append([output.linkify(h.Id), describe(doc, h), output.linkify(el.Id), describe(doc, el)])

    if ids.Count == 0:
        forms.alert(u"Không có đối tượng nào gắn trên %d host đã chọn." % len(hosts), title=u"Chọn Hosted")
        script.exit()

    uidoc.Selection.SetElementIds(ids)
    output.set_title(u"Chọn Hosted")
    output.print_md(u"### Đã chọn **%d** đối tượng gắn trên **%d** host" % (ids.Count, len(hosts)))
    output.print_table(rows, columns=[u"Id host", u"Host", u"Id", u"Đối tượng"])


main()
