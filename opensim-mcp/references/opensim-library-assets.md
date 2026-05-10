# OpenSimulator Built-in Library Assets

OpenSimulator ships with a default inventory library containing animations, gestures, body parts, and clothing that are available to all users without importing.

## Library Root Key

The hard-coded root key for OpenSimulator library folder is:
```
00000112-000f-0000-0000-000100bba000
```

This UUID can be used to directly reference library assets by name (e.g., `llStartAnimation("handshake")` works for library animations).

## Library Animations (confirmed working)

| Animation | Description |
|-----------|-------------|
| `handshake` | Standard handshake greeting |
| `tpose` | T-pose (default standing) |
| `tpose2` | Alternate T-pose |
| `windsorf_left` | Windsor gesture (left hand) |
| `autograph_right` | Autograph signing gesture |
| `bouncy_ball_*` | Various bouncing ball animations |
| `give_and_handshake` | Give-then-handshake combo |
| `place_marker` | Place object gesture |

## Library Gestures (confirmed in viewer)

| Gesture | Effect |
|---------|--------|
| `can we move along?` | Dialog prompt gesture |
| `clap` | Applause animation |
| `dance1` | Dance move 1 |
| `dance2` | Dance move 2 |
| `dance3` | Dance move 3 |
| `definitely YES` | Enthusiastic affirmative |
| `LOL` | Laughing animation |
| `me!` | Pointing at self |
| `no` | Head shake |
| `not sure` | Uncertain gesture |
| `raise hand` |举手 |
| `surprised` | Shock/open mouth |
| `take it outside` | Dismissive gesture |
| `Wave` | Standard wave |
| `whoohoo!` | Celebration |
| `wink!` | Wink emote |

## Library Body Parts

| Item | Type |
|------|------|
| Default Eyes | Appearance |
| Hair | Appearance |
| Shape | Appearance |
| Skin | Appearance |

## Library Clothing

| Item | Type |
|------|------|
| Pants | Clothing |
| Shirt | Clothing |

## Testing Library Animations In-World

To test if library animations work with a user's avatar:

1. Create a prim in-world
2. Add a script that requests `PERMISSION_TRIGGER_ANIMATION` then calls `llStartAnimation("handshake")`
3. If the avatar moves, the library animation system is working

Example test script:
```lsl
// anim-test-v2.lsl - Test library animation
integer gAnimPermGranted = FALSE;

default
{
    state_entry()
    {
        llOwnerSay("Requesting animation permission...");
        llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    }
    
    run_time_permissions(integer perm)
    {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            gAnimPermGranted = TRUE;
            llOwnerSay("Permission OK - Starting handshake...");
            llStartAnimation("handshake");
            llOwnerSay("Started: handshake");
            llSetTimerEvent(4.0);
        } else {
            llOwnerSay("Permission denied!");
        }
    }
    
    timer()
    {
        llStopAnimation("handshake");
        llStartAnimation("tpose");
        llSetTimerEvent(4.0);
    }
    
    touch_start(integer t)
    {
        if (!gAnimPermGranted) {
            llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
            return;
        }
        llStopAnimation("handshake");
        llStopAnimation("tpose");
        llOwnerSay("Starting wave...");
        llStartAnimation("wave");
    }
    
    on_rez(integer p) { llResetScript(); }
}
```

## Notes

- Library animations are referenced by **name only**, not by UUID
- The avatar must be logged in and have granted `PERMISSION_TRIGGER_ANIMATION`
- `llStopAnimation()` works for both library and custom animations
- `llGetAnimationList()` returns the currently playing animation names/UUIDs