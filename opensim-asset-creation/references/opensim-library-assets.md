# OpenSim Library Assets Reference

Extracted from viewer screenshots of OpenSim 0.9.3.0 built-in library inventory.

## Library Root Folder Key

Reported root key: `00000112-000f-0000-0000-000100bba000`

**Not yet verified** — tested via `anim-test-v2.lsl` with `llStartAnimation("handshake")` to confirm library animation availability.

## Library Animations

| Animation | Description |
|-----------|-------------|
| `handshake` | Standard handshake |
| `tpose` | Default T-pose |
| `tpose2` | Alternate T-pose |
| `windsorf_left` | Windsor gesture left |
| `autograph_right` | Signing autograph |
| `bouncy_ball_*` | Bounce variations |
| `give_and_handshake` | Gift + handshake |
| `place_marker` | Place object animation |

## Library Gestures

| Gesture | Display Name |
|---------|-------------|
| `can we move along?` | Can we move along? |
| `clap` | Clap |
| `dance1` | Dance 1 |
| `dance2` | Dance 2 |
| `dance3` | Dance 3 |
| `definitely YES` | Definitely YES |
| `LOL` | LOL |
| `me!` | Me! |
| `no` | No |
| `not sure` | Not sure |
| `raise hand` | Raise hand |
| `suprised` | Surprised |
| `take it outside` | Take it outside |
| `Wave` | Wave |
| `whoohoo!` | Whoohoo! |
| `wink!` | Wink! |

## Library Body Parts

| Item | Type |
|------|------|
| Default Eyes | Body part |
| Hair | Body part |
| Shape | Body part |
| Skin | Body part |

## Library Clothing

| Item | Type |
|------|------|
| Pants | Clothing |
| Shirt | Clothing |

## Testing Library Animations

Use `anim-test-v2.lsl` to test:

```lsl
// anim-test-v2.lsl - Animation Permission Test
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
        llStartAnimation("wave");
    }
    
    on_rez(integer p) { llResetScript(); }
}
```

## Avatar UUID Reference

| Avatar | UUID |
|--------|------|
| sanchorelaxo Algoma | `96c38396-5692-4e0d-a54a-6c58ae7029da` |

## User Account Format

OpenSim user accounts use `FirstName LastName` as a space-separated single string.

| First | Last | Full |
|-------|------|------|
| sanchorelaxo | Algoma | `sanchorelaxo Algoma` |

**Common mistake**: Using `sancho telaxo` which does not exist — the actual avatar is `sanchorelaxo Algoma`.
