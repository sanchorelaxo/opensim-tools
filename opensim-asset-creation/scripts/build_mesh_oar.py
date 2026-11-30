#!/usr/bin/env python3
"""Build a minimal OAR containing exactly one mesh prim + its mesh asset.

Second half of the headless mesh-import pipeline: ``obj_to_llmesh.py`` produces
the ``.llmesh`` asset, this script clones an existing object from a ``save oar``
snapshot, swaps in the new mesh UUID, and repackages a one-object OAR that
``load oar`` accepts.

Why clone a template?  The ``objects/*.xml`` inside a ``save oar`` snapshot is
the exact single-line ``SceneObjectGroup`` form that ``load oar`` /
``FromXml2Format`` reads.  The ``bin/`` pretty-printed serializer (which wraps
the part in a ``<RootPart>``) is a different format and does NOT load from OAR.
Cloning a known-good sculpt/mesh prim from the region's own snapshot is the
reliable way to get a loadable object XML without hand-authoring one.

Usage:
    build_mesh_oar.py \\
        --template-oar ariadne-snapshot.oar \\
        --template "Ariadne Controller" \\
        --llmesh portal_cube.llmesh \\
        --name "Portal Cube" \\
        --position 97 121 27.5 \\
        --out portal_cube.oar

The mesh asset UUID inside the OAR must match the UUID ``obj_to_llmesh.py``
derived from the same ``--name`` (``uuid5(DNS, "<slug>-asset")``); the default
here derives it identically, and ``--mesh-uuid`` overrides both sides if you
already pinned one.
"""

import argparse
import io
import re
import sys
import tarfile
import time
import uuid

import llmesh


UUID_RE = re.compile(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                     r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12})")


