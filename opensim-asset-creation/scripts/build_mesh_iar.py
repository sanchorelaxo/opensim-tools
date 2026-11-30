#!/usr/bin/env python3
"""Build a minimal IAR containing one rezzable mesh object + its mesh asset.

Companion to ``build_mesh_oar.py`` for the INVENTORY side of the pipeline.
Whereas the OAR path rezzes the prim straight into the region via
``objects/*.xml``, an IAR drops the object into the user's inventory so they
rez it themselves.  An IAR carries three kinds of member (verified against the
OpenSim 0.9.3 archiver source, NOT from memory):

    archive.xml                                    control file (major 0, minor 3)
    inventory/<Name>__<item-uuid>.xml               <InventoryItem> ... an Object
    assets/<mesh-uuid>_mesh.llmesh                  the AssettType.Mesh blob
    assets/<object-uuid>_object.xml                 the SceneObjectGroup (Object asset)

A bare mesh (``InventoryType.Mesh``) is NOT rezzable on its own.  A rezzable
mesh is an **Object** item (``InvType=6``, ``AssetType=6``) whose Object asset
XML is a single-line ``<SceneObjectGroup>`` with ``<SculptType>5</SculptType>``
(mesh) and ``<SculptTexture><UUID>...=mesh-uuid...``.  The linking invariant:

    inventory item AssetID == object asset UUID
    object asset SculptTexture UUID == mesh asset UUID

The asset store is populated by extension scan (``_mesh.llmesh`` ->
``AssetType.Mesh=49``, ``_object.xml`` -> ``AssetType.Object=6``), NOT by
chasing item AssetIDs, so every referenced asset must be present as a member.

Member ORDER inside the TAR is enforced by the reader:

    archive.xml first, THEN all inventory/*, THEN all assets/*.

Reversing inventory vs assets aborts the load.

Usage:
    build_mesh_iar.py \
        --template-oar ariadne-snapshot.oar \
        --template "Ariadne Controller" \
        --llmesh SpiralCup.llmesh \
        --name "SpiralCup" --out SpiralCup.iar

CRITICAL -- same ``--name`` as ``obj_to_llmesh.py``: the mesh asset UUID in
the object XML must equal the UUID ``obj_to_llmesh.py`` derived from the same
name, or the object references a mesh asset that does not exist in this IAR.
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
ZERO_UUID = "00000000-0000-0000-0000-000000000000"

# Full-perm: Modify | Copy | Transfer (0x8E000).  Next-owner full perms.
PERM_BASE = 581632          # 0x8E000  Modify+Copy+Transfer
PERM_CURRENT = 2147483647   # 0x7FFFFFFF (all)
PERM_EVERYONE = 0
PERM_NEXT = 2147483647
SALE_TYPE_NOT_FOR_SALE = 0
FLAGS = 0


def _find_template(snapshot_path, wanted):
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


def build_inventory_item_xml(args, item_uuid, object_uuid, creator_uuid):
    now = int(time.time())
    return f"""<?xml version="1.0" encoding="utf-8"?>
<InventoryItem>
  <Name>{args.name}</Name>
  <ID>{item_uuid}</ID>
  <InvType>6</InvType>
  <CreatorUUID>{creator_uuid}</CreatorUUID>
  <CreationDate>{now}</CreationDate>
  <Owner>{creator_uuid}</Owner>
  <Description>{args.description}</Description>
  <AssetType>6</AssetType>
  <AssetID>{object_uuid}</AssetID>
  <SaleType>{SALE_TYPE_NOT_FOR_SALE}</SaleType>
  <SalePrice>0</SalePrice>
  <BasePermissions>{PERM_BASE}</BasePermissions>
  <CurrentPermissions>{PERM_CURRENT}</CurrentPermissions>
  <EveryOnePermissions>{PERM_EVERYONE}</EveryOnePermissions>
  <NextPermissions>{PERM_NEXT}</NextPermissions>
  <Flags>{FLAGS}</Flags>
  <GroupID>{ZERO_UUID}</GroupID>
  <GroupOwned>False</GroupOwned>
