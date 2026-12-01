# Binary LLSD mesh format (SL Mesh Asset)

The SL mesh asset is a binary LLSD container: a header map with LOD/physics
block offsets and sizes, followed by zlib-compressed LOD data blocks. The
container-header integers (counts, key lengths, offsets, sizes) are big-endian;
the vertex data inside the decompressed LOD blocks is little-endian (see
Pitfalls).

## Top-level structure

```
{ (0x7b)
count (uint32 BE) = 6
for each of 6 blocks (high_lod, medium_lod, low_lod, lowest_lod,
                       physics_mesh, physics_convex):
    k (0x6b) key_tag
    key_length (uint32 BE)
    key_bytes (ascii)
    { (0x7b) value_map
    count (uint32 BE) = 2
        k offset → i value  (uint32 BE offset into the file)
        k size   → i value  (uint32 BE byte count of the compressed block)
    }
}
```

Map keys use the `k` tag (0x6B), not the `s` (string) tag. Integer values
tag as `i` (0x69). Decompressed LOD blocks are also binary LLSD.

## LOD block structure (decompressed)

**high_lod, medium_lod, low_lod, lowest_lod, physics_mesh**:

```
[ (0x5b) array tag
count (uint32 BE) — number of submeshes
for each submesh:
    { (0x7b) map
    count — number of fields
        k Position       → b (binary)  uint16 × (numVertices × 3)  LE
        k Normal         → b (binary)  INT16  × (numVertices × 3)  LE (signed!)
        k TexCoord0      → b (binary)  uint16 × (numVertices × 2)  LE
        k TriangleList   → b (binary)  uint16 × (numTriangles × 3)  LE indices into vertices
        k PositionDomain → [ (array)   real/real/real  min and max bounds
    }
]
```

**physics_convex** (different — bare map, NOT an array):

```
{ (0x7b)
    k BoundingVerts → b  uint16 × N  (convex hull vertices)
    k MaxHull       → i  uint32
    k MinHull       → i  uint32
}
```

## Pitfalls

- **LOD + physics_mesh blocks MUST be arrays of submeshes** (`[...]`), not
  bare maps. A bare map (`{...}`) passes the server-side parser but causes
  BulletSim to report "All mesh triangles degenerate" for every face.
- **physics_convex MUST be a bare map** (`{...}`), not an array. An array
  wrapper around physics_convex also triggers the degenerate-triangles
  warning.
- **Full-resolution LOD at all levels kills the viewer.** The server handles
  it, but Singularity's `unpackVolumeFaces` rejects meshes with identical
  high-detail data at every LOD. Four "Empty face present!" warnings appear
  before the crash. The viewer expects proper LOD decimation.
- **Count fields are uint32 BE, NOT variable-length.** Unlike text LLSD where
  the count field uses a variable-length encoding, binary LLSD uses a
  fixed 4-byte big-endian integer.
- **The `k` key tag is 0x6B, not 0x62 (`b` binary tag).** Confusing because
  both are "k/b" in ASCII — `b` (0x62) wraps binary blobs; `k` (0x6B) wraps
  map key names. Using the wrong tag shifts every field boundary.
- **Vertex and triangle index values are u16 (max 65,535) per submesh.** The `TriangleList`
  and `Position` fields pack indices as unsigned 16-bit. A source model with more than
  65,535 vertices in one submesh overflows the packing and the encoder raises
  `struct.error: 'H' format requires 0 <= number <= 65535`. Decimate in Blender below that
  bound first (the SpiralCup source went 49,562 -> 5,993 verts). This is a per-submesh
  limit, so splitting a model into multiple submeshes also works, but decimation is the
  simpler fix for a single-part object.
- **Vertex/tri index values are LITTLE-endian, NOT big-endian.** Only the
  container-header integers (counts, key lengths, `offset`/`size`) are
  big-endian. The decompressed `Position`/`Normal`/`TexCoord0`/`TriangleList`
  blobs are little-endian — byte-swapping the indices produces out-of-range
  values. (Confirmed empirically against the known-good Batman sculpt, which
  decodes correctly only little-endian.)

## Verifying a block

```python
import struct, zlib

def parse_header(data, head_pos=0):
    """Return dict of block offsets/sizes from a binary LLSD mesh header."""
    pos = head_pos + 5  # skip map tag + count
    blocks = {}
    for _ in range(6):
        pos += 1  # key tag
        klen = struct.unpack('>I', data[pos:pos+4])[0]; pos += 4
        key = data[pos:pos+klen].decode('ascii'); pos += klen
        pos += 1  # value map tag
        vcount = struct.unpack('>I', data[pos:pos+4])[0]; pos += 4
        off = sz = 0
        for _ in range(vcount):
            pos += 1; iklen = struct.unpack('>I', data[pos:pos+4])[0]; pos += 4
            ikey = data[pos:pos+iklen].decode('ascii'); pos += iklen
            pos += 1; ival = struct.unpack('>i', data[pos:pos+4])[0]; pos += 4
            if ikey == 'offset': off = ival
            elif ikey == 'size': sz = ival
        blocks[key] = {'offset': off, 'size': sz}
    return blocks
```

## Working reference meshes

A known-good mesh for comparison: Batman sculpt in `Ariadne Test Region`.
Asset UUID `cf348c27-d25d-4f2a-8d96-73091055e698`, 13,321 B compressed.
Its LOD blocks have proper decimation at each level. Compare against
`~/opensim-input/sample.llmesh` for byte-level diffing.
