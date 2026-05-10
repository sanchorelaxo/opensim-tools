# Ariadne4j Asset Editor — Parameter Reference

Sourced from `assetEdit.html` in the NOSM VERSE / Ariadne4j project (sanchorelaxo/nosm-verse).
Web-based asset editor for Second Life / OpenSimulator medical simulation training.
Contains rich parameter taxonomies for in-world object creation and control.

---

## Asset Type Categories

| Type | Category | Description |
|------|----------|-------------|
| SLAnimation | Avatar Actions | Canned SL animations, emotes, custom VERSE animations |
| SLAction | Avatar Actions | Move avatar(s), teleport, sit/unsit |
| SLParticleSystem | Special Effects | LSL Particle System script generator |
| SLSound | Special Effects | Play built-in or custom sounds |
| SLExtFeedObject | Special Effects | Web-enabled objects (CICP, Sloodle, OpenCollar, chatbot) |
| SLBodypart | Give/Rez | Skin, Eyes, Hair, Shape |
| SLClothing | Give/Rez | Gloves, Jacket, Pants, Shirt, Shoes, Skirt, Socks, Underpants, Undershirt |
| SLHud | Give/Rez | HUDs with attachment point selection |
| SLObject | Give/Rez | Objects (MVP medical equipment or custom VERSE objects) |
| SLNotecard | Give/Rez | Notecards |
| SLPackage | Give/Rez | Packages/crates/installer objects |
| SLTexture | Give/Rez | Textures |
| SLChat | Communication | Send messages/commands to in-world objects on specific channels |
| SLIM | Communication | Send Instant Messages to players |
| SLAudio | Parcel Feeds | Stream internet radio to parcel |
| VPDImage | Parcel Feeds | Display DICOM patient images |
| VPDMedia | Parcel Feeds | Display DICOM patient videos |
| VPDText | Parcel Feeds | Display patient text from DICOM |
| SLGoogleAPIImage | Parcel Feeds | Show Google Charts on parcel viewers |
| SLGoogleAPIHTML | Parcel Feeds | Show Google Maps on parcel viewers |
| SLAmazonMapImage | Parcel Feeds | Show Second Life region on parcel viewers |
| RLAnimation | RLV Commands | Animation restrictions |
| RLObject | RLV Commands | Object interactions (detach, edit, rez, inventory) |
| RLChat | RLV Commands | Chat restrictions (send/recv/shout/whisper) |
| RLAction | RLV Commands | Action restrictions (sit, unsit, teleport, flying, maps) |
| RLNotecard | RLV Commands | Notecard reading restrictions |
| RLTexture | RLV Commands | Texture viewing restrictions |
| RLClothing | RLV Commands | Clothing add/remove restrictions |
| RLIM | RLV Commands | IM restrictions |
| RLHud | RLV Commands | HUD vision blocker |
| RLSys | RLV Commands | Environment/debug settings, safeword |

---

## Particle System Parameters

LSL Particle System script generator. Output format (delimited string):
```
IS=~SS=<x,y,0>~ES=<x,y,0>~IC=~SC=<r,g,b>~EC=<r,g,b>~SA=~EA=~E=~A=~R=~C=~L=~P=~RD=~BAN=~EAN=~O=<x,y,z>~FS=~FV=~W=~B=~MIS=~MAS=~AC=<x,y,z>~TG=~
```

### Particle Definition

| Parameter | Field Name | Type/Range | Description |
|-----------|-----------|------------|-------------|
| Texture | `ainv_sltexture` | UUID | Texture to use for particles |
| Glowing | `emissive` | checkbox | Particles glow in dark vs reflect ambient light |
| Interpolate Color | `interpolate_color` | checkbox | Interpolate between start and end color |
| Start Color | `start_color_r/g/b` | float 0.0-1.0 | Initial RGB color |
| End Color | `end_color_r/g/b` | float 0.0-1.0 | Final RGB color |
| Start Alpha | `start_alpha` | float 0.0-1.0 | Initial transparency |
| End Alpha | `end_alpha` | float 0.0-1.0 | Final transparency |
| Interpolate Scale | `interpolate_scale` | checkbox | Interpolate between start/end scale |
| Start Scale | `start_scale_x/y` | float 0.04-4m | Initial X/Y scale |
| End Scale | `end_scale_x/y` | float 0.04-4m | Final X/Y scale |
| Particle Life | `age` | float 0.1-60 sec | How long each particle lives |

