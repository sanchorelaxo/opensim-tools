# Mesh Asset (llmesh) Import — Binary Format & Hard-Won Lessons

How to import arbitrary 3D models (STL/OBJ) into OpenSimulator **headlessly** as
native `llmesh` mesh assets, and the format details that cost real debugging
time when wrong. The reusable pipeline lives in
`opensim-asset-creation/scripts/` (`llmesh.py`, `obj_to_llmesh.py`,
`build_mesh_oar.py`, `opensim_console.py`, `load_oar.py`, `setup_opensim.sh`).

## The headless pipeline

```
source.stl / .obj
  -> 0. Blender pre-step (reset scene, import STL, export OBJ)      [see below]
  -> obj_to_llmesh.py  (parse, weld verts, encode binary-LLSD + zlib   -> .llmesh)
  -> build_mesh_oar.py (clone a SceneObjectGroup XML template          -> .oar)
  -> build_mesh_iar.py (clone template, wrap in RootPart               -> .iar)
  -> load_oar.py       (REST console `load oar --merge`)  -- or direct Asset.db blob replacement
  -> verify: `show object name <obj>`, maptile / WorldView screenshot
```

All tools are parameterized (no portal-cube hardcoding). The object's
display name is the single identity seed: both `obj_to_llmesh.py --name` and
`build_mesh_oar.py --name` derive the same mesh UUID from `uuid5(DNS, "<slug>-asset")`,
so pass the **same name to both**.

### Tool usage

```bash
# 1. model -> mesh asset (3.8 m by default; deterministic UUID on --name)
python3 obj_to_llmesh.py model.obj -o model.llmesh --name "My Object"

# 2. mesh asset -> single-object OAR (clone an existing region object)
python3 build_mesh_oar.py \
    --template-oar /path/to/snapshot.oar \
    --template "Ariadne Controller" \
    --llmesh model.llmesh \
    --name "My Object" \
    --position 97 121 27.5 \
    --out model.oar

# 3. load + verify (REST console; creds from OPENSIM_CONSOLE_USER / _PASS)
python3 load_oar.py model.oar --verify "My Object" --url http://127.0.0.1:9000

# OR — land it in the avatar's inventory instead of the region (IAR):
python3 build_mesh_iar.py \
    --template-oar /path/to/snapshot.oar \
    --template "Ariadne Controller" \
    --llmesh model.llmesh \
    --name "SpiralCup" \
    --description "..." \
    --out model.iar
# then via the REST console:
#   load iar <first> <last> /Objects <avatar password> <path>.iar
# <password> is the AVATAR's login password, supplied via the
# OPENSIM_AVATAR_PASS environment variable (see stl_drop_import.py), NOT the
# console ConsolePass.
```

`opensim_console.py` is the shared REST-console client (basic auth over
`OPENSIM_CONSOLE_URL`/`OPENSIM_CONSOLE_USER`/`OPENSIM_CONSOLE_PASS`).
`setup_opensim.sh` applies the required server config (see
`references/opensim-server-config.md`). Tests: `python3 test_mesh_import.py`.

## Step 0 — Blender pre-step and the u16 vertex limit

Three rules before the model ever reaches `obj_to_llmesh.py`:

### Reset the Blender scene before every STL-to-OBJ conversion

Blender keeps its previous session's objects alive. If you import a new STL
without clearing the scene, the OLD geometry silently rides along and merges
into the export. Before every conversion: delete all objects (or start from a
clean `.blend`), then `File > Import > STL`, then `File > Export > OBJ`.
A corrupted merge is not obvious from a quick look — the extra geometry is
co-located at the origin.

### Decimate before encode — u16 index limit

llmesh `TriangleList`/`Position` indices are **u16 (max 65,535) per submesh**.
A dense STL (a real 49,562-vertex model) overflows that bound and the encoder
raises:

```
struct.error: 'H' format requires 0 <= number <= 65535
```

This panic is silent-slow — the command appears to hang rather than fail fast.
Decimate in Blender (Modifier > Decimate) to a few thousand vertices. The
SpiralCup source went 49,562 -> 5,993 verts (11,999 tris) and encoded cleanly.
Splitting into multiple submeshes also works, but decimation is the simpler
fix for a single-part object.

## Binary LLSD mesh format — ground truth

