# -*- coding: utf-8 -*-
"""Dao phia TRONG <-> NGOAI cua tuong dang chon, GIU NGUYEN vi tri tuong.

Lenh lat (Flip) mac dinh cua Revit lat quanh Location Line, nen neu Location Line
la mat hoan thien thi tuong bi nhay sang ben kia. Tool nay tam chuyen Location Line
ve Wall Centerline, lat, roi tra Location Line ve nhu cu -> tuong dung yen,
chi cac lop ben trong / ben ngoai doi cho cho nhau.
Chua chon gi thi tool cho ban pick tuong tren man hinh."""

from pyrevit import revit, DB, UI, forms, script

doc = revit.doc
uidoc = revit.uidoc
output = script.get_output()

CENTER = int(DB.WallLocationLine.WallCenterline)


class WallFilter(UI.Selection.ISelectionFilter):
    def AllowElement(self, e):
        return isinstance(e, DB.Wall)

    def AllowReference(self, r, p):
        return False


def to_parent(w):
    """Tuong thanh phan cua tuong xep chong (stacked) -> lay tuong cha."""
    try:
        if w.IsStackedWallMember:
            return doc.GetElement(w.StackedWallOwnerId)
    except Exception:
        pass
    return w


def get_walls():
    walls = {}
    for eid in uidoc.Selection.GetElementIds():
        e = doc.GetElement(eid)
        if isinstance(e, DB.Wall):
            p = to_parent(e)
            walls[p.Id.ToString()] = p
    if not walls:
        try:
            refs = uidoc.Selection.PickObjects(
                UI.Selection.ObjectType.Element, WallFilter(),
                u"Chọn các tường cần đảo trong/ngoài, xong bấm Finish (hoặc Esc để huỷ)")
        except Exception:
            return []
        for r in refs:
            p = to_parent(doc.GetElement(r))
            walls[p.Id.ToString()] = p
    return list(walls.values())


def flip_in_place(w):
    """Lat tuong ma khong doi vi tri. Tra ve None neu thanh cong, hoac ly do loi."""
    if w.Pinned:
        return u"tường đang bị ghim (Pinned)"
    p = w.get_Parameter(DB.BuiltInParameter.WALL_KEY_REF_PARAM)
    old = p.AsInteger() if p is not None else CENTER
    changed = False
    if p is not None and not p.IsReadOnly and old != CENTER:
        p.Set(CENTER)
        changed = True
    w.Flip()
    if changed:
        p.Set(old)
    return None


def main():
    walls = get_walls()
    if not walls:
        script.exit()

    done, failed = [], []
    with revit.Transaction(u"Đảo trong/ngoài tường"):
        for w in walls:
            try:
                err = flip_in_place(w)
            except Exception as ex:
                err = str(ex)
            if err:
                failed.append((w, err))
            else:
                done.append(w)

    if failed:
        output.set_title(u"Đảo trong/ngoài tường")
        output.print_md(u"### Đã đảo **%d** tường, **%d** tường không đảo được" % (len(done), len(failed)))
        for w, err in failed:
            print(u"- %s %s: %s" % (output.linkify(w.Id), w.Name, err))
    elif len(done) > 1:
        try:
            forms.toast(u"Đã đảo trong/ngoài %d tường" % len(done), title=u"BIM Tools")
        except Exception:
            pass


main()
