"""Binary LLSD writer/reader + SL ``llmesh`` (mesh asset) builder library.

This is the reusable core for the headless "import a 3D mesh into OpenSimulator"
pipeline.  It was reverse-engineered byte-for-byte from a real mesh asset
(``AssetType.Mesh``) dumped from ``Asset.db``, and its output has been accepted
by a live OpenSim 0.9.3 region and rendered in a viewer.

Byte-format facts (verified against the dumped asset and a live server):
  * Binary LLSD container is BIG-ENDIAN for the header integers:
      - map:       0x7b '{'  u32 count  (key,value)*count  0x7d '}'
      - array:     0x5b '['  u32 count  value*count        0x5d ']'
      - key:       0x6b 'k'  u32 blen  bytes
      - string:    0x73 's'  u32 blen  bytes
      - binary:    0x62 'b'  u32 blen  bytes
      - integer:   0x69 'i'  int32 BE
      - real:      0x72 'r'  float64 BE
      - boolean:   0x31 '1' true | 0x30 '0' false
      - undefined: 0x21 '!'
  * The vertex data INSIDE the decompressed LOD blocks is LITTLE-ENDIAN:
      - Position     3 x u16 LE per vertex, over PositionDomain [Min,Max]
      - Normal       3 x SIGNED i16 LE per vertex, implied domain [-1,1]
      - TexCoord0    2 x u16 LE per vertex
      - TriangleList 3 x u16 LE per triangle (indices into vertices)
    Getting the Normal endianness/signedness wrong only breaks the RENDER
    decoder (OpenMetaverse.Rendering.Meshmerizer), not physics: OpenSim's
    Meshing/Meshmerizer.AddSubMesh reads Position+TriangleList only.  That
    produced the classic "physical but invisible" failure.
  * Top-level llmesh = map of 6 keys -> {offset:int, size:int}, offsets relative
    to the end of the serialized header map.  The blocks follow, each a zlib
    stream that decompresses to a binary-LLSD value.

Reference decoder: OpenSim ``Meshmerizer.cs`` GenerateCoordsAndFacesFromPrimMeshData
(physics_shape -> physics_mesh -> medium_lod -> high_lod).

This module has NO hardcoded filesystem paths and NO argparse; it is meant to be
``import llmesh``'d by the CLI scripts and by the test suite.
"""

import struct
import uuid
import zlib
from collections import OrderedDict


# --------------------------------------------------------------------------
# Stable UUID convention (shared across the import tooling)
# --------------------------------------------------------------------------

def slug(name):
    """Normalize an object name to a stable, filesystem-safe slug."""
    out = []
    for ch in name.strip().lower():
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def uuid_for(schema, kind):
    """Deterministic UUID5 for a schema + kind ('asset' or 'object').

    Using a stable name (not a content hash) means re-importing the same named
    object is idempotent and yields the same UUID every run.
    """
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{schema}-{kind}"))


# --------------------------------------------------------------------------
# Binary LLSD
# --------------------------------------------------------------------------

def _u32(n):
    return struct.pack(">I", n & 0xFFFFFFFF)


def _i32(n):
    return struct.pack(">i", n)


def _f64(f):
    return struct.pack(">d", f)


def ll_binary(data):
    return b"b" + _u32(len(data)) + data


def ll_string(s):
    b = s.encode("utf-8")
    return b"s" + _u32(len(b)) + b


def ll_key(s):
    b = s.encode("utf-8")
    return b"k" + _u32(len(b)) + b


def ll_int(n):
    return b"i" + _i32(n)


def ll_real(f):
    return b"r" + _f64(f)


def ll_bool(v):
    return b"1" if v else b"0"


def ll_array(items):
    out = bytearray(b"[" + _u32(len(items)))
    for it in items:
        out += it
    out += b"]"
    return bytes(out)


def ll_map(pairs):
    """pairs: list of (key, value_bytes) preserving insertion order."""
    out = bytearray(b"{" + _u32(len(pairs)))
    for k, v in pairs:
        out += ll_key(k) + v
    out += b"}"
    return bytes(out)


def ll_vec3(x, y, z):
    return ll_array([ll_real(x), ll_real(y), ll_real(z)])


def ll_vec2(x, y):
    return ll_array([ll_real(x), ll_real(y)])


