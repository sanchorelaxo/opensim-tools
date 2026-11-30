# Particle System Reference (OpenSim 0.9.3.0 YEngine)

## Critical Rule — No Symbolic PSYS Constants

OpenSim 0.9.3.0 YEngine does NOT support symbolic particle constants like `PSYS_SRC_PATTERN_EXPLODE`, `PSYS_PART_EMISSIVE_MASK`, etc. You MUST use raw integer values. The compiler returns "undefined constant" errors for all symbolic PSYS constants.

## Valid Numeric Constants

### PSYS_SRC_PATTERN values
```lsl
// 1 = DROP, 2 = EXPLODE, 4 = ANGLE_CONE, 8 = ANGLE (with falloff)
integer PATTERN_EXPLODE = 2;
integer PATTERN_ANGLE_CONE = 4;
```

### PSYS_PART_FLAGS values
```lsl
// 0 = nothing, 256 = emissive (glow)
integer PART_EMISSIVE = 256;
integer PART_SEEN = 1;       // Required for visibility
integer PART_INTERP_COLOR = 16;
integer PART_INTERP_SCALE = 32;
integer PART_BOUNCE = 128;
integer PART_WIND = 512;
integer PART_FOLLOW_VELOCITY = 1024;
integer PART_TARGET = 2048;
integer PART_BOY_SOURCE = 4096;
integer PART_BOY_TARGET = 8192;
integer PART_DISABLE_TARGET = 16384;
integer PART_BLINK = 32768;
integer PART_BEAM = 65536;
integer PART_GLOW = 131072;   // May not work, use 256 (emissive) instead
```

## Constants That DO NOT Work in OpenSim 0.9.3.0

| Invalid Constant | Reason |
|-----------------|--------|
| `PSYS_SRC_PATTERN_CONE` | Use numeric `4` (ANGLE_CONE) |
| `PSYS_SRC_PATTERN_EXPLODE` | Use numeric `2` |
| `PSYS_PART_EMISSIVE_MASK` | Use numeric `256` |
| `PSYS_SRC_LIFETIME` | Does not exist — remove |
| `PSYS_SRC_ANGLE_BEGIN` | Does not exist — remove |
| `PSYS_SRC_ANGLE_END` | Does not exist — remove |
| `PSYS_PART_FOUR_SOURCE_DEPTH` | Does not exist — remove |
| `PSYS_BF_SOURCE_ALPHA` | Blend function constants not supported |
| `PSYS_BF_ONE_MINUS_SOURCE_ALPHA` | Blend function constants not supported |
| `PSYS_PART_START_GLOW` | Does not exist — remove |
| `PSYS_PART_END_GLOW` | Does not exist — remove |
| `PSYS_SRC_BURN_COLOR` | Does not exist — remove |
| `PSYS_SRC_OUTER_TARGET_ALPHA` | Does not exist — remove |
| `PSYS_SRC_INNER_TARGET_ALPHA` | Does not exist — remove |
| `PSYS_SRC_OMEGA` | Does not exist — remove |

## Particle Color Format

OpenSim expects 3-component vectors `<R, G, B>` — NOT 4-component with alpha:

```lsl
// WRONG — 4 components causes parsing issues:
PSYS_PART_START_COLOR, <1.0, 0.5, 0.3, 1.0>

// CORRECT — 3 components only:
PSYS_PART_START_COLOR, <1.0, 0.5, 0.3>
```

## Particle Scale Format

Use 2D-style vectors with Z = 0.0:

```lsl
// WRONG — Z component causes issues:
PSYS_PART_START_SCALE, <0.5, 0.5, 1.0>

// CORRECT — Z should be 0.0:
PSYS_PART_START_SCALE, <0.5, 0.5, 0.0>
```

## Working Particle Presets (Tested in OpenSim 0.9.3.0)

**ALL particle parameters use raw integer values. Symbolic PSYS constant names do NOT work.**

### Fire
```lsl
llParticleSystem([
    PSYS_PART_FLAGS, 256, // EMISSIVE
    PSYS_PART_MAX_AGE, 2.0,
    PSYS_PART_START_SCALE, <0.5, 0.5, 0.0>,
    PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
    PSYS_PART_START_COLOR, <1.0, 0.5, 0.3>,
    PSYS_PART_END_COLOR, <0.9, 0.2, 0.1>,
    PSYS_PART_START_ALPHA, 1.0,
    PSYS_PART_END_ALPHA, 0.0,
    PSYS_SRC_PATTERN, 2, // EXPLODE
    PSYS_SRC_MAX_AGE, 0,
    PSYS_SRC_TEXTURE, ""
]);
```

### Fountain (uses ANGLE_CONE pattern 4)
```lsl
llParticleSystem([
    PSYS_PART_FLAGS, 256, // EMISSIVE
    PSYS_PART_MAX_AGE, 4.0,
    PSYS_PART_START_SCALE, <0.2, 0.2, 0.0>,
    PSYS_PART_END_SCALE, <0.1, 0.1, 0.0>,
    PSYS_PART_START_COLOR, <0.5, 0.8, 1.0>,
    PSYS_PART_END_COLOR, <0.3, 0.6, 1.0>,
    PSYS_PART_START_ALPHA, 1.0,
    PSYS_PART_END_ALPHA, 0.0,
    PSYS_SRC_PATTERN, 4, // ANGLE_CONE
    PSYS_SRC_BURST_RATE, 10.0,
    PSYS_SRC_BURST_PART_COUNT, 10,
    PSYS_SRC_MAX_AGE, 0,
    PSYS_SRC_TEXTURE, ""
]);
```

## Particle Presets Summary by Visual Effect

| Preset | Pattern | Rate | Count | Lifetime | Color | Emissive |
|--------|---------|------|-------|----------|-------|----------|
| fire | 2 (EXPLODE) | — | — | 2.0s | orange-red | 256 |
| smoke | 2 (EXPLODE) | — | — | 4.0s | gray | 0 |
| fountain | 4 (ANGLE_CONE) | 10.0 | 10 | 4.0s | blue | 256 |
| bubble | 4 (ANGLE_CONE) | 15.0 | 5 | 3.0s | light blue | 0 |
| sparkle/magic | 2 (EXPLODE) | 20.0 | 20 | 2.0s | yellow-pink | 256 |
| heart | 4 (ANGLE_CONE) | 5.0 | 5 | 3.0s | pink-red | 256 |

## Visibility on Attached Prims — USE EXPLODE

**Critical pitfall:** `ANGLE_CONE` (pattern 4) produces invisible particles on attached prims. The cone points away from the camera relative to the prim's local Z-axis.

**Rule:** Always use `EXPLODE` (pattern 2) for particle presets on attached prims. `ANGLE_CONE` (4) is only for ground-rezzed objects.

Verified presets that work on attached prims (all use EXPLODE pattern 2): fire, smoke, sparkle, heart, star, cloud, rain, snow, leaf, dust, bubble, fountain.

**Complete working implementations:** see `opensim-asset-creation/scripts/master-controller.lsl` → `applyParticlePreset()` function.