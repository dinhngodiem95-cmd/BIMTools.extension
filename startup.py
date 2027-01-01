# -*- coding: utf-8 -*-
"""BIM Tools - chạy khi pyRevit khởi động / Reload.

Đăng ký bộ tự động cập nhật: khi đổi Scale hoặc tên của view, hoặc khi đặt
family annotation mới (vd Khung 2D), thông số "TiLe" được ghi "1:xx" và
"Tieu_de" được ghi tên view chứa nó.
"""
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), "lib"))

from System import Guid
from Autodesk.Revit.DB import (IUpdater, UpdaterId, UpdaterRegistry, ChangePriority,
                               ElementClassFilter, ElementCategoryFilter, BuiltInCategory,
                               BuiltInParameter, ElementId, Element, View)

import bimtools_tile

UPDATER_GUID = Guid("7d1c2f4e-5b3a-4c8e-9f21-6a0b8e3d4c51")


class TiLeUpdater(IUpdater):
    def __init__(self, addin_id):
        self._id = UpdaterId(addin_id, UPDATER_GUID)

    def Execute(self, data):
        try:
            doc = data.GetDocument()
            # 1. view đổi tỉ lệ / tên -> cập nhật mọi annotation trong view đó
            for vid in data.GetModifiedElementIds():
                v = doc.GetElement(vid)
                if isinstance(v, View):
                    for inst in bimtools_tile.annotations_in_view(doc, vid):
                        bimtools_tile.update_instance(doc, inst)
            # 2. annotation mới đặt / copy sang view khác
            for eid in data.GetAddedElementIds():
                bimtools_tile.update_instance(doc, doc.GetElement(eid))
        except Exception:
            pass

    def GetUpdaterId(self):
        return self._id

    def GetUpdaterName(self):
        return "BIM Tools - Cap nhat ti le"

    def GetAdditionalInformation(self):
        return "Ghi ti le view vao thong so TiLe cua family annotation (BIM Tools)"

    def GetChangePriority(self):
        return ChangePriority.Annotations


def register():
    addin_id = __revit__.ActiveAddInId  # noqa: F821
    updater = TiLeUpdater(addin_id)
    uid = updater.GetUpdaterId()
    # Reload pyRevit: gỡ bản cũ rồi đăng ký lại
    if UpdaterRegistry.IsUpdaterRegistered(uid):
        UpdaterRegistry.UnregisterUpdater(uid)
    UpdaterRegistry.RegisterUpdater(updater, True)   # True = tuỳ chọn, file mở ở máy khác không báo lỗi
    UpdaterRegistry.AddTrigger(
        uid, ElementClassFilter(View),
        Element.GetChangeTypeParameter(ElementId(BuiltInParameter.VIEW_SCALE)))
    UpdaterRegistry.AddTrigger(
        uid, ElementClassFilter(View),
        Element.GetChangeTypeParameter(ElementId(BuiltInParameter.VIEW_NAME)))
    UpdaterRegistry.AddTrigger(
        uid, ElementCategoryFilter(BuiltInCategory.OST_GenericAnnotation),
        Element.GetChangeTypeElementAddition())


try:
    register()
except Exception as ex:
    print("BIM Tools: khong dang ky duoc bo cap nhat ti le: {}".format(ex))
