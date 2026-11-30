#!/usr/bin/env python3
"""Convert an STL mesh into an OBJ file (headless, no Blender/assimp).

This is the front door of the mesh-import pipeline for meshes that arrive as
STL (the common export format for CAD / 3D-printing work).  STL is just an
unstructured triangle soup with one face normal per triangle; this converter
turns it into a welded OBJ with shared, smoothly-shaded vertices so the
existing ``obj_to_llmesh.py`` step runs unchanged.

Supported input: binary STL (80-byte header + u32 tri count + 50-byte records)
and ASCII STL (``facet normal ... outer loop vertex ... endloop endfacet``).
Detection is by first non-whitespace bytes (``solid`` prefix or NUL header),
not by extension.

Usage:
    stl_to_obj.py part.stl -o part.obj

Weld + smooth: unique vertex positions are deduplicated; each vertex normal is
the area-weighted average of its incident face normals, so curved surfaces
render smoothly instead of as flat facets.  A vertex count above 65535
(the llmesh u16 index ceiling) is reported as a warning; decimate the source
(e.g. the existing Blender decimate path) before importing in that case.
"""

import argparse
import struct
import sys


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

def _read_binary_stl(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    if len(raw) < 84:
        raise SystemExit("STL file too short to be binary")
    (ntri,) = struct.unpack("<I", raw[80:84])
    expected = 84 + 50 * ntri
    if len(raw) < expected:
        # Some writers omit the closing records or append extra; be lenient.
        if len(raw) != expected:
            pass
    tris = []
    off = 84
    for i in range(ntri):
        rec = raw[off:off + 50]
        if len(rec) < 50:
            break
        # 12-byte normal, then 3 x 12-byte vertices, then 2-byte attr
        vals = struct.unpack("<12f", rec[:48])
        facenorm = vals[0:3]
        v = [tuple(vals[3:6]), tuple(vals[6:9]), tuple(vals[9:12])]
        tris.append((facenorm, v))
        off += 50
    if not tris:
        raise SystemExit("STL binary parsed to zero triangles")
    return tris


def _read_ascii_stl(path):
    tris = []
    with open(path) as fh:
        lines = [ln.strip() for ln in fh]
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        if ln.lower().startswith("facet"):
            parts = ln.split()
            facenorm = (float(parts[2]), float(parts[3]), float(parts[4]))
            verts = []
            i += 1
            while i < n and not lines[i].lower().startswith("endfacet"):
                if lines[i].lower().startswith("vertex"):
                    p = lines[i].split()
                    verts.append((float(p[1]), float(p[2]), float(p[3])))
                i += 1
            if len(verts) != 3:
                raise SystemExit(f"malformed facet near line {i + 1}")
            tris.append((facenorm, verts))
        i += 1
    if not tris:
        raise SystemExit("STL ASCII parsed to zero triangles")
    return tris


def parse_stl(path):
    with open(path, "rb") as fh:
        head = fh.read(96)
    stripped = head.lstrip()
    if stripped[:5].lower() == b"solid" or head[:1] not in (b"\x00",):
        # ASCII: non-binary header and/or the 'solid' keyword. Binary STL
        # headers are almost always NUL-padded; a readable first byte means
        # ASCII in practice.
        if stripped[:5].lower() == b"solid":
            return _read_ascii_stl(path)
        # No 'solid' keyword but readable -> still attempt ASCII.
        return _read_ascii_stl(path)
    return _read_binary_stl(path)


# --------------------------------------------------------------------------
# Welding + normal smoothing
# --------------------------------------------------------------------------

EPS = 1e-6


def _key(p):
    return (round(p[0] / EPS), round(p[1] / EPS), round(p[2] / EPS))


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _len(v):
    return (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) ** 0.5


def weld_and_smooth(tris):
    """Deduplicate vertices and build area-weighted smooth normals.

    Returns (vertices, normals, faces) in OBJ 1-based index terms:
      vertices: list of (x,y,z)
      normals:  list of (x,y,z) unit
      faces:    list of (a,b,c) 1-based vertex indices, each == normal index
    """
    weld = {}
    vertices = []
    for _fn, v in tris:
        for p in v:
            k = _key(p)
            if k not in weld:
                weld[k] = len(vertices)
                vertices.append(p)

    # accumulate area-weighted normals per vertex
    acc = [[0.0, 0.0, 0.0] for _ in vertices]
    for fn, v in tris:
        # geometric normal via cross product (ignore the file's face normal;
        # it is zero or untrusted in many exporters)
        e1 = _sub(v[1], v[0])
        e2 = _sub(v[2], v[0])
        n = _cross(e1, e2)
        area_twice = _len(n)
        if area_twice < 1e-12:
            continue
        n = (n[0] / area_twice, n[1] / area_twice, n[2] / area_twice)
        w = area_twice * 0.5
        for p in v:
            idx = weld[_key(p)]
            acc[idx][0] += n[0] * w
            acc[idx][1] += n[1] * w
            acc[idx][2] += n[2] * w

    normals = []
    for a in acc:
        ln = _len(a)
        if ln < 1e-12:
            normals.append((0.0, 0.0, 1.0))
        else:
            normals.append((a[0] / ln, a[1] / ln, a[2] / ln))

    faces = []
    for _fn, v in tris:
        faces.append((weld[_key(v[0])] + 1,
                      weld[_key(v[1])] + 1,
                      weld[_key(v[2])] + 1))

    return vertices, normals, faces


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def write_obj(path, vertices, normals, faces):
    with open(path, "w") as fh:
        fh.write("# generated by stl_to_obj.py\n")
        for (x, y, z) in vertices:
            fh.write(f"v {x:g} {y:g} {z:g}\n")
        for (x, y, z) in normals:
            fh.write(f"vn {x:g} {y:g} {z:g}\n")
        for (a, b, c) in faces:
            fh.write(f"f {a}//{a} {b}//{b} {c}//{c}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="STL -> OBJ (welded + smooth normals, no Blender)")
    ap.add_argument("stl", help="input STL file (binary or ASCII)")
    ap.add_argument("-o", "--out", required=True, help="output OBJ path")
    args = ap.parse_args(argv)

    tris = parse_stl(args.stl)
    vertices, normals, faces = weld_and_smooth(tris)
    write_obj(args.out, vertices, normals, faces)

    print(f"STL triangles: {len(tris)}")
    print(f"unique vertices: {len(vertices)}")
    if len(vertices) >= 65535:
        print("WARNING: vertex count >= 65535 (llmesh u16 index ceiling). "
              "Decimate the source mesh before importing.")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
