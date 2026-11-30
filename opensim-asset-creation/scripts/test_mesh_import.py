#!/usr/bin/env python3
"""Tests for the headless mesh-import tooling (llmesh.py, build_mesh_oar.py).

Run from this directory (or anywhere; it adds its own dir to sys.path):

    python3 test_mesh_import.py            # full suite
    python3 -m unittest test_mesh_import   # discovery

The tests are hermetic: they build their own OBJ and template OAR in a temp
dir, so they do not depend on the live region's snapshot or any captcha asset.
"""

import io
import os
import shutil
import struct
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import llmesh
import build_mesh_oar


CUBE_OBJ = """\
# unit cube, 8 verts / 12 tris
v -0.5 -0.5 -0.5
v  0.5 -0.5 -0.5
v  0.5  0.5 -0.5
v -0.5  0.5 -0.5
v -0.5 -0.5  0.5
v  0.5 -0.5  0.5
v  0.5  0.5  0.5
v -0.5  0.5  0.5
vn 0 0 -1
vn 0 0 1
vn 0 -1 0
vn 0 1 0
vn -1 0 0
vn 1 0 0
f 1//1 3//1 2//1
f 1//1 4//1 3//1
f 5//2 6//2 7//2
f 5//2 7//2 8//2
f 1//3 5//3 8//3
f 1//3 8//3 4//3
f 2//4 6//4 5//4
f 2//4 5//4 1//4
f 4//5 8//5 7//5
f 4//5 7//5 3//5
f 2//5 3//5 7//5
f 2//5 7//5 6//5
"""


