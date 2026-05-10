# TODO

Known issues and planned improvements for the opensim-tools project.

## Scripts

### master-controller.lsl

- [ ] **Animation permission race**: `playAnimHTTP()` calls `llRequestPermissions()` then immediately tries `llStartAnimation()` without waiting for the `run_time_permissions` event. Needs a pending-animation queue pattern.
- [ ] **Gesture handler**: `playGestureHTTP()` fires `llStartAnimation()` without permission checks. Gestures should trigger via `llStartAnimation` only after the permission grant event fires.
- [ ] **Texture command reconsideration**: `llSetTexture(ALL_SIDES)` only affects the HUD prim itself. If the intent is to texture rezzed objects, implement a linked-message protocol or `llSetLinkTexture` targeting rezzed children.
- [ ] **Inventory auto-population**: The prim's inventory needs to actually contain matching items (animations, gestures, clothing, body parts) for HTTP commands to work. Consider an IAR-based setup script.
- [ ] **Clothing attachment point**: Currently hardcoded to `ATTACHMENT_KEY = 7` (HUD_BACK). Body clothing should use body attachment points (CHEST=1, etc.). May need per-item or per-category attachment point mapping.
- [ ] **`wear`/`bodypart` use `osForceAttachToAvatarFromInventory`** — verify this works in YEngine. Fallback to `osForceAttachToAvatarFromInventory()` with per-item attachment point if needed.
- [ ] **Error handling**: Most commands return "OK" even when items aren't found. Distinguish between "command accepted" and "action succeeded" responses.

### remote-http-test.py

- [ ] Add `--list` flag to query available inventory from the script before running tests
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
