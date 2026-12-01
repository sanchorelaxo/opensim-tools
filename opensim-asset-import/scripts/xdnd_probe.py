#!/usr/bin/env python3
"""Decisive XDND probe: does the target ACCEPT a file drop?

Unlike xdnd_drop.py (which fires XdndDrop without waiting), this script acts
like a real file manager: it sends XdndEnter + XdndPosition and reads the
target's XdndStatus reply, reporting whether the accept flag is set and which
action it chose. That split is what distinguishes "the target refuses the
drop type" from "the source never delivered an XDND drag at all".

Usage: python3 xdnd_probe.py <window-id-hex>   (e.g. 0x1e00034)
Requires system /usr/bin/python3 (python-xlib); the Hermes venv lacks it.
"""
import sys
import time

from Xlib import X, protocol, display


def atom(d, name):
    return d.intern_atom(name)


def send(d, window, mtype, l0, l1, l2, l3, l4):
    ev = protocol.event.ClientMessage(window=window, client_type=mtype,
                                      data=(32, [l0, l1, l2, l3, l4]))
    window.send_event(ev)
    d.flush()


def main():
    target_id = int(sys.argv[1], 16)
    d = display.Display()
    root = d.screen().root

    XdndEnter = atom(d, 'XdndEnter')
    XdndPosition = atom(d, 'XdndPosition')
    XdndStatus = atom(d, 'XdndStatus')
    XdndLeave = atom(d, 'XdndLeave')
    XdndSelection = atom(d, 'XdndSelection')
    XdndActionCopy = atom(d, 'XdndActionCopy')
    TextUriList = atom(d, 'text/uri-list')
    TextPlain = atom(d, 'text/plain')
    UTF8 = atom(d, 'UTF8_STRING')

    target = d.create_resource_object('window', target_id)
    src = root.create_window(0, 0, 1, 1, 0, d.screen().root_depth,
                             X.InputOutput, X.CopyFromParent)
    src.change_attributes(event_mask=X.PropertyChangeMask |
                          X.SubstructureNotifyMask)
    src.set_selection_owner(XdndSelection, X.CurrentTime)
    d.sync()

    send(d, target, XdndEnter, src.id, 5 << 24, TextUriList, TextPlain, UTF8)
    send(d, target, XdndPosition, src.id, 0, (10 << 16 | 10), 0,
         XdndActionCopy)
    print('sent XdndEnter + XdndPosition, waiting for XdndStatus...',
          flush=True)

    got_status = False
    deadline = time.time() + 3.0
    while time.time() < deadline:
        # Poll pending_events(); a bare blocking next_event() hangs once the
        # reply stream is exhausted, because nothing else will ever arrive.
        while d.pending_events() > 0:
            e = d.next_event()
            if e.type != X.ClientMessage:
                continue
            if d.get_atom_name(e.client_type) == 'XdndStatus':
                got_status = True
                # A received ClientMessage's .data is (format, array('I',
                # [w0..w4])): the 32-bit words are in .data[1], not .data[0..4].
                words = e.data[1]
                accept = int(words[1]) & 1
                want_pos = (int(words[1]) >> 1) & 1
                action = d.get_atom_name(int(words[4]))
                print(f'  XdndStatus: accept={bool(accept)} '
                      f'want_position={bool(want_pos)} action={action}',
                      flush=True)
        time.sleep(0.05)

    send(d, target, XdndLeave, src.id, 0, 0, 0, 0)
    src.destroy()
    d.flush()

    if not got_status:
        print('RESULT: no XdndStatus reply (target did not respond)',
              flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    main()
