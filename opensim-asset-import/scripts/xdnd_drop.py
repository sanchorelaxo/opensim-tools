#!/usr/bin/env python3
"""Minimal XDND *source*: deliver a text/uri-list file drop to an X11 window.

Use to test Firestorm's native STL drag-and-drop on an already-running client
without xdotool/ydotool/wmctrl. Only needs python-xlib (system package).

Usage:
    DISPLAY=:1 /usr/bin/python3 xdnd_drop.py <window-id-hex> <local-path>

Talks the XDND protocol as the drag source so SDL (the drop target) receives a
proper SDL_EVENT_DROP_FILE. Confirm the target accepts drops first with
`xprop -id <winid> XdndAware` (expect BITMAP on the client window, not the frame).
`served=True` in the output means SDL requested the text/uri-list selection,
which is what happens right before it emits the drop event.
"""
import sys
import time

from Xlib import X, protocol, display


def atom(d, name):
    return d.intern_atom(name)


def send_msg(d, window, mtype, l0, l1, l2, l3, l4):
    ev = protocol.event.ClientMessage(
        window=window, client_type=mtype, data=(32, [l0, l1, l2, l3, l4]))
    window.send_event(ev)
    d.flush()


def main():
    win_hex = sys.argv[1]
    path = sys.argv[2]
    win_id = int(win_hex, 16)

    d = display.Display()
    root = d.screen().root

    XdndAware = atom(d, "XdndAware")
    XdndSelection = atom(d, "XdndSelection")
    XdndEnter = atom(d, "XdndEnter")
    XdndPosition = atom(d, "XdndPosition")
    XdndDrop = atom(d, "XdndDrop")
    XdndActionCopy = atom(d, "XdndActionCopy")
    TextUriList = atom(d, "text/uri-list")
    TextPlain = atom(d, "text/plain")
    UTF8 = atom(d, "UTF8_STRING")
    TM_STR = atom(d, "STRING")
    Targets = atom(d, "TARGETS")
    Timestamp = atom(d, "TIMESTAMP")
    Multiple = atom(d, "MULTIPLE")

    target = d.create_resource_object("window", win_id)

    # Source window and own the Xdnd selection.
    src = root.create_window(0, 0, 1, 1, 0, d.screen().root_depth,
                             X.InputOutput, X.CopyFromParent)
    src.set_selection_owner(XdndSelection, X.CurrentTime)
    d.sync()

    uri = "file://" + path + "\r\n"

    # XdndEnter: l0=src, l1=version(5)<<24, l2/l3/l4 = the offered types.
    send_msg(d, target, XdndEnter, src.id, 5 << 24,
             TextUriList, TextPlain, UTF8)
    # XdndPosition: l0=src, l2=(x<<16|y), l4=action(copy)
    send_msg(d, target, XdndPosition, src.id, 0, (10 << 16 | 10),
             0, XdndActionCopy)
    # XdndDrop: l0=src, l2=timestamp, l4=action
    send_msg(d, target, XdndDrop, src.id, 0, X.CurrentTime, 0, XdndActionCopy)
    d.flush()

    # Serve the selection for a few seconds (SDL requests text/uri-list).
    served = False
    end = time.time() + 5.0
    while time.time() < end:
        e = d.next_event()
        if e.type != X.SelectionRequest:
            continue
        req = e.requestor
        prop = e.property
        tgt = e.target
        sel = e.selection
        t = e.time

        def reply_data(atom_type, fmt, data):
            req.change_property(prop, atom_type, fmt, data, X.PropModeReplace)
            notify = protocol.event.SelectionNotify(
                time=X.CurrentTime, requestor=req, selection=sel,
                target=tgt, property=prop)
            req.send_event(notify)
            d.flush()

        if tgt == Targets:
            reply_data(atom(d, "ATOM"), 32,
                       [TextUriList, TextPlain, UTF8, TM_STR,
                        Targets, Timestamp, Multiple])
            served = True
        elif tgt == Timestamp:
            reply_data(atom(d, "INTEGER"), 32, [int(t or 0)])
            served = True
        elif tgt == TextUriList:
            reply_data(TextUriList, 8, uri.encode("utf-8"))
            served = True
        elif tgt in (TextPlain, UTF8, TM_STR):
            reply_data(tgt, 8, path.encode("utf-8"))
            served = True
        elif tgt == Multiple:
            served = True  # SDL requests text/uri-list directly, not MULTIPLE
        else:
            notify = protocol.event.SelectionNotify(
                time=X.CurrentTime, requestor=req, selection=sel,
                target=tgt, property=0)
            req.send_event(notify)
            d.flush()

    d.flush()
    print("drop sent to 0x%x; served=%s" % (win_id, served))


if __name__ == "__main__":
    main()
