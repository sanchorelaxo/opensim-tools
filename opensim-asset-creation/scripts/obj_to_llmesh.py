#!/usr/bin/env python3
"""Convert an OBJ mesh into an OpenSimulator ``llmesh`` asset (headless).

This is the first half of the headless mesh-import pipeline: model -> llmesh
asset blob.  The second half (llmesh -> OAR -> region) is ``build_mesh_oar.py``.

Usage:
    obj_to_llmesh.py model.obj -o model.llmesh
    obj_to_llmesh.py model.obj -o model.llmesh --name portal-cube --size 3.8

The ``--name`` (or its slug) seeds the deterministic mesh-asset UUID
(``uuid5(DNS, "<slug>-asset")``); ``build_mesh_oar.py`` derives the matching
UUID from the same name, so keep the two consistent.

The mesh is centered at the origin and its longest axis normalized to
``--size`` meters (default 3.8 ~ a 2x avatar) unless ``--no-scale`` is passed.
"""

import argparse
import sys

import llmesh


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="OBJ -> OpenSimulator llmesh mesh asset (headless)")
    ap.add_argument("obj", help="input OBJ file")
    ap.add_argument("-o", "--out", required=True, help="output .llmesh path")
    ap.add_argument("--name", default=None,
                    help="stable object name (slugged) that seeds the mesh "
                         "asset UUID; defaults to the OBJ filename stem")
    ap.add_argument("--size", type=float, default=llmesh.DEFAULT_TARGET_SIZE,
                    help="normalize longest axis to this many meters "
                         "(default %(default)s)")
    ap.add_argument("--no-scale", action="store_true",
                    help="preserve source units instead of normalizing size")
    args = ap.parse_args(argv)

    schema = llmesh.slug(args.name or args.obj.rsplit("/", 1)[-1].rsplit(".", 1)[0])
    mesh_uuid = llmesh.uuid_for(schema, "asset")

    blob, stats = llmesh.build_mesh_from_obj(
        args.obj, target_size=args.size, scale=not args.no_scale)

    with open(args.out, "wb") as fh:
        fh.write(blob)

    lo, hi = stats["bounds_lo"], stats["bounds_hi"]
    print(f"mesh asset UUID: {mesh_uuid}")
    print(f"verts={stats['vertices']}  tris={stats['triangles']}")
    print(f"bounds lo={tuple(round(v, 4) for v in lo)} "
          f"hi={tuple(round(v, 4) for v in hi)}")
    if stats["target_size"] is not None:
        print(f"normalized largest dim to {stats['target_size']} m")
    print(f"wrote {args.out} ({len(blob)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
