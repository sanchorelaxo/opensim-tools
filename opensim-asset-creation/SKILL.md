---
name: opensim-asset-creation
description: "OpenSimulator object creation workflow — console vs. LSL/OSSL for all ariadne4j asset types. Use when creating in-world objects, particle effects, animations, sounds, or inventory give scripts for OpenSim 0.9.3.0."
version: "1.0.0"
category: "gaming"
license: "MIT"
author: "User"
metadata:
  hermes:
    tags: [opensim, lsl, particles, animation, object-creation, ariadne4j]
    related_skills: [opensim-mcp, opensim-lsl-pitfalls]
---

# OpenSimulator Object Creation Workflow

Documents what's possible via OpenSim console vs. what requires in-world LSL/OSSL scripting.

## Console Commands

**Works:** `show version/uptime/users/regions/stats`, `terrain load/save/fill`, `save/load oar/iar`, `scripts start/stop/suspend/resume/show`, `config get/set/show`, `alert/kick user/teleport user`, `show object name/delete object name/backup/edit scale`, `get/set log level`.

**Does NOT work:** `create cylinder/box/sphere` ("Invalid command"), `load xml2` (silent success but no object added). Object creation requires LSL.

**Root cause:** OpenSim console has no object creation commands. `load xml2` deserializes but silently drops objects due to UUID collision handling in OpenSim 0.9.3.0.

## LSL/OSSL Script Approach (Required for Object Creation)

To create new objects:
1. Create a prim (rez in-world via viewer or use existing prim)
2. Add an LSL/OSSL script to that prim
3. The script uses `llRezObject()` to create new objects from inventory

See `references/lsl-scripts.md` for: basic llRezObject pattern, chat/sound trigger pattern, animation trigger pattern, LSL script template for object creation, script organization by prim (2-prim vs all-in-one), channel assignments, error fixes (ATTACHMENT_KEY, llAttachAvatarAssets → osForceAttachToAvatarFromInventory), RLV commands.

See `references/particle-system-ref.md` for: valid PSYS numeric constants, unsupported symbolic constants, particle color/scale format, working presets (fire, smoke, fountain, bubble, sparkle, heart), ANGLE_CONE visibility rule (use EXPLODE for attached prims).

See `references/console-test-script.py` for a Python script to test console commands via curl session.

See `references/mesh-import.md` for native mesh (llmesh) import of STL/OBJ models — binary LLSD format, signed-int16 normals, little-endian vertex blobs, the u16 vertex-index limit (decimate before encode), the Blender STL->OBJ step (reset the scene first), ~2x-avatar scale convention, upside-down-orientation gotcha, IAR object-asset format, and the Flotsam cache purge/restart rule. Generic tools live in `scripts/` (`obj_to_llmesh.py`, `build_mesh_oar.py`, `build_mesh_iar.py`, `load_oar.py`, `opensim_console.py`, `llmesh.py`). See `references/opensim-server-config.md` for the OpenSim-side settings (`-console=rest`, REST port, WorldView module).

## Ariadne4j Types

| Type | Console | LSL Required |
|------|---------|--------------|
| Animations, particle systems, sounds, chat triggers | No | Yes (`llStartAnimation()`, `llParticleSystem()`, `llPlaySound()`, `llListen()`) |
| Terrain, scripts | Yes (`terrain`, `scripts show/start/stop`) | No |
| Land | Yes (`land show/clear`) | No |
| All prim/mesh creation | No | Yes (`llRezObject()`) |

## In-World Script Library (`scripts/`)

| Script | Lines | Channel | Status |
|--------|-------|---------|--------|
| `master-controller.lsl` | 800+ | 990 | **PRIMARY** — unified v2 combines rez+anim+sound+give+media+HTTP |
| `remote-test-controller.lsl` | 310 | HTTP | Receives HTTP POST commands via osRequestURL() |
| `rezzer-v3-fixed.lsl` | 273 | 999 | Works (verified) |
| `trigger-v2.lsl` | 345 | 998 | Fixed |
| `particle-v1.lsl` | 657 | 997 | Fixed — 18 presets |
| `give-v1.lsl` | 396 | 996 | Fixed |
| `media-v1.lsl` | 486 | 994 | Fixed |