</InventoryItem>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Build a one-object mesh IAR from an existing prim "
                    "(headless)")
    ap.add_argument("--template-oar", required=True,
                    help="source `save oar` snapshot to mine a mesh prim from")
    ap.add_argument("--template", required=True,
                    help="name substring or UUID of the mesh object to clone")
    ap.add_argument("--llmesh", required=True,
                    help=".llmesh asset (from obj_to_llmesh.py)")
    ap.add_argument("--name", required=True,
                    help="name of the new mesh object (seeds the mesh UUID)")
    ap.add_argument("--description", default="",
                    help="inventory item description")
    ap.add_argument("--creator-uuid", default=None,
                    help="creator/owner UUID for the item (default Zero)")
    ap.add_argument("--object-uuid", default=None,
                    help="override object asset UUID (default uuid5 from --name)")
    ap.add_argument("--mesh-uuid", default=None,
                    help="override mesh asset UUID (default uuid5 from --name)")
    ap.add_argument("--out", required=True, help="output .iar path")
    args = ap.parse_args(argv)

    schema = llmesh.slug(args.name)
    obj_uuid = (args.object_uuid or llmesh.uuid_for(schema, "object")).lower()
    mesh_uuid = (args.mesh_uuid or llmesh.uuid_for(schema, "asset")).lower()
    item_uuid = str(uuid.uuid4()).lower()
    creator_uuid = (args.creator_uuid or ZERO_UUID).lower()

    # ---- mine + transform the object SceneObjectGroup (same as build_mesh_oar) ----
    member = _find_template(args.template_oar, args.template)
    with tarfile.open(args.template_oar, "r:gz") as tar:
        ext = tar.extractfile(member)
        assert ext is not None, f"cannot extract {member}"
        data = ext.read()
    xml = data.decode("utf-8-sig")
    if not xml.startswith("<SceneObjectGroup>"):
        raise SystemExit("template is not single-line <SceneObjectGroup> form")

    m = re.search(r"__(" + UUID_RE.pattern + r")\.xml$", member)
    if not m:
        raise SystemExit(f"cannot derive object UUID from member name {member!r}")
    old_obj_uuid = m.group(1).lower()

    sm = re.search(r"<SculptTexture>\s*<UUID>(" + UUID_RE.pattern +
                   r")</UUID>\s*</SculptTexture>", xml)
    if not sm:
        raise SystemExit("template has no <SculptTexture> asset UUID to replace")
    old_mesh_uuid = sm.group(1).lower()

    # confirm the template is actually a MESH prim, not a legacy sculpt
    st = re.search(r"<SculptType>(\d+)</SculptType>", xml)
    if not st or st.group(1) != "5":
        raise SystemExit("template SculptType must be 5 (mesh); "
                         f"got {st.group(1) if st else 'none'}")

    nm = re.match(r"objects/(.+)_\d+-\d+-\d+__", member)
    old_name = nm.group(1) if nm else ""

    xml = xml.replace(old_obj_uuid, obj_uuid)
    xml = xml.replace(old_mesh_uuid, mesh_uuid)
    if old_name:
        xml = xml.replace(f"<Name>{old_name}</Name>",
                          f"<Name>{args.name}</Name>")

    # normalize scale: the llmesh was already dimension-normalized, so a
    # uniform 1.0 avoids multiplying it by the template prim's old scale.
    xml = re.sub(r"<Scale>.*?</Scale>",
                 "<Scale><X>1</X><Y>1</Y><Z>1</Z></Scale>",
                 xml, count=1)

    # inventory items are rezzed fresh, so drop the template's old position
    zero_pos = "<GroupPosition><X>0</X><Y>0</Y><Z>0</Z></GroupPosition>"
    xml = re.sub(r"<GroupPosition>.*?</GroupPosition>", zero_pos, xml, count=1)

    # Identity rotation. The donor prim may sit rotated in the region; cloning
    # its <RotationOffset> bakes that tilt into the new object and flips the
    # mesh upside down in world (the mesh itself is orientation-correct).
    identity_rot = ("<RotationOffset><X>0</X><Y>0</Y><Z>0</Z><W>1</W>"
                    "</RotationOffset>")
    xml = re.sub(r"<RotationOffset>.*?</RotationOffset>", identity_rot, xml,
                 count=1)

    xml = re.sub(r"<TaskInventory>.*?</TaskInventory>",
                 "<TaskInventory></TaskInventory>", xml, count=1)
    xml = re.sub(r"<InventorySerial>\d+</InventorySerial>",
                 "<InventorySerial>0</InventorySerial>", xml, count=1)
    xml = re.sub(r"<Media>.*?</Media>", "", xml, count=1)

    # The OAR objects/ member is in "xml2 format": <SceneObjectPart>
    # directly under <SceneObjectGroup>.  An IAR Object asset is read by
    # SceneObjectSerializer.FromOriginalXmlFormat, which requires the root
    # part wrapped in <RootPart> (it does ReadToFollowing("RootPart") first —
    # without the wrapper that search hits EOF and deserialization aborts).
    # Wrap the single part and turn the self-closing <OtherParts/> into a
    # proper (possibly empty) container.
    if "<RootPart>" not in xml:
        xml = xml.replace("<SceneObjectGroup><SceneObjectPart",
                          "<SceneObjectGroup><RootPart><SceneObjectPart", 1)
        xml = xml.replace("</SceneObjectPart><OtherParts />",
                          "</SceneObjectPart></RootPart>"
                          "<OtherParts></OtherParts>", 1)
        if "</RootPart>" not in xml:
            raise SystemExit("RootPart wrapper did not apply (unexpected "
                             "template structure)")

    assert old_obj_uuid not in xml and old_mesh_uuid not in xml, \
        "template UUIDs not fully replaced"
    assert obj_uuid in xml and mesh_uuid in xml
    assert "<Name>" + args.name + "</Name>" in xml
    assert "\ufeff" not in xml and not xml.startswith("\xef\xbb\xbf")
    print("object XML validated (single-line SceneObjectGroup, SculptType=5)")

    # ---- assemble IAR ----
    archive_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<archive major_version="0" minor_version="3">
  <assets_included>True</assets_included>
</archive>"""

    with open(args.llmesh, "rb") as fh:
        mesh_asset_data = fh.read()

    item_xml = build_inventory_item_xml(args, item_uuid, obj_uuid, creator_uuid)

    item_inside = f"inventory/{args.name}__{item_uuid}.xml"
    obj_inside = f"assets/{obj_uuid}_object.xml"
    mesh_inside = f"assets/{mesh_uuid}_mesh.llmesh"

    with tarfile.open(args.out, "w:gz") as tar:
        def add(name, payload):
            ti = tarfile.TarInfo(name)
            ti.size = len(payload)
            tar.addfile(ti, io.BytesIO(payload))

        # ORDER IS ENFORCED BY THE READER: control, then inventory, then assets
        add("archive.xml", archive_xml.encode("utf-8"))
        add(item_inside, item_xml.encode("utf-8"))
        add(obj_inside, xml.encode("utf-8"))
        add(mesh_inside, mesh_asset_data)

    print(f"item UUID:    {item_uuid}")
    print(f"object UUID:  {obj_uuid}")
    print(f"mesh UUID:    {mesh_uuid}")
    print(f"wrote {args.out} ({len(mesh_asset_data)}-byte mesh asset)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