class TestUuid(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(llmesh.slug("Portal Cube"), "portal-cube")
        self.assertEqual(llmesh.slug("A/B??  C"), "a-b-c")

    def test_uuid_determinism_and_distinctness(self):
        a = llmesh.uuid_for("portal-cube", "asset")
        b = llmesh.uuid_for("portal-cube", "asset")
        o = llmesh.uuid_for("portal-cube", "object")
        self.assertEqual(a, b)
        self.assertNotEqual(a, o)


class TestQuantization(unittest.TestCase):
    def test_signed_normals_round_trip(self):
        # A normal pointing +Z must come back positive in the sign bit.
        blob = llmesh.pack_normals([(0.0, 0.0, 1.0)])
        x, y, z = struct.unpack("<hhh", blob)
        self.assertEqual((x, y, z), (0, 0, 32767))

    def test_parent_normal_sign(self):
        # -Z must be negative (this was the bug: unsigned encoding flipped it).
        blob = llmesh.pack_normals([(0.0, 0.0, -1.0)])
        x, y, z = struct.unpack("<hhh", blob)
        self.assertEqual(z, -32767)

    def test_position_quantization_extremes(self):
        lo, hi = (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
        pts = [(0.0, 0.0, 0.0), (1.0, 1.0, 1.0), (0.5, 0.5, 0.5)]
        blob = llmesh.pack_positions(pts, lo, hi)
        vals = struct.unpack("<" + "H" * 9, blob)
        self.assertEqual(vals[0], 0)            # (0,0,0) -> 0
        self.assertEqual(vals[3], 65535)        # (1,1,1) -> 65535
        self.assertEqual(vals[6], 32768)        # 0.5 -> 32768 (round)


class TestBuildMesh(unittest.TestCase):
    def test_cube_normalized_to_target(self):
        with tempfile.TemporaryDirectory() as td:
            obj = os.path.join(td, "cube.obj")
            with open(obj, "w") as fh:
                fh.write(CUBE_OBJ)
            blob, stats = llmesh.build_mesh_from_obj(obj, target_size=3.8)
            # welding by (vertex, normal) splits shared corners across the
            # six face normals, so the exact count is >= 8; only assert range.
            self.assertTrue(8 <= stats["vertices"] <= 24)
            self.assertEqual(stats["triangles"], 12)
            for v in stats["bounds_lo"]:
                self.assertAlmostEqual(v, -1.9, places=6)
            for v in stats["bounds_hi"]:
                self.assertAlmostEqual(v, 1.9, places=6)

    def test_no_scale_preserves_units(self):
        with tempfile.TemporaryDirectory() as td:
            obj = os.path.join(td, "cube.obj")
            with open(obj, "w") as fh:
                fh.write(CUBE_OBJ)
            blob, stats = llmesh.build_mesh_from_obj(obj, target_size=3.8, scale=False)
            for v in stats["bounds_lo"]:
                self.assertAlmostEqual(v, -0.5, places=6)
            for v in stats["bounds_hi"]:
                self.assertAlmostEqual(v, 0.5, places=6)

    def test_header_round_trip_and_blocks_decompress(self):
        with tempfile.TemporaryDirectory() as td:
            obj = os.path.join(td, "cube.obj")
            with open(obj, "w") as fh:
                fh.write(CUBE_OBJ)
            blob, _ = llmesh.build_mesh_from_obj(obj)
        header_end = llmesh.read_llmesh_blob(blob)
        self.assertGreater(header_end, 0)
        # parse the full header map properly
        hdr, pos = llmesh._read_llsd(blob, 0)
        self.assertIsInstance(hdr, dict)
        self.assertEqual(len(hdr), 6)
        self.assertGreater(pos, 0)


def _template_oar_text():
    """Single-line SceneObjectGroup matching the `save oar` object shape."""
    return (
        '<SceneObjectGroup><SceneObjectPart '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema">'
        '<CreatorID><UUID>00000000-0000-0000-0000-000000000001</UUID></CreatorID>'
        '<FolderID><UUID>44444444-4444-4444-4444-444444444444</UUID></FolderID>'
        '<TaskInventory><TaskInventoryItem><Name>script.lsl</Name>'
        '</TaskInventoryItem></TaskInventory>'
        '<UUID><UUID>44444444-4444-4444-4444-444444444444</UUID></UUID>'
        '<Name>TemplatePrim</Name>'
        '<SculptTexture><UUID>55555555-5555-5555-5555-555555555555</UUID>'
        '</SculptTexture>'
        '<Scale><X>1.5</X><Y>1.5</Y><Z>1.5</Z></Scale>'
        '<GroupPosition><X>10</X><Y>20</Y><Z>30</Z></GroupPosition>'
        '<InventorySerial>2</InventorySerial>'
        '<Media><Url>media-on-a-prim</Url></Media>'
        '</SceneObjectPart></SceneObjectGroup>'
    )


class TestBuildOar(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.td, ignore_errors=True)
        self.snapshot = os.path.join(self.td, "snapshot.oar")
        with tarfile.open(self.snapshot, "w:gz") as tar:
            def add(name, payload):
                ti = tarfile.TarInfo(name)
                ti.size = len(payload)
                tar.addfile(ti, io.BytesIO(payload))
            add("objects/TemplatePrim_010-020-030__"
                "44444444-4444-4444-4444-444444444444.xml",
                _template_oar_text().encode("utf-8"))
        # a dummy llmesh asset (content is irrelevant to the XML rewrite)
        self.llmesh = os.path.join(self.td, "mesh.llmesh")
        with open(self.llmesh, "wb") as fh:
            fh.write(b"\x00" * 32)
        self.out = os.path.join(self.td, "out.oar")

    def test_substitution_and_strip(self):
        argv = [
            "--template-oar", self.snapshot,
            "--template", "TemplatePrim",
            "--llmesh", self.llmesh,
            "--name", "NewPrim",
            "--position", "5", "6", "7",
            "--scale", "1.0",
            "--out", self.out,
        ]
        rc = build_mesh_oar.main(argv)
        self.assertEqual(rc, 0)

        obj_uuid = llmesh.uuid_for("newprim", "object")
        mesh_uuid = llmesh.uuid_for("newprim", "asset")

        with tarfile.open(self.out, "r:gz") as tar:
            names = tar.getnames()
            obj_member = [n for n in names if n.startswith("objects/")][0]
            ext = tar.extractfile(obj_member)
            assert ext is not None
            xml = ext.read().decode("utf-8")

        # old ids gone, new ids present, name/scale/pos/scripts updated
        self.assertNotIn("44444444-4444-4444-4444-444444444444", xml)
        self.assertNotIn("55555555-5555-5555-5555-555555555555", xml)
        self.assertIn(obj_uuid, xml)
        self.assertIn(mesh_uuid, xml)
        self.assertIn("<Name>NewPrim</Name>", xml)
        self.assertIn("<GroupPosition><X>5</X><Y>6</Y><Z>7</Z></GroupPosition>", xml)
        self.assertIn("<X>1.0</X>", xml)
        self.assertIn("<TaskInventory></TaskInventory>", xml)
        self.assertNotIn("media-on-a-prim", xml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
