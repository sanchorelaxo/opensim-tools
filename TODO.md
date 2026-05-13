# TODO

Known issues and planned improvements for the opensim-tools project.

## Scripts

### master-controller.lsl

- [x] **Animation permission race** (2026-05-12): `playAnim()`/`playAnimHTTP()` now queue action via `gPendingQueue` and defer `llStartAnimation()` to `processPendingQueue()` called from `run_time_permissions`. `playGestureHTTP()` adopts same queue pattern.
- [x] **Gesture handler** (2026-05-12): `playGestureHTTP()` now requests `PERMISSION_TRIGGER_ANIMATION` and queues gesture start via `processPendingQueue()` after permission grant.
- [ ] **Texture command reconsideration**: `llSetTexture(ALL_SIDES)` only affects the HUD prim itself. If the intent is to texture rezzed objects, implement a linked-message protocol or `llSetLinkTexture` targeting rezzed children.
- [ ] **Inventory auto-population**: The prim's inventory needs to actually contain matching items (animations, gestures, clothing, body parts) for HTTP commands to work. Consider an IAR-based setup script.
- [ ] **Clothing attachment point**: Currently hardcoded to `ATTACHMENT_KEY = 7` (HUD_BACK). Body clothing should use body attachment points (CHEST=1, etc.). May need per-item or per-category attachment point mapping.
- [ ] **`wear`/`bodypart` use `osForceAttachToAvatarFromInventory`** — verify this works in YEngine. Fallback to `osForceAttachToAvatarFromInventory()` with per-item attachment point if needed.
- [x] **Error handling** (2026-05-12): HTTP action functions now return status strings (`"OK: ..."` or `"ERR: ..."`). `playAnimHTTP`, `playGestureHTTP`, `setTextureHTTP`, `wearClothingHTTP`, `wearBodyPartHTTP`, `applyParticlePreset` all return proper error messages.
- [x] **Missing particle presets** (2026-05-12): Added 6 new presets — star, cloud, rain, snow, leaf, dust. Total: 13 presets. Updated `showParticleMenu` to 2-page paginated dialog. Fixed `handleAudioSubMenu` to also process particle preset names and pagination buttons. Updated `remote-http-test.py` PARTICLES list.

### remote-http-test.py

- [x] Add `--list` flag (2026-05-12): `python3 remote-http-test.py --list [url]` sends "list" command and displays inventory, then exits.
- [ ] Support dynamic URL discovery (query running scripts for their HTTP URLs)
- [ ] Add retry logic for transient failures
- [ ] Output OpenSim log grep results inline for correlation

### BVH Tools

- [ ] `bvh_to_anim.py` — verify output format compatibility with OpenSim 0.9.3+
- [ ] `batch_bvh_to_anim.py` — add progress bar and skip-existing option

### IAR Builder

- [ ] Support for attachment points in IAR metadata
- [ ] Validate IAR before import
- [ ] Add `--dry-run` flag

## Documentation

- [ ] Write asset structure: where OpenSim stores `.db`, `.iar`, `.oar` files on Linux
- [ ] Document BVH-converted animation workflow (mocap data → in-world animations)
- [ ] Attachment point reference table with OpenSim-specific values
- [ ] Troubleshooting guide: common OpenSim start failures, port conflicts, permissions

## Testing

- [ ] Unit tests for `findInInventory()` with various name-matching edge cases
- [ ] Integration test: HTTP → inventory lookup → attach sequence
- [ ] Verify all 13 particle presets render correctly in YEngine

## OpenSim MCP

- [ ] Investigate why `show object name` returns "not found" for recently-rezzed objects (timing?)
- [ ] Add `show threads` to status dashboard for script engine diagnostics
- [ ] REST bridge session timeout handling (sessions expire after idle period)
