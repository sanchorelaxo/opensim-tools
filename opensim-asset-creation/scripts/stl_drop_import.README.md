# STL drop-import (drag-and-drop -> OpenSim)

Drop an `.stl` onto a window; it converts and imports into the running
OpenSim region, into the user's **inventory (IAR)** or **in-world (OAR)**.

## Requirements

- Python 3 with `tkinter` + `tkinterdnd2` for the drop window.
  ```bash
  python3 -m venv ~/.hermes/cache/scratch/stl-venv
  ~/.hermes/cache/scratch/stl-venv/bin/pip install tkinterdnd2
  ```
- A running OpenSim standalone with the REST console up on 9000.
- The snapshot template `ariadne-snapshot.oar` containing a cloneable
  SculptType=5 prim ("Ariadne Controller").

## Credentials (environment only, never in source)

| Variable | Used by | Notes |
|---|---|---|
| `OPENSIM_CONSOLE_USER` | REST console | console login |
| `OPENSIM_CONSOLE_PASS` | REST console | console password |
| `OPENSIM_CONSOLE_URL` | REST console | default `http://127.0.0.1:9000` |
| `OPENSIM_AVATAR_FIRST` | IAR only | avatar first name |
| `OPENSIM_AVATAR_LAST` | IAR only | avatar last name |
| `OPENSIM_AVATAR_PASS` | IAR only | avatar password (not console) |
| `OPENSIM_AVATAR_INV_PATH` | IAR only | default `Objects` |
| `OPENSIM_REGION` | region check | expected running region name |

## Run

```bash
~/.../stl-venv/bin/python stl_drop_import.py
```

Drop a `.stl`, choose INVENTORY or WORLD, and the import runs. The shim
refuses to import if the live region (read from `show region`) does not match
`--region` (default `OPENSIM_REGION` or "Ariadne Test Region").

Headless / scripting (no GUI, no prompt):

```bash
python3 stl_drop_import.py part.stl --dest OAR   # world
python3 stl_drop_import.py part.stl --dest IAR   # inventory
```

## Pipeline

```
stl_to_obj.py  (STL -> welded OBJ + smooth normals, pure python)
obj_to_llmesh.py  (OBJ -> binary .llmesh asset)
build_mesh_oar.py | build_mesh_iar.py  (clone template prim)
load_oar.py  -->  load oar --merge <path>      (world)
opensim_console.py  -->  load iar -m ...       (inventory)
```
