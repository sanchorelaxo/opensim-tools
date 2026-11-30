# OpenSim Server Changes for Headless Mesh Import

The headless import pipeline needs a handful of server-side settings. These are
the ONLY OpenSim changes made for this workflow (no OpenSim source `.cs` changes;
OpenSim 0.9.3.0 is used unpatched).

Re-apply them idempotently with:

```bash
scripts/setup_opensim.sh [path/to/opensimulator/bin]
```

(default path: `/home/rjodouin/opensimulator/bin`)

## 1. REST console (headless control)

The pipeline drives the server through the REST console, so OpenSim must be
launched with:

```
-console=rest
```

and `bin/OpenSim.ini` must expose the console port and credentials:

| Setting        | Location (OpenSim.ini) | Value / note                                  |
|----------------|------------------------|-----------------------------------------------|
| `PublicPort`   | `[Network]`            | `"9000"` (the REST console also listens here) |
| `ConsoleUser`  | console section        | REST console user (do NOT store in plaintext) |
| `ConsolePass`  | console section        | REST console password                         |

Credentials are read from `OPENSIM_CONSOLE_USER` / `OPENSIM_CONSOLE_PASS`
environment variables everywhere (scripts and `setup_opensim.sh`). The
`opensim-mcp/scripts/start-opensim.sh` launcher adds `-console=rest`.

## 2. WorldView module (headless screenshots)

`bin/config-include/Standalone.ini`, `[Modules]` section:

```ini
    WorldViewModule = "WorldViewModule"
```

enables server-side world snapshot for headless verification off the viewer.

## 3. Runtime deploy path (in-place asset edits)

The OAR REST `load` path is the normal route. When a mesh blob must be edited
in place (e.g. after a format fix), this sequence was used:

1. `UPDATE assets SET Data = readfile('<blob>') WHERE UUID = '<mesh-uuid>';`
   against `bin/Asset.db`.
2. Purge the Flotsam asset cache:  `rm -rf bin/assetcache/*`.
3. Graceful restart of OpenSim.

The Flotsam purge is mandatory after any in-place asset edit: the cache keeps
serving the old blob otherwise.
