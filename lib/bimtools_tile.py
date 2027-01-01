# -*- coding: utf-8 -*-
"""Ghi tỉ lệ view vào thông số chữ "TiLe" của các family annotation (vd Khung 2D).

Dùng chung cho startup.py (tự động) và nút "Cập nhật tỉ lệ" (bấm tay).
"""
from Autodesk.Revit.DB import (BuiltInCategory, FilteredElementCollector,
                               FamilyInstance, StorageType, View)

# Tên thông số được nhận (family nào có 1 trong các tên này sẽ được cập nhật)
PARAM_NAMES = [u"TiLe", u"Ti_le", u"Ti le", u"Tỉ lệ", u"Ti_Le"]


def scale_text(view):
    try:
        return u"1:{}".format(view.Scale)
    except Exception:
        return None


def find_param(inst):
    for n in PARAM_NAMES:
        p = inst.LookupParameter(n)
        if p is not None and p.StorageType == StorageType.String and not p.IsReadOnly:
            return p
    return None


def update_instance(doc, inst):
    """Trả về True nếu đã đổi giá trị."""
    if not isinstance(inst, FamilyInstance):
        return False
    p = find_param(inst)
    if p is None:
        return False
    view = doc.GetElement(inst.OwnerViewId)
    if not isinstance(view, View):
        return False
    txt = scale_text(view)
    if txt is None or p.AsString() == txt:
        return False
    p.Set(txt)
    return True


def annotations_in_view(doc, view_id):
    return FilteredElementCollector(doc, view_id)\
        .OfCategory(BuiltInCategory.OST_GenericAnnotation)\
        .WhereElementIsNotElementType().ToElements()


def all_annotations(doc):
    return FilteredElementCollector(doc)\
        .OfCategory(BuiltInCategory.OST_GenericAnnotation)\
        .WhereElementIsNotElementType().ToElements()
