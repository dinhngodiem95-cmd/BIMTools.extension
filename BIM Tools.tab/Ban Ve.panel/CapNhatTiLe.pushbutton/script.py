# -*- coding: utf-8 -*-
"""Cập nhật thông số TiLe (tỉ lệ view) cho mọi family annotation trong dự án."""
from pyrevit import revit, forms

import bimtools_tile

doc = revit.doc
insts = [i for i in bimtools_tile.all_annotations(doc) if bimtools_tile.find_param(i) is not None]
if not insts:
    forms.alert(u"Không có family annotation nào có thông số TiLe.\n"
                u"Thêm thông số chữ (Text, Instance) tên TiLe vào family rồi load lại.",
                title=u"Cập nhật tỉ lệ", exitscript=True)

changed = 0
with revit.Transaction(u"BIM Tools: Cập nhật tỉ lệ"):
    for i in insts:
        if bimtools_tile.update_instance(doc, i):
            changed += 1

forms.alert(u"Có {} khung có thông số TiLe, đã cập nhật {} khung.".format(len(insts), changed),
            title=u"Cập nhật tỉ lệ")