# --------------------------------------------------------------------------
# Quantization (matches OpenMetaverse Utils.UInt16ToFloat / BytesToUInt16,
#   little-endian u16)
# --------------------------------------------------------------------------

def quantize_float(v, lower, upper):
    """float -> u16 over [lower, upper]."""
    if upper == lower:
        return 0
    t = (v - lower) / (upper - lower)
    t = max(0.0, min(1.0, t))
    return int(round(t * 65535.0))


def pack_u16s(values):
    return struct.pack("<" + "H" * len(values), *values)


def pack_positions(positions, lo, hi):
    """list of (x,y,z) -> contiguous bytes of 3xu16 LE per vertex."""
    out = bytearray()
    for (x, y, z) in positions:
        out += pack_u16s([
            quantize_float(x, lo[0], hi[0]),
            quantize_float(y, lo[1], hi[1]),
            quantize_float(z, lo[2], hi[2]),
        ])
    return bytes(out)


def pack_normals(norms):
    """list of unit (x,y,z) -> contiguous bytes of 3 x SIGNED i16 LE per vertex.

    SL mesh normals are signed 16-bit over the implied domain [-1,1]:
    encoded = round(clamp(n, -1, 1) * 32767), dequantized as (S16)/32767.0f.
    They are NOT unsigned u16 (which is what the Position channel uses), so a
    normal cannot share the pack_positions path.  Getting this wrong produces
    garbage normals that the render-side OpenMetaverse decoder rejects, making
    the mesh invisible while physics (which ignores normals) still works.
    """
    out = bytearray()
    for (x, y, z) in norms:
        xi = int(round(max(-1.0, min(1.0, x)) * 32767.0))
        yi = int(round(max(-1.0, min(1.0, y)) * 32767.0))
        zi = int(round(max(-1.0, min(1.0, z)) * 32767.0))
        out += struct.pack("<hhh", xi, yi, zi)
    return bytes(out)


# --------------------------------------------------------------------------
# OBJ parsing
# --------------------------------------------------------------------------

def parse_obj(path):
    """Return (vertices, normals, faces).

    vertices: list of (x,y,z)
    normals:  list of (x,y,z)
    faces:    list of triples of (v_idx, vt_idx, vn_idx); vt is -1 if absent
    """
    vertices = []
    normals = []
    faces = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if parts[0] == "v":
                vertices.append(tuple(float(p) for p in parts[1:4]))
            elif parts[0] == "vn":
                normals.append(tuple(float(p) for p in parts[1:4]))
            elif parts[0] == "f":
                corner = []
                for grp in parts[1:]:
                    bits = grp.split("/")
                    vi = int(bits[0]) - 1
                    vti = int(bits[1]) - 1 if len(bits) > 1 and bits[1] != "" else -1
                    vni = int(bits[2]) - 1 if len(bits) > 2 and bits[2] != "" else -1
                    corner.append((vi, vti, vni))
                # triangulate n-gons (quads) naively
                for i in range(1, len(corner) - 1):
                    faces.append((corner[0], corner[i], corner[i + 1]))
    return vertices, normals, faces


# --------------------------------------------------------------------------
# Submesh building
# --------------------------------------------------------------------------

def build_submesh(vertices, normals, faces):
    """Weld OBJ corners into a per-vertex (position, normal) mesh.

    Returns (positions, norms, triangles, pos_lo, pos_hi):
      positions: list of (x,y,z)        (one per unique corner)
      norms:     list of (x,y,z)        (unit)
      triangles: list of (i,j,k)
      pos_lo/hi: per-axis min/max
    """
    weld = OrderedDict()
    positions = []
    norms = []
    triangles = []

    def idx(vi, vni):
        key = (vi, vni)
        if key not in weld:
            weld[key] = len(positions)
            positions.append(vertices[vi])
            n = normals[vni] if (vni >= 0 and vni < len(normals)) else (0.0, 0.0, 0.0)
            norms.append(n)
        return weld[key]

    for (a, b, c) in faces:
        ia = idx(a[0], a[2])
        ib = idx(b[0], b[2])
        ic = idx(c[0], c[2])
        triangles.append((ia, ib, ic))

    if positions:
        lo = [min(p[i] for p in positions) for i in range(3)]
        hi = [max(p[i] for p in positions) for i in range(3)]
    else:
        lo = hi = [0.0, 0.0, 0.0]

    return positions, norms, triangles, lo, hi


