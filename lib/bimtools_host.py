# -*- coding: utf-8 -*-
"""Ham dung chung: tim host cua doi tuong va tim doi tuong dang gan tren host."""

from pyrevit import DB


def _eid_int(eid):
    try:
        return eid.Value
    except AttributeError:
        return eid.IntegerValue


def _valid(eid):
    return eid is not None and eid != DB.ElementId.InvalidElementId


def describe(doc, el):
    """Mo ta ngan: Category - Family : Type [id]."""
    if el is None:
        return u"-"
    cat = el.Category.Name if el.Category else el.GetType().Name
    name = el.Name
    if isinstance(el, DB.FamilyInstance):
        try:
            name = u"%s : %s" % (el.Symbol.Family.Name, el.Symbol.Name)
        except Exception:
            pass
    return u"%s - %s [%d]" % (cat, name, _eid_int(el.Id))


def find_hosts(doc, el):
    """Tra ve danh sach (host_element, ghi_chu) cua mot doi tuong.

    host_element thuoc doc hien tai (voi host trong file link thi la RevitLinkInstance,
    ghi_chu cho biet doi tuong that trong link)."""
    hosts = []

    def add(h, note=u""):
        if h is not None and all(_eid_int(h.Id) != _eid_int(x.Id) for x, _ in hosts):
            hosts.append((h, note))

    # 1. Family instance: cua, cua so, thiet bi, family face-based
    if isinstance(el, DB.FamilyInstance):
        host = el.Host
        note = u""
        try:
            ref = el.HostFace
        except Exception:
            ref = None
        if isinstance(host, DB.RevitLinkInstance) and ref is not None and _valid(ref.LinkedElementId):
            link_doc = host.GetLinkDocument()
            if link_doc is not None:
                note = u"trong link: " + describe(link_doc, link_doc.GetElement(ref.LinkedElementId))
        if host is not None:
            add(host, note)
        elif ref is not None and _valid(ref.ElementId):
            add(doc.GetElement(ref.ElementId), u"host theo mặt (face)")
        if el.SuperComponent is not None:
            add(el.SuperComponent, u"family lồng (nested) - family cha")

    # 2. Lo mo (Opening): lo tuong, lo sang...
    elif isinstance(el, DB.Opening):
        if el.Host is not None:
            add(el.Host)

    # 3. Go tuong / Reveal (Wall sweep)
    elif isinstance(el, DB.WallSweep):
        for hid in el.GetHostIds():
            add(doc.GetElement(hid))

    # 4. Tag: "host" la doi tuong duoc tag
    elif isinstance(el, DB.IndependentTag):
        try:
            ids = el.GetTaggedLocalElementIds()
        except AttributeError:
            ids = [el.TaggedLocalElementId]
        for tid in ids:
            if _valid(tid):
                add(doc.GetElement(tid), u"đối tượng được tag")

    # 5. Thep (Rebar, AreaReinforcement, PathReinforcement...) va doi tuong co GetHostId
    if not hosts:
        get_host_id = getattr(el, "GetHostId", None)
        if get_host_id is not None:
            try:
                hid = get_host_id()
                if _valid(hid):
                    add(doc.GetElement(hid))
            except Exception:
                pass

    # 6. Du phong: tham so HOST_ID_PARAM
    if not hosts:
        p = el.get_Parameter(DB.BuiltInParameter.HOST_ID_PARAM)
        if p is not None and p.StorageType == DB.StorageType.ElementId and _valid(p.AsElementId()):
            add(doc.GetElement(p.AsElementId()))

    return hosts


def find_hosted(doc, host):
    """Tra ve danh sach doi tuong dang gan tren host (cua, cua so, lo mo, family face-based...)."""
    hid = _eid_int(host.Id)
    found = {}

    if isinstance(host, DB.HostObject):
        try:
            for i in host.FindInserts(True, True, True, True):
                found[_eid_int(i)] = doc.GetElement(i)
        except Exception:
            pass

    for fi in DB.FilteredElementCollector(doc).OfClass(DB.FamilyInstance).WhereElementIsNotElementType():
        h = fi.Host
        if h is not None and _eid_int(h.Id) == hid:
            found[_eid_int(fi.Id)] = fi
            continue
        try:
            ref = fi.HostFace
            if ref is not None and _eid_int(ref.ElementId) == hid and not isinstance(h, DB.RevitLinkInstance):
                found[_eid_int(fi.Id)] = fi
        except Exception:
            pass

    for op in DB.FilteredElementCollector(doc).OfClass(DB.Opening):
        if op.Host is not None and _eid_int(op.Host.Id) == hid:
            found[_eid_int(op.Id)] = op

    found.pop(hid, None)
    return [e for e in found.values() if e is not None]
