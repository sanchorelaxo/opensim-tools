# Import paths by source type

Use this table when someone asks "can I import X" or when a model arrives in a format the
viewer filter table does not list. The middle column is what actually happens, not what the
file extension suggests.

| Source | Path | What actually happens |
|---|---|---|
| `.dae` (Collada 1.4/1.5) | Viewer: Build > Upload > Model | Viewer parses the DAE, converts to the SL mesh asset, simulator stores it. The only real model import. |
| `.dae` with sidecar PNG/JPG/TGA | Viewer upload dialog | Texture is a separate asset; the mesh only carries face indices and UVs. |
| `.obj`, `.stl`, `.fbx`, `.gltf`, `.glb`, `.ply`, `.blend` | Convert to `.dae` first | Nothing on the server reads these. Convert in Blender (Collada 1.4 export) or assimp, then upload the DAE. |
| `.xml`, `.prim`, `.scene` | Console `load xml2` | Prim scene data, not geometry. Broken on 0.9.3.0: objects are silently dropped. |
| `.oar` | Console `load oar` | Whole region archive. Carries already-uploaded mesh assets, does not parse a model file. |
| `.iar` | Console `load iar` or `iar_builder.py import` | Inventory archive. `object` items are XML scene data; `.obj` is accepted by the builder but is not a mesh. |
| prims / scripted objects | In-world LSL `llRezObject()` from a rezzer prim | The console has no create command; XML2 load is not a substitute. |

## Verifying the filter table

```bash
VIEWER=/opt/firestorm-install
strings -a "$VIEWER/bin/do-not-directly-run-firestorm-bin" | grep -E '^\*\.' | sort -u
```

Model filter, texture filter and export filter entries all appear in that list, so match the
entry against the feature you are talking about. `*.slm` and `.slm` are the viewer's cached LOD
files, never a source format.

## LOD and physics naming

`app_settings/settings.xml` holds the suffixes the uploader looks for:

- `_LOD0` high, `_LOD1` medium, `_LOD2` low, `_LOD3` lowest
- `_PHYS` physics hull
- `_LOW`, `_MED` alternates for older naming

A model whose name does not match one of these gets generated LODs from the high-LOD mesh, which
is why a 40k-triangle model can look fine and still cost more than expected.

## Checking the server side

```bash
ss -ltnp | grep -E ':9000|:9001'          # console and region ports
pgrep -af OpenSim.dll                      # one simulator process only
```

Region identity lives in `~/opensimulator/bin/Regions/Regions.ini`: `InternalPort`,
`ExternalHostName`, `ResolveAddress`. A viewer login against `127.0.0.1` needs `ResolveAddress`
behavior and an external host that match what the client will dial.