**Recommended:** Use `master-controller.lsl` alone — it integrates ALL functionality on channel 990 with no touch-event conflicts.

### master-controller.lsl v2 Commands (channel 990)

```
!rez <name>       - Rez object from inventory
!anim <name>      - Play animation from inventory
!stopanim         - Stop current animation
!sound <name>     - Play sound from inventory
!give <item>      - Give item to self / !giveall
!audio/image/video - Set audio/texture/media URL
!preset <name>     - Apply particle preset
!partoff          - Disable particles
!menu/status/help - Dialog menu and status
```

### HTTP Remote Trigger (grid-only, not standalone)

```bash
curl -X POST <http-url> -d 'cmd=anim&arg=handshake'
curl -X POST <http-url> -d 'cmd=particle&arg=fire'
curl -X POST <http-url> -d 'cmd=status'
```

**URL changes on every script reset** — pass the current URL on the command line.

**llRequestURL() denied in standalone mode:** Add `ExternalHostNameForLSL = "127.0.0.1"` to `[Network]` section in `OpenSim.ini`. Also add `127.0.0.1:9000` to `OutboundDisallowForUserScriptsExcept`.

Chat-only fallback always works (channel 990): `!anim <name>`, `!stopanim`, `!status`.

## IAR Builder Tools (`scripts/`)

| Script | Purpose |
|--------|---------|
| `iar_builder.py` | Create + import IAR files from asset directories |
| `bvh_to_anim.py` | Single BVH to .anim conversion |
| `batch_bvh_to_anim.py` | Batch BVH directory conversion |

BVH rotation mapping has NOT been validated against actual SL skeleton. For production animations, use viewer upload.

## Mesh Import Tools (`scripts/`)

| Script | Purpose |
|--------|---------|
| `obj_to_llmesh.py` | OBJ/STL -> native `llmesh` mesh asset (3.8 m default scale) |
| `build_mesh_oar.py` | mesh asset -> single-object OAR (clones a template object) |
| `build_mesh_iar.py` | mesh asset -> single-object IAR (clones a template object) |
| `load_oar.py` | load + verify an OAR via the REST console |
| `opensim_console.py` | shared REST-console client (env-var creds) |
| `llmesh.py` | binary-LLSD / mesh serialization library |
| `setup_opensim.sh` | idempotently apply the OpenSim server config changes |
| `test_mesh_import.py` | hermetic test suite for the above |

Same `--name` to both `obj_to_llmesh.py` and `build_mesh_oar.py`/`build_mesh_iar.py`
so the derived mesh UUID matches.

## OpenSim Version Info

- OpenSim: **0.9.3.0 Nessie Release** (SIM-0.3/0.8)
- Console: REST on port 9000; user/pass via `OPENSIM_CONSOLE_USER` / `OPENSIM_CONSOLE_PASS` env vars (see `references/opensim-server-config.md`)
- Script Engine: YEngine (LSL + OSSL)
- Physics: BulletSim v1.0, 2.84

## Common Pitfalls

1. **`load xml2` silently fails** — console cannot create objects. Use `llRezObject()` in a rezzer script instead.
2. **PSYS symbolic constants don't exist** — use raw integers only (2=EXPLODE, 4=ANGLE_CONE, 256=EMISSIVE). See `references/particle-system-ref.md`.
3. **ANGLE_CONE invisible on attached prims** — always use EXPLODE (pattern 2) for attached prims.
4. **`break`/`llClamp`/`llStringTrim` don't exist** — exit loops with `i = count;`, clamp manually, skip trim.
5. **`llAttachAvatarAssets()` doesn't exist** — use `osForceAttachToAvatarFromInventory(itemName, attachmentPoint)`.
6. **opensim.sh CRLF** — `sed -i 's/\r$//'` before running.

## Verification

- [ ] OpenSim console responds to `show version`
- [ ] LSL script compiles without "undefined constant" errors
- [ ] Particle presets visible on attached prims (use EXPLODE pattern)
- [ ] `!anim handshake` triggers library animation
- [ ] `!preset fire` shows fire effect
- [ ] `master-controller.lsl` responds on channel 990