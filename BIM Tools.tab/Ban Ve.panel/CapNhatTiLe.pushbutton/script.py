# -*- coding: utf-8 -*-
"""Cập nhật TiLe (tỉ lệ view) và Tieu_de (tên view) cho mọi family annotation trong dự án."""
from pyrevit import revit, forms

import bimtools_tile

doc = revit.doc
insts = [i for i in bimtools_tile.all_annotations(doc) if bimtools_tile.is_target(i)]
if not insts:
    forms.alert(u"Không có family annotation nào có thông số TiLe hoặc Tieu_de.\n"
                u"Thêm thông số chữ (Text, Instance) tên TiLe / Tieu_de vào family rồi load lại.",
                title=u"Cập nhật tỉ lệ", exitscript=True)

changed = 0
with revit.Transaction(u"BIM Tools: Cập nhật tỉ lệ"):
    for i in insts:
        if bimtools_tile.update_instance(doc, i):
            changed += 1

forms.alert(u"Có {} khung, đã cập nhật {} khung (tỉ lệ + tên view).".format(len(insts), changed),
            title=u"Cập nhật tỉ lệ")
