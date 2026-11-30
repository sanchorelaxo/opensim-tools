# LSL Script Patterns and Templates

## Basic llRezObject Pattern (Object Creation)

```lsl
default {
    state_entry() {
        // Rez a cylinder at the script's location
        vector pos = llGetPos();
        rotation rot = llGetRot();
        llRezObject("MyObject", pos, <0,0,0>, rot, 0);
    }
    
    on_rez(integer param) {
        // Configure the rezzed object
        llSetScale(<0.5, 0.5, 5.0>);  // 5m tall
        llSetColor(<0.55, 0.27, 0.07>, ALL_SIDES);  // brown
    }
}
```

### llRezObject Parameters

```
llRezObject(string inventory, vector position, vector velocity, rotation rot, integer param)
```

| Param | Description |
|-------|-------------|
| `inventory` | Name of object in the rezzer's inventory |
| `position` | World position to rez at |
| `velocity` | Initial velocity of rezzed object |
| `rot` | Initial rotation |
| `param` | On_rez event parameter, often used for inventory flags |

## Chat/Sound Trigger Pattern

```lsl
integer listen_handle;

default {
    state_entry() {
        // Listen on public chat (channel 0), from anyone, with 10m range
        listen_handle = llListen(0, "", NULL_KEY, "");
    }
    
    listen(integer channel, string name, key id, string message) {
        // React to message
        if (message == "fire") {
            llParticleSystem(...);  // Start fire effect
        } else if (message == "stop") {
            llParticleSystem([]);   // Stop particles
        }
    }
    
    on_rez(integer param) {
        llResetScript();
    }
    
    changed(integer change) {
        if (change & CHANGED_INVENTORY) {
            llResetScript();
        }
    }
}
```

## Animation Trigger Pattern

```lsl
default {
    state_entry() {
        // Request permissions when attached or rezzed
        llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    }
    
    run_time_permissions(integer perm) {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            llStartAnimation("my_animation");
        }
    }
    
    touch_start(integer num_detected) {
        if (llGetPermissions() & PERMISSION_TRIGGER_ANIMATION) {
            llStartAnimation("my_animation");
        }
    }
}
```

## LSL Script Template for Object Creation

```lsl
// opensim-create-prim.lsl
// Rez a configurable prim from inventory

string PRIM_NAME = "TemplatePrim";
vector PRIM_COLOR = <0.55, 0.27, 0.07>;  // brown
vector PRIM_SCALE = <0.5, 0.5, 2.0>;      // 2m tall cylinder

default {
    state_entry() {
        llOwnerSay("Object creation ready. Touch to rez.");
    }
    
    touch_start(integer num_detected) {
        // Rez object from inventory
        vector pos = llGetPos() + <0, 0, 1>;  // 1m above current position
        llRezObject(PRIM_NAME, pos, <0,0,0>, ZERO_ROTATION, 0);
    }
    
    on_rez(integer param) {
        // Configure the rezzed object
        llSetScale(PRIM_SCALE);
        llSetColor(PRIM_COLOR, ALL_SIDES);
    }
}
```

## Script Organization by Prim

### Recommended: 2 Prims (Clean Separation)

**Prim 1: "Controller"** — handle control scripts only
```
Scripts: master-controller.lsl
         trigger-v2.lsl (animations/sounds)
         give-v1.lsl (give items)
         particle-v1.lsl (particle effects)
         media-v1.lsl (media URLs)
```

**Prim 2: "Rezzer"** — object rezzing only
```
Scripts: rezzer-v3-fixed.lsl
Assets:  template objects inside this prim
```

### All-In-One Prim (Chat-Only Scripts)

If you want ALL scripts in ONE prim, use `master-controller.lsl` only. It combines all functionality via chat commands — no touch events, so no conflicts.

**Do NOT mix touch-based scripts in the same prim.** Each touch event fires all scripts simultaneously, causing menu confusion.

### Scripts to Skip

| Script | Reason |
|--------|--------|
| `trigger-v1.lsl` | Replaced by v2 |
| `rlv-v1.lsl` | Incomplete |
| `anim-test-v2.lsl` | One-time test |
| `test-animation.lsl` | One-time test |

## Error: "undefined constant/function/variable ATTACHMENT_KEY"

**Symptom**: `(707,25) Error: undefined constant/function/variable ATTACHMENT_KEY` — same on line 723

**Root cause**: Two bugs in `master-controller.lsl`:
1. `ATTACHMENT_KEY` was never declared as a global
2. `llAttachAvatarAssets()` does not exist in LSL or OSSL — it was invented code

**Confirmed fix** (2026-05-09): Added `integer ATTACHMENT_KEY = 7;` global, replaced both calls with `osForceAttachToAvatarFromInventory(found, ATTACHMENT_KEY)`.

```lsl
// WRONG (non-existent function, args also reversed):
llAttachAvatarAssets(ATTACHMENT_KEY, found);

// CORRECT — item name FIRST, attachment point SECOND:
osForceAttachToAvatarFromInventory(found, ATTACHMENT_KEY);
```

**Rule**: OpenSim has no `llAttachAvatarAssets`. Always use `osForceAttachToAvatarFromInventory(string itemName, integer attachmentPoint)`. The item name goes first.

## RLV Commands (via Console + In-World)

### Console RLV Commands

```bash
# Set RLV restriction
set rlv commandname [TRUE|FALSE|value]

# Common RLV restrictions
set rlv sit=+AriadneTestRegion     # Allow sitting
set rlv stand=+AriadneTestRegion   # Allow standing
set rlv showworldmap=+y            # Allow world map
set rlv showminimap=+y             # Allow minimap
```

### In-World RLV (OSSL)

```lsl
osForceSitTarget(key avatar, vector position, rotation rot)
osSetRot(target, rotation)
osTeleportOwner(region_name, x, y, z)
```