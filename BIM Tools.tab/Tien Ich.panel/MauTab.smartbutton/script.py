# -*- coding: utf-8 -*-
"""To mau tab view theo tung file dang mo (bat/tat).

Dung bo to mau tab co san cua pyRevit (DocumentTabEventUtils):
moi tai lieu dang mo duoc gan mot mau, tat ca tab view cua tai lieu do
mang cung mau. Trang thai bat/tat duoc luu vao cau hinh pyRevit nen lan
mo Revit sau van giu nguyen. Shift+Click: dat lai bang mau.
"""

from pyrevit import EXEC_PARAMS, script, forms
from pyrevit.coreutils.ribbon import ICON_MEDIUM
from pyrevit.userconfig import user_config
from pyrevit.revit import tabs, ui
import pyrevit.extensions as exts


def __selfinit__(script_cmp, ui_button_cmp, __rvt__):
    on_icon = ui.resolve_icon_file(script_cmp.directory, exts.DEFAULT_ON_ICON_FILE)
    off_icon = ui.resolve_icon_file(script_cmp.directory, exts.DEFAULT_OFF_ICON_FILE)
    icon = on_icon if user_config.colorize_docs else off_icon
    ui_button_cmp.set_icon(script_cmp.get_bundle_file(icon), icon_size=ICON_MEDIUM)


def main():
    if EXEC_PARAMS.config_mode:
        tabs.reset_doc_colorizer()
        forms.toast(u"Đã đặt lại bảng màu tab", title="BIM Tools")
        return

    active = tabs.toggle_doc_colorizer()
    # luu trang thai cho lan mo Revit sau
    try:
        user_config.colorize_docs = active
        user_config.save_changes()
    except Exception:
        pass
    script.toggle_icon(active)
    try:
        forms.toast(u"Màu tab theo file: " + (u"BẬT" if active else u"TẮT"),
                    title="BIM Tools")
    except Exception:
        pass


if __name__ == "__main__":
    main()
