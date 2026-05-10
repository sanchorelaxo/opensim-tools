# OpenSim Library Animations & Avatar Testing

## Library Structure

OpenSim includes a built-in library of animations, gestures, and body parts. The root folder key is:
```
00000112-000f-0000-0000-000100bba000
```

## Test Animation Script

Use this script to verify library animations work:

```lsl
// anim-test-v2.lsl
// Tests llStartAnimation with OpenSim Library animations

integer gAnimPermGranted = FALSE;

default
{
    state_entry()
    {
        llOwnerSay("Anim Test - Requesting animation permission...");
        llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    }
    
    run_time_permissions(integer perm)
    {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            gAnimPermGranted = TRUE;
            llOwnerSay("Permission granted! Starting handshake...");
            llStartAnimation("handshake");
            llSetTimerEvent(4.0);
        }
    }
    
    timer()
    {
        llStopAnimation("handshake");
        llOwnerSay("Trying tpose...");
        llStartAnimation("tpose");
        llSetTimerEvent(4.0);
    }
    
    touch_start(integer total_number)
    {
        if (!gAnimPermGranted) {
            llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
            return;
        }
        llOwnerSay("Touched - trying wave");
        llStopAnimation("handshake");
        llStopAnimation("tpose");
        llStartAnimation("wave");
    }
    
    on_rez(integer param) { llResetScript(); }
}
```

## Discovered Library Animations

| Animation | Notes |
|-----------|-------|
| `handshake` | Common greeting animation |
| `tpose` | Default T-pose (standing) |
| `tpose2` | Alternative T-pose |
| `windsorf_left` | Walking/driving |
| `autograph_right` | Signature animation |
| `bouncy_ball_*` | Various bouncy/ball animations |
| `give_and_handshake` | Giving + handshake |
| `place_marker` | Golf/putting marker |

## Discovered Library Gestures

| Gesture | Action |
|---------|--------|
| `can we move along?` | Questioning |
| `clap` | Applause |
| `dance1`, `dance2`, `dance3` | Dancing |
| `definitely YES` | Enthusiastic agreement |
| `LOL` | Laughing |
| `me!` | Excited |
| `no` | Negative |
| `not sure` | Unsure |
| `raise hand` | Questioning |
| `surprised` | Shock |
| `take it outside` | Threat |
| `Wave` | Greeting |
| `whoohoo!` | Celebration |
| `wink!` | Flirtatious |

## Body Parts (Default Inventory)

| Item | Type |
|------|------|
| Default Eyes | Eyes |
| Default Hair | Hair |
| Default Shape | Body shape |
| Default Skin | Skin texture |

## Avatar: sanchorelaxo Algoma

Current login position: `<114.0887, 125.26866, 23.862957>`

### Script Errors Observed

**`(line 124,39) Error: undefined name ch`** - triggered from the "Bracelet" attachment's script. This is a pre-existing script in the user's inventory, not one we created. The error occurs in line 124 of `Snvx0yGEXM40TTtV_KR@QtOkoAcLCN4DTGx4wv_@gY2` (asset ID `af71f33c-7202-4bab-94b5-1ace08d84441`).

The user's Bracelet attachment has a script with the `ch` variable bug — the same pattern we fixed in trigger-v1.lsl. To fix this, the user would need to edit the script in their Bracelet attachment in-world.

**`(line 188,21) Error: undefined constant/function/variable OBJECT`** - in rezzet:rlv-v1 script (fixed in session, but old compiled version may still be running)

**`(line 188,21) Error: undefined constant/function/variable OBJECT_TYPE`** - same script after first fix attempt

**`(line 120,8) Error: undefined constant/function/variable llSensor(string,string,float,float)`** - llSensor with OBJECT type constant

## IAR Import User Name Format

**IMPORTANT**: OpenSim user accounts use `FirstName LastName` (single string with space).

The user account in this installation is:
- **First Name**: `sanchorelaxo`
- **Last Name**: `Algoma`

**WRONG**: `sancho telaxo` (doesn't match any account)
**WRONG**: `sanchorelaxo` alone (incomplete)
**CORRECT**: `sanchorelaxo Algoma` (full name with space)

When importing IAR files via console:
```bash
load iar sanchorelaxo Algoma /Inventory/path password archive.iar
```

When using iar_builder.py import:
```bash
python iar_builder.py import archive.iar sanchorelaxo Algoma password
```

## Importing Assets from SL_ASSETS Directory

The user's assets are at `/home/rjodouin/Downloads/SL_ASSETS/` with subdirectories:
- `animations/` - 2,090 BVH files in subdirs (slowdances, poses, Default Animations, etc.)
- `converted/` - Python-converted .anim files
- `screenshots/` - Screenshots showing OpenSim Library inventory contents

### Recommended Import Workflow

1. **Create IAR** for each asset category:
   ```bash
   python iar_builder.py create /tmp/slowdance.iar \
     --assets animation:/home/rjodouin/Downloads/SL_ASSETS/converted/slowdances \
     --inventory-root "Imported/Slowdances"
   ```

2. **Import via console** (use correct user name):
   ```
   load iar sanchorelaxo Algoma /Inventory/sanchorelaxo Algoma/Imported secret /path/to/archive.iar
   ```

3. **Verify in viewer** - Check `/Inventory/sanchorelaxo Algoma/Imported/` for new folders

## Avatar UUID Reference

- sanchorelaxo Algoma: `96c38396-5692-4e0d-a54a-6c58ae7029da`

## Region Info

- Region: `Ariadne Test Region`
- Region UUID: `f2c4e50d-e003-4c07-bcb4-64b0c3246800`
- Position: `<114.1, 125.3, 23.9>`