# LSL Events & States Reference

## States

Every LSL script has one or more states. The default state is `default`.
Custom states are declared with `state statename;`.

```lsl
default { state_entry() { llSay(0, "I am in default"); } }
state mystate { state_entry() { llSay(0, "I am in mystate"); } }
```

### State Transitions
- `state new_state;` — immediately switch to new_state
- The `state_exit()` handler of the old state runs before leaving
- The `state_entry()` of the new state runs upon arrival

## Events

Events are the triggers that make scripts respond. Each event has specific parameters.

### Lifecycle Events

#### state_entry()
Called when entering a state. Use to initialize.

```lsl
default { state_entry() { llSay(0, "Starting up"); } }
```

#### state_exit()
Called when leaving a state. Use for cleanup.

```lsl
default { state_exit() { llSay(0, "Leaving default"); } }
```

#### on_rez(integer start_param)
Called when the object is rezzed (created, rezzed from inventory, or region crossing).
start_param = llRezObject param value, or 0 for normal rez.

```lsl
default { on_rez(integer param) { llSay(0, "Rezzed with param=" + (string)param); } }
```

#### changed(integer change)
Called when the object changes. Check change flags:
- CHANGED_INVENTORY (1) — inventory modified
- CHANGED_TEXTURE (2) — texture changed
- CHANGED_SHAPE (4) — shape modified
- CHANGED_COLOR (8) — color changed
- CHANGED_SIZE (16) — scale changed
- CHANGED_POSITION (32) — moved
- CHANGED_ROTATION (64) — rotated
- CHANGED_OWNER (256) — owner changed
- CHANGED_LINK (512) — link changed

```lsl
default { changed(integer change) { if (change & CHANGED_INVENTORY) llSay(0, "Inventory changed"); } }
```

### Touch Events

#### touch_start(integer total_number)
Called when avatar starts touching. total_number = total avatars touching.

```lsl
default { touch_start(integer total) { llSay(0, "Touched by " + (string)total); } }
```

#### touch(integer total_number)
Called continuously while being touched.

#### touch_end(integer total_number)
Called when avatar stops touching.

### Collision Events

#### collision_start(integer total_number)
#### collision(integer total_number)
#### collision_end(integer total_number)

```lsl
default { collision_start(integer total) { llApplyImpulse(<0,0,5>, FALSE); } }
```

### Land Collision (non-physical objects)

#### land_collision_start(vector pos)
#### land_collision(vector pos)
#### land_collision_end(vector pos)

### Sensor Events

#### sensor(integer total_number)
Called when llSensor/llSensorRepeat finds matches.

```lsl
default { 
    state_entry() { llSensorRepeat("", NULL_KEY, AGENT, 10.0, PI, 1.0); }
    sensor(integer total) { llSay(0, "Found " + (string)total); }
    no_sensor() { llSay(0, "Nothing nearby"); }
}
```

#### no_sensor()
Called when llSensor/llSensorRepeat finds nothing.

### Timer Event

#### timer()
Called when llSetTimerEvent(seconds) timer fires.

```lsl
default { 
    state_entry() { llSetTimerEvent(1.0); }
    timer() { llSay(0, "Tick"); }
}
```

### Listen Event

#### listen(integer channel, string name, key id, string message)
Called when a message matching the llListen filter arrives.

```lsl
integer handle;
default { 
    state_entry() { handle = llListen(0, "", NULL_KEY, "hello"); }
    listen(integer ch, string n, key i, string msg) { llSay(0, msg); }
}
```

### Permissions Events

#### run_time_permissions(integer perm)
Called when avatar grants/denies permission from llRequestPermissions.

```lsl
default { 
    state_entry() { llRequestPermissions(llGetOwner(), PERMISSION_TAKE_CONTROLS); }
    run_time_permissions(integer perm) {
        if (perm & PERMISSION_TAKE_CONTROLS) { llTakeControls(0, TRUE, 0); }
    }
}
```

### Control Events (after llTakeControls)

#### control(key id, integer level, integer edge)
- level = current control state
- edge = what changed since last call

Key flags: CONTROL_UP, CONTROL_DOWN, CONTROL_LEFT, CONTROL_RIGHT, CONTROL_FWD, CONTROL_BACK, CONTROL_ROT_LEFT, CONTROL_ROT_RIGHT

```lsl
default {
    state_entry() { llRequestPermissions(llGetOwner(), PERMISSION_TAKE_CONTROLS); }
    run_time_permissions(integer perm) { if (perm & PERMISSION_TAKE_CONTROLS) llTakeControls(0, TRUE, 0); }
    control(key id, integer lvl, integer edge) {
        if (lvl & CONTROL_FWD) llSay(0, "Forward!");
    }
}
```

### Attach/Detach Events

#### attach(key id)
Called when attached to avatar. id = avatar key or NULL_KEY if detached.

#### detach(key id)
Called when detached from avatar.

```lsl
default { attach(key id) { if (id != NULL_KEY) llSay(0, "Attached to " + llKey2Name(id)); } }
```

### HTTP/Dataserver Events

#### http_response(key request_id, integer status, list metadata, string body)

```lsl
default { 
    state_entry() { llHTTPRequest("http://example.com", [], ""); }
    http_response(key id, integer stat, list m, string body) { llSay(0, body); }
}
```

#### dataserver(key query_id, string data)
Called when llRequestAgentData/llRequestInventoryData returns.

```lsl
default { 
    state_entry() { llRequestAgentData(llGetOwner(), AGENT_DATA_NAME); }
    dataserver(key qid, string data) { llSay(0, data); }
}
```

### Link Message

#### link_message(integer sender, integer num, string str, key id)
Called when llMessageLinked sends to this object.

### Money Event

#### money(key who, integer amount)
Called when avatar pays this object (via llGiveMoney or Pay dialog).

### Moving/Target Events

#### at_target()
Called when object reaches llMoveToTarget target.

#### not_at_target()
Called when no longer at target (blocked).

#### at_rot_target() / not_at_rot_target()
Called for llRotTarget rotation targets.

## Constants Quick Ref

| Constant | Value |
|----------|-------|
| TRUE | 1 |
| FALSE | 0 |
| NULL_KEY | "" |
| ALL_SIDES | -1 |
| STATUS_PHYSICS | 1 |
| AGENT | 1 |
| ACTIVE | 2 |
| PASSIVE | 4 |
| SCRIPTED | 8 |
| CHANGED_INVENTORY | 1 |
| CHANGED_TEXTURE | 2 |
| CHANGED_SHAPE | 4 |
| CHANGED_COLOR | 8 |
| CHANGED_SIZE | 16 |
| CHANGED_OWNER | 256 |
| PERMISSION_TAKE_CONTROLS | 0x100 |
| PERMISSION_ATTACH | 0x10 |
| PERMISSION_DEBIT | 0x200 |
| PI | 3.14159 |
| TWO_PI | 6.28318 |
| DEG_TO_RAD | 0.01745 |
| RAD_TO_DEG | 57.29578 |