The mesh asset is a **binary LLSD container**: a six-entry header map of block
offsets/sizes, followed by zlib-compressed LOD blocks.

There are **two different endiannesses**, and this is where the old reference
was wrong:

- **Container header** — map counts, key lengths, `offset`/`size` integers:
  **big-endian** uint32. `k` key tag = `0x6B`, `i` int tag = `0x69`, map = `0x7B`.
- **Vertex blob payloads** — the *decompressed* LOD data (`Position`, `Normal`,
  `TexCoord0`, `TriangleList`): **little-endian**.

A known-good mesh renders with little-endian vertex blobs; byte-swapping the
triangle indices yields out-of-range values. The container is big-endian; the
geometry *inside* it is not.

```
top-level (header):
{  count = 6
   k "high_lod"       -> { k offset -> i N ; k size -> i N }
   k "medium_lod"     -> ...
   k "low_lod"        -> ...
   k "lowest_lod"     -> ...
   k "physics_mesh"   -> ...
   k "physics_convex" -> ...   (bare map, NOT an array)
}

decompressed high/medium/low/lowest/physics_mesh block:
[  count = submeshes
   { k "Position"       -> b  uint16 LE x (3 * numVerts)
     k "Normal"         -> b  int16  LE x (3 * numVerts)   <-- SIGNED
     k "TexCoord0"      -> b  uint16 LE x (2 * numVerts)
     k "TriangleList"   -> b  uint16 LE x (3 * numTris)
     k "PositionDomain" -> [ min_x min_y min_z ] [ max_x max_y max_z ]
   }
]
```

## The two bugs that make a mesh invisible

### 1. Normals are SIGNED int16, not unsigned uint16

`Position` and `TriangleList` are **unsigned** uint16. `Normal` is **signed**
int16, encoded `round(clamp(n, -1, 1) * 32767)`, dequantized `(int16)/32767.0`.

Encoding normals as unsigned uint16 over `[-1,1]` makes the viewer's render
decoder misread every normal. Symptom: the object has **fully working physics
but does not render** — no mesh in Singularity, WorldView, or the maptile.

Why physics survives: physics and render are **two different decoders**.

- Physics: `OpenSim/Region/PhysicsModules/Meshing/Meshmerizer/Meshmerizer.cs`,
  `AddSubMesh()` reads only `Position` and `TriangleList` — it **ignores
  `Normal`** entirely.
- Render: `OpenMetaverse.Rendering.Meshmerizer.dll` reads `Normal`.

So "physical but invisible" is the signature of a normals bug, not a geometry
or winding bug.

### 2. Vertex blobs are little-endian

See the format section above. The container header is big-endian; the vertex
data inside the LOD blocks is little-endian. (Confirm endianness empirically
against a known-good asset — Batman sculpt in the region — rather than trusting
a format note.)

## IAR object-asset format (inventory import)

An IAR is a container of an **object** asset plus a **mesh** asset, with the
object wrapped as a rezzable inventory item. The format differs from OAR in
three places that bit hard:

1. **Control file is `archive.xml`**, not a manifest:
   `<archive major_version="0" minor_version="3"><assets_included>True</assets_included></archive>`.
2. **The item is an Object, not an `InventoryType.Mesh`.** Item XML is
   `<InventoryItem>` with `InvType=6`, `AssetType=6` (Object), `AssetID` = the
   **object** asset UUID. The `<SceneObjectGroup>` object asset carries the mesh
   via `<SculptType>5</SculptType>` +
   `<SculptTexture><UUID>...mesh-uuid...</UUID></SculptTexture>`. Invariant:
   item `AssetID` == object asset UUID; object `SculptTexture` == mesh asset UUID.
3. **The object asset must be in *original* xml format, NOT the OAR xml2 format.**
   The OAR `objects/*` member has `<SceneObjectPart>` directly under
   `<SceneObjectGroup>` with a self-closing `<OtherParts />`.
   `FromOriginalXmlFormat` does `ReadToFollowing("RootPart")` first — without a
   `<RootPart>` wrapper the parser runs to EOF and logs
   `'None' is an invalid XmlNodeType`, aborting the asset (items still load, so
   you see `Loaded 1 assets with 1 failures`). Wrap the root part in
   `<RootPart>...</RootPart>` and turn `<OtherParts />` into the empty pair
   `<OtherParts></OtherParts>`.

