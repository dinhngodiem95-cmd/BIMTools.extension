# -*- coding: utf-8 -*-
"""To mau tab view theo tung file dang mo (bat/tat).

Click: bat/tat to mau tab (luu lai cho lan mo Revit sau).
Shift+Click: chon mau cho file dang mo / xoa mau da chon / dat lai bang mau.
Dung bo to mau tab co san cua pyRevit (DocumentTabEventUtils).
"""

import re

from pyrevit import EXEC_PARAMS, script, forms, revit
from pyrevit.coreutils.ribbon import ICON_MEDIUM
from pyrevit.userconfig import user_config
from pyrevit.revit import tabs, ui
from pyrevit.runtime import types
import pyrevit.extensions as exts

OPT_PICK = u"Chọn màu cho file đang mở"
OPT_CLEAR = u"Bỏ màu riêng của file đang mở"
OPT_RESET = u"Đặt lại bảng màu tự động"


def __selfinit__(script_cmp, ui_button_cmp, __rvt__):
    on_icon = ui.resolve_icon_file(script_cmp.directory, exts.DEFAULT_ON_ICON_FILE)
    off_icon = ui.resolve_icon_file(script_cmp.directory, exts.DEFAULT_OFF_ICON_FILE)
    icon = on_icon if user_config.colorize_docs else off_icon
    ui_button_cmp.set_icon(script_cmp.get_bundle_file(icon), icon_size=ICON_MEDIUM)


def toast(msg):
    try:
        forms.toast(msg, title="BIM Tools")
    except Exception:
        pass


def current_theme():
    theme = types.DocumentTabEventUtils.TabColoringTheme
    if theme is None:
        theme = tabs.get_tabcoloring_theme(user_config)
        types.DocumentTabEventUtils.TabColoringTheme = theme
    return theme


def doc_pattern(doc):
    # khop theo ten file dang mo
    return re.escape(doc.Title)


def remove_rule(theme, pattern):
    removed = False
    for i in reversed(range(theme.TabFilterRules.Count)):
        if str(theme.TabFilterRules[i].TitleFilter) == pattern:
            tabs.remove_tab_filterrule(theme, i)
            removed = True
    return removed


def apply_theme(theme):
    tabs.set_tabcoloring_theme(user_config, theme)
    user_config.save_changes()
    types.DocumentTabEventUtils.TabColoringTheme = theme
    if not tabs.get_doc_colorizer_state():
        tabs.toggle_doc_colorizer()
        user_config.colorize_docs = True
        user_config.save_changes()
    tabs.reset_doc_colorizer()


def pick_color():
    from System.Windows.Forms import ColorDialog, DialogResult
    dlg = ColorDialog()
    dlg.FullOpen = True
    dlg.AnyColor = True
    if dlg.ShowDialog() != DialogResult.OK:
        return None
    c = dlg.Color
    return "#FF{:02X}{:02X}{:02X}".format(c.R, c.G, c.B)


def config_menu():
    opt = forms.CommandSwitchWindow.show(
        [OPT_PICK, OPT_CLEAR, OPT_RESET], message=u"Màu tab theo file:")
    if not opt:
        return
    if opt == OPT_RESET:
        tabs.reset_doc_colorizer()
        toast(u"Đã đặt lại bảng màu tab")
        return
    doc = revit.doc
    theme = current_theme()
    pattern = doc_pattern(doc)
    if opt == OPT_CLEAR:
        if remove_rule(theme, pattern):
            apply_theme(theme)
            toast(u"Đã bỏ màu riêng của: " + doc.Title)
        else:
            toast(u"File này chưa có màu riêng")
        return
    color = pick_color()
    if not color:
        return
    remove_rule(theme, pattern)
    tabs.add_tab_filterrule(theme, color, pattern)
    apply_theme(theme)
    toast(u"Đã gán màu " + color[3:] + u" cho: " + doc.Title)


def main():
    if EXEC_PARAMS.config_mode:
        config_menu()
        return
    active = tabs.toggle_doc_colorizer()
    try:
        user_config.colorize_docs = active
        user_config.save_changes()
    except Exception:
        pass
    script.toggle_icon(active)
    toast(u"Màu tab theo file: " + (u"BẬT" if active else u"TẮT"))


if __name__ == "__main__":
    main()