def normalize_normals(norms):
    out = []
    for (x, y, z) in norms:
        length = (x * x + y * y + z * z) ** 0.5
        if length < 1e-12:
            out.append((0.0, 0.0, 1.0))
        else:
            out.append((x / length, y / length, z / length))
    return out


def normalize_scale(positions, pos_lo, pos_hi, target_size):
    """Center positions at the origin and uniformly scale so the largest
    dimension equals target_size (meters).  Source models carry arbitrary units
    (STL/OBJ), so this normalizes to the long-standing "imported objects are
    ~2x an avatar" convention (avatar ~1.9m -> default target 3.8m)."""
    span = max(pos_hi[i] - pos_lo[i] for i in range(3)) or 1.0
    center = [(pos_lo[i] + pos_hi[i]) / 2.0 for i in range(3)]
    s = target_size / span
    scaled = [
        ((p[0] - center[0]) * s, (p[1] - center[1]) * s, (p[2] - center[2]) * s)
        for p in positions
    ]
    lo = tuple(min(p[i] for p in scaled) for i in range(3))
    hi = tuple(max(p[i] for p in scaled) for i in range(3))
    return scaled, lo, hi


def submesh_binary(positions, norms, triangles, pos_lo, pos_hi):
    """Serialize one submesh to binary LLSD bytes (with default UVs)."""
    pos_bytes = pack_positions(positions, pos_lo, pos_hi)
    nrm_bytes = pack_normals(norms)
    tri_bytes = pack_u16s([t for tri in triangles for t in tri])

    # Default UVs: all zeros (no real texture coords from STL/OBJ)
    num_verts = len(positions)
    uv_bytes = b"\x00\x00" * (2 * num_verts)  # uint16 LE u, v per vertex
    uv_lo = (0.0, 0.0)
    uv_hi = (1.0, 1.0)

    pd = ll_map([
        ("Max", ll_vec3(pos_hi[0], pos_hi[1], pos_hi[2])),
        ("Min", ll_vec3(pos_lo[0], pos_lo[1], pos_lo[2])),
    ])
    uvd = ll_map([
        ("Max", ll_vec2(uv_hi[0], uv_hi[1])),
        ("Min", ll_vec2(uv_lo[0], uv_lo[1])),
    ])
    pairs = [
        ("PositionDomain", pd),
        ("TexCoord0Domain", uvd),
        ("Position", ll_binary(pos_bytes)),
        ("Normal", ll_binary(nrm_bytes)),
        ("TexCoord0", ll_binary(uv_bytes)),
        ("TriangleList", ll_binary(tri_bytes)),
    ]
    return ll_map(pairs)


def convex_binary(positions, lo, hi):
    """AABB (8-corner) convex hull, no HullList."""
    corners = []
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                corners.append((hi[0] if dx else lo[0],
                                hi[1] if dy else lo[1],
                                hi[2] if dz else lo[2]))
    bv = pack_positions(corners, lo, hi)
    pairs = [
        ("BoundingVerts", ll_binary(bv)),
        ("Max", ll_vec3(hi[0], hi[1], hi[2])),
        ("Min", ll_vec3(lo[0], lo[1], lo[2])),
    ]
    return ll_map(pairs)


# --------------------------------------------------------------------------
# llmesh assembly
# --------------------------------------------------------------------------

def build_llmesh(submesh_bytes, convex_bytes):
    """Assemble the full llmesh: header + zlib blocks.

    All four LODs share the same full-res submesh; physics_mesh is the same
    (list-of-submesh) as the display LOD, giving real triangle physics.
    """
    lod_array = ll_array([submesh_bytes])   # list of one submesh
    lod_block = zlib.compress(lod_array, 9)
    phys_block = zlib.compress(lod_array, 9)   # physics_mesh == display LOD
    conv_block = zlib.compress(convex_bytes, 9)

    # physical block order, offsets relative to header end
    blocks = [
        ("physics_convex", conv_block),
        ("lowest_lod", lod_block),
        ("low_lod", lod_block),
        ("medium_lod", lod_block),
        ("high_lod", lod_block),
        ("physics_mesh", phys_block),
    ]
    offset = 0
    block_descr = {}
    for name, blk in blocks:
        block_descr[name] = (offset, len(blk))
        offset += len(blk)

    # header map, canonical key order matching real assets
    key_order = ["high_lod", "medium_lod", "low_lod", "lowest_lod",
                 "physics_convex", "physics_mesh"]
    pairs = []
    for k in key_order:
        off, size = block_descr[k]
        pairs.append((k, ll_map([
            ("offset", ll_int(off)),
            ("size", ll_int(size)),
        ])))
    header = ll_map(pairs)

    body = b"".join(blk for _, blk in blocks)
    return header + body