Also: normalize the cloned `<Scale>` to `1/1/1` (the donor prim's scale would
multiply the already-normalized mesh) and zero `<GroupPosition>` (inventory items
are rezzed fresh). Tar member order is enforced: `archive.xml`, then all
`inventory/*`, then all `assets/*`. Object item filename is
`<Name>__<uuid>.xml` (double underscore); the asset files are
`assets/<uuid>_mesh.llmesh` (AssetType.Mesh=49) and `assets/<uuid>_object.xml`
(AssetType.Object=6), typed by extension, not by chasing item AssetIDs.

Verify in the DBs, not just the console line:

```bash
sqlite3 ~/opensimulator/bin/Asset.db \
  "SELECT UUID, Name, Type, length(Data) FROM assets WHERE UUID='<mesh-uuid>';"
#  Type 49 with the llmesh byte length; object asset is Type 6.
sqlite3 ~/opensimulator/bin/inventory.db \
  "SELECT inventoryName, assetType, invType, assetID FROM inventoryitems WHERE avatarID='<avatar-uuid>';"
#  assetType=6, invType=6, assetID = object asset UUID.
```

(Asset.db columns are `UUID`/`Type`, not `id`.)

## Scale convention (standing rule)

**Imported objects should be about twice the size of a typical avatar**
(~3.8 m largest dimension; default avatar is ~1.9 m). Source models carry
arbitrary units, so normalize on import: scale **uniformly** so the longest
axis == ~3.8 m, center at the origin, and leave the prim `Scale` at `1.0`.

Bake the target size into the mesh geometry once (the `--size 3.8` default in
`obj_to_llmesh.py`). Do **not** emit a 1.0 m unit cube and multiply by
prim scale — that makes the size a property of how the object happens to be
rezzed, and revisiting it later silently re-breaks the rule.

## Imported meshes can render upside down

The upside-down bug is the **object asset's `<RotationOffset>`**, not the mesh.
The llmesh encoder is orientation-preserving: `parse_obj` reads x/y/z verbatim and
`normalize_scale` only centers + uniformly scales (no axis swap, no Z-flip). The
flip comes from the donor prim's `<RotationOffset>` quaternion being copied
verbatim when cloning — a tilted template (e.g. "Ariadne Controller" at ~180°)
bakes that tilt into every clone.

Fix it by zeroing the rotation to identity in the **object** asset (`Type=6`), do
NOT touch the mesh asset (`Type=49`):

```xml
<RotationOffset><X>0</X><Y>0</Y><Z>0</Z><W>1</W></RotationOffset>
```

Both `build_mesh_iar.py` and `build_mesh_oar.py` now substitute identity rotation
automatically after cloning. To fix an existing object in place, UPDATE the object
asset blob in `Asset.db`, delete any orphan "take-back" duplicate `inventoryitems`
rows (flags `2097152` mark an in-world rez→take-back copy) and their `Type=6`
object assets, purge the Flotsam cache, and restart.

Verify orientation with a LOW side-angle WorldView shot, not top-down: a 180°
flip still shows a perfect circle from directly above. The SpiralCup imported
upside down the first time for exactly this reason.

## No texture => black

A raw mesh asset carries geometry only — the llmesh payload has no color or
UV-mapped material. An untextured imported mesh renders **black** (not white,
not plywood). Expected; apply a texture separately (`llSetTexture`, viewer
face editor, or a material) if a lit look is wanted.

## Flotsam cache staleness

Replacing a mesh blob directly in `Asset.db`
(`UPDATE assets SET Data = readfile(...) WHERE UUID = ...`) is not enough:
viewers keep getting the OLD asset from the Flotsam asset cache. Fix:

```
rm -rf ~/opensimulator/bin/assetcache/*   # then restart OpenSim
```

Purge + restart after **any** in-place asset edit (mesh or otherwise), not just
meshes.

## Verification checklist

- [ ] `show object name <obj>` lists the object in-world
- [ ] maptile / WorldView screenshot shows the mesh (not just terrain + prims)
- [ ] no "All mesh triangles degenerate" / BulletSim warnings in `OpenSim.log`
- [ ] object largest dimension ~3.8 m at prim scale 1.0
- [ ] self-decode check: all normals unit-length, winding matches normals