### Particle Behavior

| Parameter | Field Name | Type/Range | Description |
|-----------|-----------|------------|-------------|
| Pattern | `patern` | enum | Emission type |
| Radius | `radius` | float 0-64m | Distance between emitter and new particles |
| Begin Angle | `begin_angle` | float 0-180° | Cone emission begin angle |
| End Angle | `end_angle` | float 0-180° | Cone emission end angle |
| Min Speed | `min_speed` | float | Slowest particle speed |
| Max Speed | `max_speed` | float | Fastest particle speed |
| Acceleration | `acceleration_x/y/z` | vector | Continuous force on particles |
| Omega | `omega_x/y/z` | vector | Emitter rotation after each burst (rad/s) |
| Follow Source | `follow_source` | checkbox | Moves with emitter; disables radius |
| Follow Velocity | `follow_velocity` | checkbox | Particles rotate toward heading |
| Wind | `wind` | checkbox | Sim wind pushes particles |
| Bounce | `bounce` | checkbox | Bounce above emitter Z altitude |
| Target | `target` | checkbox | Enables particle targeting |

**Pattern types:**
- `PSYS_SRC_PATTERN_EXPLODE` — All directions
- `PSYS_SRC_PATTERN_DROP` — Dropping effects (speed ignored)
- `PSYS_SRC_PATTERN_ANGLE_CONE` — Rings & cones via angle values
- `PSYS_SRC_PATTERN_ANGLE_CONE_EMPTY` — Everything except defined ring/cone
- `PSYS_SRC_PATTERN_ANGLE` — Flat wedges via angle

**Target key sources:**
- `controller` — The controller itself
- `owner` — Bracelet owner (select from userlist)
- `parameter` — Agent/object key passed in parameters

### Generation Setup

| Parameter | Field Name | Type/Range | Description |
|-----------|-----------|------------|-------------|
| Rate | `rate` | float 0-60 sec | Seconds between bursts |
| Count | `count` | int 1-4096 | Particles per burst |
| Duration | `life` | float 0.1-60 sec | Emission duration (0=never stops) |

---

## SLObject — MVP Paramedic Equipment

Medical equipment items (rezzeable via "Use MVP Paramedic Equipment Box"):

```
MVP Bandage, MVP Blanket, MVP Blood Glucose Machine, MVP Blood Pressure Cuff,
MVP Box Splint, MVP Burns Dressing, MVP Carry Chair, MVP Cervical Collar,
MVP Chest Needle, MVP ECG, MVP ET Airway, MVP Handheld Radio, MVP IM Hypodermic,
MVP IV Cannular, MVP LMA Airway, MVP Nasal Cannula, MVP Nebuliser Mask,
MVP NP Airway, MVP OP Airway, MVP Orthopedic Stretcher, MVP Oxygen Mask,
MVP Peak Flow, MVP Pill Bottle, MVP Pulse Oximeter, MVP Rectal Diazepam Tube,
MVP Rescue Board, MVP Shears, MVP Suction Unit, MVP Traction Splint,
MVP Trolley Bed, MVP Tympanic Thermometer, MVP Vacuum Splint
```

### Object Rez Positioning
- Offset distance from player: `<N>m` + direction (above/below/left/right/infront/behind)
- Give to Inventory (`inv`) or Rez (`rez`)

---

## Attachment Points