def _find_template(snapshot_path, wanted):
    """Return (member_name, bytes) for the object matching ``wanted``.

    ``wanted`` is a name substring or a full object UUID.  Raises if the match
    is not unique.
    """
    wanted_l = wanted.lower()
    matches = []
    with tarfile.open(snapshot_path, "r:gz") as tar:
        for m in tar.getmembers():
            if m.name.startswith("objects/") and m.name.endswith(".xml"):
                if wanted_l in m.name.lower():
                    matches.append(m)
    if not matches:
        raise SystemExit(f"no object member matching {wanted!r} in "
                          f"{snapshot_path}")
    if len(matches) > 1:
        names = "\n  ".join(m.name for m in matches)
        raise SystemExit(f"template {wanted!r} is ambiguous; matches:\n  {names}")
    return matches[0].name


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Build a one-object mesh OAR from an existing prim "
                    "(headless)")
    ap.add_argument("--template-oar", required=True,
                    help="source `save oar` snapshot to mine a template from")
    ap.add_argument("--template", required=True,
                    help="name substring or UUID of the object to clone")
    ap.add_argument("--llmesh", required=True,
                    help=".llmesh asset (from obj_to_llmesh.py)")
    ap.add_argument("--name", required=True,
                    help="name of the new mesh object")
    ap.add_argument("--object-uuid", default=None,
                    help="override object UUID (default uuid5 from --name)")
    ap.add_argument("--mesh-uuid", default=None,
                    help="override mesh asset UUID (default uuid5 from --name)")
    ap.add_argument("--position", nargs=3, type=float, default=None,
                    metavar=("X", "Y", "Z"),
                    help="region position; defaults to the template's position")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="prim scale (default 1.0; size is already baked into "
                         "the mesh geometry by obj_to_llmesh.py)")
    ap.add_argument("--out", required=True, help="output .oar path")
    args = ap.parse_args(argv)

    schema = llmesh.slug(args.name)
    obj_uuid = (args.object_uuid or llmesh.uuid_for(schema, "object")).lower()
    mesh_uuid = (args.mesh_uuid or llmesh.uuid_for(schema, "asset")).lower()

    # ---- read template ----
    member = _find_template(args.template_oar, args.template)
    with tarfile.open(args.template_oar, "r:gz") as tar:
        ext = tar.extractfile(member)
        assert ext is not None, f"cannot extract {member}"
        data = ext.read()
    xml = data.decode("utf-8-sig")
    if not xml.startswith("<SceneObjectGroup>"):
        raise SystemExit("template is not single-line <SceneObjectGroup> form")

    # old object UUID from the member filename:  objects/<name>_<x-y-z>__<uuid>.xml
    m = re.search(r"__(" + UUID_RE.pattern + r")\.xml$", member)
    if not m:
        raise SystemExit(f"cannot derive object UUID from member name {member!r}")
    old_obj_uuid = m.group(1).lower()

    # old mesh asset UUID from the sculpt map
    sm = re.search(r"<SculptTexture>\s*<UUID>(" + UUID_RE.pattern +
                   r")</UUID>\s*</SculptTexture>", xml)
    if not sm:
        raise SystemExit("template has no <SculptTexture> asset UUID to replace")
    old_mesh_uuid = sm.group(1).lower()

    # old object name from the member filename
    nm = re.match(r"objects/(.+)_\d+-\d+-\d+__", member)
    old_name = nm.group(1) if nm else ""

    # ---- apply substitutions ----
    xml = xml.replace(old_obj_uuid, obj_uuid)
    xml = xml.replace(old_mesh_uuid, mesh_uuid)
    if old_name:
        xml = xml.replace(f"<Name>{old_name}</Name>", f"<Name>{args.name}</Name>")

    if args.position is not None:
        x, y, z = args.position
        gp = (f"<GroupPosition><X>{x:g}</X><Y>{y:g}</Y><Z>{z:g}</Z>"
              f"</GroupPosition>")
        xml = re.sub(r"<GroupPosition>.*?</GroupPosition>", gp, xml, count=1)
    else:
        m = re.search(r"<GroupPosition><X>([-\d.]+)</X>"
                      r"<Y>([-\d.]+)</Y><Z>([-\d.]+)</Z></GroupPosition>", xml)
        x, y, z = (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m \
            else (0.0, 0.0, 0.0)

    s = args.scale
    xml = re.sub(r"<Scale>.*?</Scale>",
                 f"<Scale><X>{s}</X><Y>{s}</Y><Z>{s}</Z></Scale>",
                 xml, count=1)

    # Identity rotation. The donor prim may sit rotated in the region; cloning
    # its <RotationOffset> bakes that tilt into the new object and flips the
    # mesh upside down in world (the mesh itself is orientation-correct).
    identity_rot = ("<RotationOffset><X>0</X><Y>0</Y><Z>0</Z><W>1</W>"
                    "</RotationOffset>")
    xml = re.sub(r"<RotationOffset>.*?</RotationOffset>", identity_rot, xml,
                 count=1)

    # strip scripts + media-on-a-prim -> bare mesh prim
    xml = re.sub(r"<TaskInventory>.*?</TaskInventory>",
                 "<TaskInventory></TaskInventory>", xml, count=1)
    xml = re.sub(r"<InventorySerial>\d+</InventorySerial>",
                 "<InventorySerial>0</InventorySerial>", xml, count=1)
    xml = re.sub(r"<Media>.*?</Media>", "", xml, count=1)

    # ---- assertions ----
    assert old_obj_uuid not in xml and old_mesh_uuid not in xml, \
        "template UUIDs not fully replaced"
    assert obj_uuid in xml and mesh_uuid in xml
    assert "<Name>" + args.name + "</Name>" in xml
    assert "\ufeff" not in xml and not xml.startswith("\xef\xbb\xbf")
    print("object XML validated (single-line SceneObjectGroup form)")

    # ---- assemble OAR ----
    archive_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<archive major_version="0" minor_version="8">
  <creation_info>
    <datetime>{int(time.time())}</datetime>
    <id>{uuid.uuid4()}</id>
  </creation_info>
  <assets_included>True</assets_included>
  <region_info>
    <size_in_meters>256,256</size_in_meters>
  </region_info>
</archive>"""

    with open(args.llmesh, "rb") as fh:
        mesh_asset_data = fh.read()
    ix, iy, iz = int(x), int(y), int(z)
    obj_inside = f"objects/{args.name}_{ix:03d}-{iy:03d}-{iz:03d}__{obj_uuid}.xml"
    mesh_inside = f"assets/{mesh_uuid}_mesh.llmesh"

    with tarfile.open(args.out, "w:gz") as tar:
        def add(name, payload):
            ti = tarfile.TarInfo(name)
            ti.size = len(payload)
            tar.addfile(ti, io.BytesIO(payload))

        add("archive.xml", archive_xml.encode("utf-8"))
        add(obj_inside, xml.encode("utf-8"))
        add(mesh_inside, mesh_asset_data)

    print(f"object UUID:  {obj_uuid}")
    print(f"mesh UUID:    {mesh_uuid}")
    print(f"position:     ({x}, {y}, {z})  scale: {s}")
    print(f"wrote {args.out} ({len(mesh_asset_data)}-byte mesh asset)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