# --------------------------------------------------------------------------
# High-level: OBJ file -> llmesh blob
# --------------------------------------------------------------------------

DEFAULT_TARGET_SIZE = 3.8  # meters, ~2x a 1.9m avatar


def build_mesh_from_obj(obj_path, target_size=DEFAULT_TARGET_SIZE, scale=True):
    """Convert an OBJ mesh to a complete llmesh blob.

    Returns (blob: bytes, stats: dict).  ``scale`` normalizes the longest axis
    to ``target_size`` meters; set scale=False to preserve source units.
    """
    vertices, normals, faces = parse_obj(obj_path)
    positions, norms, triangles, pos_lo, pos_hi = build_submesh(
        vertices, normals, faces)

    if scale:
        positions, lo, hi = normalize_scale(
            positions, pos_lo, pos_hi, target_size)
    else:
        lo, hi = tuple(pos_lo), tuple(pos_hi)

    norms = normalize_normals(norms)

    sub = submesh_binary(positions, norms, triangles, lo, hi)
    conv = convex_binary(positions, lo, hi)
    blob = build_llmesh(sub, conv)

    stats = {
        "vertices": len(positions),
        "triangles": len(triangles),
        "normals_unit": len(norms),
        "bounds_lo": lo,
        "bounds_hi": hi,
        "target_size": target_size if scale else None,
    }
    return blob, stats


# --------------------------------------------------------------------------
# Round-trip reader (self-test / validation)
# --------------------------------------------------------------------------

def _read_llsd(buf, pos):
    tag = buf[pos]
    pos += 1
    if tag == 0x7B:  # {
        (cnt,) = struct.unpack(">I", buf[pos:pos + 4]); pos += 4
        items = []
        for _ in range(cnt):
            (kt,) = struct.unpack("B", buf[pos:pos + 1])
            if kt == 0x6B:
                (ln,) = struct.unpack(">I", buf[pos + 1:pos + 5]); pos += 5
                key = buf[pos:pos + ln].decode(); pos += ln
            else:
                raise AssertionError("expected key")
            val, pos = _read_llsd(buf, pos)
            items.append((key, val))
        if buf[pos] != 0x7D:
            raise AssertionError("expected }")
        return dict(items), pos + 1
    if tag == 0x5B:  # [
        (cnt,) = struct.unpack(">I", buf[pos:pos + 4]); pos += 4
        items = []
        for _ in range(cnt):
            v, pos = _read_llsd(buf, pos)
            items.append(v)
        if buf[pos] != 0x5D:
            raise AssertionError("expected ]")
        return items, pos + 1
    if tag == 0x69:  # i
        (v,) = struct.unpack(">i", buf[pos:pos + 4]); return v, pos + 4
    if tag == 0x72:  # r
        (v,) = struct.unpack(">d", buf[pos:pos + 8]); return v, pos + 8
    if tag == 0x62:  # b
        (ln,) = struct.unpack(">I", buf[pos:pos + 4]); pos += 4
        return buf[pos:pos + ln], pos + ln
    if tag == 0x73:  # s
        (ln,) = struct.unpack(">I", buf[pos:pos + 4]); pos += 4
        return buf[pos:pos + ln].decode(), pos + ln
    if tag == 0x31:
        return True, pos
    if tag == 0x30:
        return False, pos
    if tag == 0x21:
        return None, pos
    raise AssertionError("unhandled tag 0x%02x" % tag)


def read_llmesh_blob(blob):
    """Return the byte offset just past the header map (start of the blocks)."""
    _, pos = _read_llsd(blob, 0)
    return pos