```
ATTACH_CHEST, ATTACH_HEAD, ATTACH_LSHOULDER, ATTACH_RSHOULDER,
ATTACH_LHAND, ATTACH_RHAND, ATTACH_LFOOT, ATTACH_RFOOT, ATTACH_BACK,
ATTACH_PELVIS, ATTACH_MOUTH, ATTACH_CHIN, ATTACH_LEAR, ATTACH_REAR,
ATTACH_LEYE, ATTACH_REYE, ATTACH_NOSE,
ATTACH_RUARM, ATTACH_RLARM, ATTACH_LUARM, ATTACH_LLARM,
ATTACH_RHIP, ATTACH_LHIP, ATTACH_RULEG, ATTACH_RLLEG, ATTACH_LULEG, ATTACH_LLLEG,
ATTACH_BELLY, ATTACH_RPEC, ATTACH_LPEC
```

---

## Chat Channels

| Channel | Purpose |
|---------|---------|
| 0 | Public |
| 9993 | Horizons Holodeck |
| -8787 | Registration Booth |
| 687686 | Main Parcel Game Controller |
| -63342 | Controller Media Relay |
| -9898 | Linkable Object |
| 603 | NOSM Bracelet Multicast |
| -3857343 | Sloodle Object |
| 1001 | Sloodle Player Multicast |
| 23 | Multigadget Multicast |
| 7051674 | PIVOTE Mannequin |
| 55 | Lite Prim Animator |
| 56 | PrimPuppeteer |

### Loudness
- Whisper: 10m, Say: 20m, Shout: 100m, Region-wide: entire region

---

## RLV Command Reference

### RLV Actions
```
unsit, sit_force, unsit_force, sit
tplm, tploc, tplure, tplure_sec
showworldmap, showminimap, showloc, shownames
showhovertextall, showhovertexthud, showhovertextworld
fly, gender, acceptpermission, denypermission
getstatusall, unlock, release, handover_force
```

### RLV Objects
```
true           — render detachable/nondetachable
edit           — allow editing objects
clear_all      — clear all object rules
showinv        — allow using inventory
rez            — allow rezzing from inventory
getinv         — list shared folders
getinvworn     — list shared folders with worn items
fartouch       — allow touching objects >1.5m away
getsitid       — get UUID of sat-upon object
detach_lock    — lock attachment point
addattach      — lock attachment point empty
remattach      — lock attachment point full
detach_force   — force remove attachments
detach_name_force — force remove (alias)
getattach      — list worn attachments
```

---

## Canned SL Animations (subset)

**Emotes:** afraid, anger, bored, cry, embarrassed, laugh, repulsed, sad, shrug, surprise, wink, worry

**Animations:** aim_l_bow, aim_r_bazooka, aim_r_handgun, aim_r_rifle, angry_fingerwag, angry_tantrum, backflip, blowkiss, bow, brush, clap, courtbow, crouch, crouchwalk, dance1-8, dead, drink, express_*, falldown, female_walk, fist_pump, fly, flyslow, hello, hover, hover_down, hover_up, jump, jumpforjoy, kick_roundhouse_r, kissmybutt, land, laugh_short, motorcycle_sit, musclebeach, no_head, no_unhappy, nyanya, peace, point_me, point_you, prejump, punch_l, punch_onetwo, punch_r, rps_*, run, salute, shoot_l_bow, shout, sit, sit_female, sit_generic, sit_ground, sit_to_stand, sleep, smoke_*, snapshot, soft_land, stand, stand_1-4, standup, stretch, stride, surf, sword_strike_r, talk, throw_r, tryon_shirt, turn_180, turnback_180, turnleft, turnright, type, walk, whisper, whistle, wink_hollywood, yes_happy, yes_head, yoga_float

---

## Keyboard Animation Triggers

```
Sitting on Ground, Sitting, Striding, Crouching, CrouchWalking,
Soft Landing, Standing Up, Falling Down, Hovering Down, Hovering Up,
FlyingSlow, Flying, Hovering, Jumping, PreJumping, Running,
Turning Right, Turning Left, Walking, Landing, Standing
```

---

## SLAction Move Parameters

- **Type:** vector, object, or Person
- **Vector:** `<x,y,z>` world coordinates
- **Object:** object name to move to
- **Person:** target avatar selection