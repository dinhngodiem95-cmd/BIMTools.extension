# -*- coding: utf-8 -*-
"""Ghi tỉ lệ view vào thông số chữ "TiLe" và tên view vào "Tieu_de"
của các family annotation (vd Khung 2D).

Khung nào muốn giữ tiêu đề gõ tay: thêm thông số Yes/No "Tieu_de_tu_dong"
vào family và bỏ tick (No) cho khung đó.

Dùng chung cho startup.py (tự động) và nút "Cập nhật tỉ lệ" (bấm tay).
"""
from Autodesk.Revit.DB import (BuiltInCategory, FilteredElementCollector,
                               FamilyInstance, StorageType, View)

# Tên thông số được nhận (family nào có 1 trong các tên này sẽ được cập nhật)
PARAM_NAMES = [u"TiLe", u"Ti_le", u"Ti le", u"Tỉ lệ", u"Ti_Le"]
TITLE_NAMES = [u"Tieu_de", u"TieuDe", u"Tiêu đề"]
TITLE_SWITCH = u"Tieu_de_tu_dong"


LINE_BREAK = u"//"   # trong tên view, "//" = xuống dòng ở tiêu đề


def title_text(view):
    """Tên view; mỗi dấu // được đổi thành xuống dòng."""
    parts = [x.strip() for x in view.Name.split(LINE_BREAK)]
    return u"\r\n".join(x for x in parts if x)


def scale_text(view):
    try:
        return u"1:{}".format(view.Scale)
    except Exception:
        return None


def _find(inst, names):
    for n in names:
        p = inst.LookupParameter(n)
        if p is not None and p.StorageType == StorageType.String and not p.IsReadOnly:
            return p
    return None


def find_param(inst):
    """Thông số tỉ lệ (TiLe)."""
    return _find(inst, PARAM_NAMES)


def find_title(inst):
    """Thông số tiêu đề, trừ khi khung tắt Tieu_de_tu_dong."""
    sw = inst.LookupParameter(TITLE_SWITCH)
    if sw is not None and sw.StorageType == StorageType.Integer and sw.AsInteger() == 0:
        return None
    return _find(inst, TITLE_NAMES)


def is_target(inst):
    return isinstance(inst, FamilyInstance) and \
        (find_param(inst) is not None or find_title(inst) is not None)


def _set(p, txt):
    if p is None or txt is None or p.AsString() == txt:
        return False
    p.Set(txt)
    return True


def update_instance(doc, inst):
    """Ghi tỉ lệ + tên view. Trả về True nếu có đổi giá trị."""
    if not isinstance(inst, FamilyInstance):
        return False
    view = doc.GetElement(inst.OwnerViewId)
    if not isinstance(view, View):
        return False
    a = _set(find_param(inst), scale_text(view))
    b = _set(find_title(inst), title_text(view))
    return a or b


def annotations_in_view(doc, view_id):
    return FilteredElementCollector(doc, view_id)\
        .OfCategory(BuiltInCategory.OST_GenericAnnotation)\
        .WhereElementIsNotElementType().ToElements()


def all_annotations(doc):
    return FilteredElementCollector(doc)\
        .OfCategory(BuiltInCategory.OST_GenericAnnotation)\
        .WhereElementIsNotElementType().ToElements()
