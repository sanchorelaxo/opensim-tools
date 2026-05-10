# Ariadne Rezzer - Setup Guide

## The Problem

OpenSim console has no working object creation commands. `create cylinder` returns "Invalid command" and `load xml2` silently fails. To create prims programmatically, you must use LSL scripts with `llRezObject()`.

## The Solution: A Rezzer Prim

Create a single "rezzer" prim in your world. Add template objects to its inventory. Add a rezzer script. Touch it (or chat) to rez objects.

---

## Quick Start

### Step 1: Create the Rezzer Prim

1. In your SL/OpenSim viewer, rez a cylinder prim
2. Rename it to "Ariadne Rezzer"
3. Position it somewhere visible

### Step 2: Create Template Objects

Create these basic shapes in your inventory (by dragging from the Build menu):

| Template Name | Shape |
|---------------|-------|
| `Cylinder` | Standard cylinder |
| `Box` | Cube |
| `Sphere` | Ball |
| `Torus` | Ring/donut |
| `Ring` | Flat ring |
| `Tube` | Hollow tube |

### Step 3: Add Templates to Rezzer

1. Rez the template objects
2. Drag each one INTO the "Ariadne Rezzer" prim's contents
3. Delete the rezzed copies

### Step 4: Add the Script

1. Right-click the "Ariadne Rezzer" prim → Edit
2. Go to Content tab
3. Click "New Script"
4. Name it "rezzer-v3"
5. Copy-paste the contents of `rezzer-v3.lsl` into it
6. Save and close

### Step 5: Use It

- **Touch** the rezzer for a dialog menu
- **Chat** on channel 999: `!list` to see templates, `!rez Cylinder` to rez one

---

## How to Create Template Primitives

Since the console can't create prims, you need to create templates via viewer:

### Option A: Create from Build Menu

1. Build menu → Create → [Shape] (Cylinder, Box, Sphere, etc.)
2. The prim appears at your feet
3. Rename it in the build dialog (General tab)
4. Drag from inventory into the Rezzer prim's contents

### Option B: Duplicate Existing

1. Rez an existing prim (like "Controller")
2. Modify it (resize, reshape)
3. Rename it
4. Add to rezzer inventory

---

## Available Scripts

| Script | Purpose | Complexity |
|--------|---------|------------|
| `rezzer-v3.lsl` | **Recommended** - Full dialog + chat commands | Production |
| `rezzer-v2.lsl` | Simplified version | Basic |
| `rezzer-master.lsl` | Advanced with RLV support | Complex |

---

## Script Comparison

### rezzer-v3.lsl (Recommended)

**Features:**
- Dialog menu on touch
- Chat commands on channel 999
- List templates in inventory
- Set color, scale, offset via commands
- Status display
- Works with ANY template in inventory

**Commands:**
```
!help           - Show help
!list           - List inventory templates
!rez <name>     - Rez a template
!color 1,0.5,0  - Set default color (RGB 0-1)
!scale 2        - Set default scale
!offset 0,0,3   - Set offset above rezzer
!status         - Show current settings
!clear          - Clear rezzed list
!pos            - Show rezzer position
```

**Dialog Buttons:**
- Touch rezzer → Shows all templates + [Status], [Help]

### rezzer-v2.lsl (Basic)

**Features:**
- Simpler code
- Essential commands only
- Good for debugging

**Commands:**
```
!list           - List templates
!rez <name>     - Rez object
!color <r,g,b>  - Set color
!help           - Show help
```

---

## Configuration

### Default Settings (in script)

```lsl
integer gChatChannel = 999;           // Chat command channel
vector gDefaultColor = <0.55, 0.27, 0.07>;  // Brown
float gDefaultScale = 1.0;
vector gOffset = <0.0, 0.0, 2.0>;    // 2m above rezzer
```

### Customizing

Edit these values at the top of the script, or use chat commands:

```
!color 0,1,0       → Green objects
!scale 2           → Double size
!offset 0,0,5      → 5m above instead of 2m
```

### Creating a Notecard Config

Put a notecard named "Config" inside the rezzer with:

```
CHANNEL=999
OFFSET_X=0
OFFSET_Y=0
OFFSET_Z=3
COLOR_R=0.0
COLOR_G=1.0
COLOR_B=0.5
SCALE=1.5
```

---

## Advanced: Multi-Object Templates

### Snowman Template

Create 3 spheres linked together as a single object:
1. Rez 3 spheres (small, medium, large)
2. Link them (Ctrl+L)
3. Rename linked set to "Snowman"
4. Add to rezzer inventory

### Tree Template

Create trunk + foliage:
1. Rez a cylinder (trunk)
2. Rez spheres or cones (foliage)
3. Link them
4. Rename to "Tree"
5. Add to rezzer

---

## Workflow for Creating Objects

```
1. Open viewer → Build menu → Create [Shape]
2. Adjust prim (size, color, texture)
3. Rename to TemplateName
4. Drag into Rezzer prim's contents
5. In-world: Touch rezzer → Select template
6. Object appears at rezzer + offset position
```

---

## Troubleshooting

### "Template not found"

- Use `!list` to see available templates
- Template names are case-sensitive
- Check the template is actually IN the rezzer's contents (not just nearby)

### Nothing happens on touch

- Make sure script is saved and running
- Check for compilation errors (red text in script editor)
- Make sure you have inventory objects inside the rezzer

### Objects rez in wrong place

- Adjust `gOffset` with `!offset <x,y,z>`
- Default is 2m above the rezzer
- Set to `0,0,0` to rez at the rezzer's exact position

---

## LSL Functions Used

| Function | Purpose |
|----------|---------|
| `llRezObject()` | Rez object from inventory at position |
| `llDialog()` | Show touch menu |
| `llListen()` | Listen for commands |
| `llGetInventoryNumber()` | Count items in inventory |
| `llGetInventoryName()` | Get item name by index |
| `llGetPos()` | Get this prim's position |
| `llWhisper()` | Send messages to nearby users |
| `llOwnerSay()` | Send messages only to owner |
| `llParseString2List()` | Parse command arguments |

---

## Files

- `rezzer-v3.lsl` - Production rezzer (recommended)
- `rezzer-v2.lsl` - Basic rezzer
- `rezzer-master.lsl` - Advanced rezzer with extra features
- `README-Setup.md` - This file

---

## Example Session

```
User: touches "Ariadne Rezzer"
System: Dialog appears with template list
User: clicks "Cylinder"
System: Object appears 2m above rezzer
System: "Rezzed object: [UUID]"

User: opens chat, types "/999 !list"
System: "=== TEMPLATES (6) ==="
System: "  1. Cylinder"
System: "  2. Box"
System: "  3. Sphere"
...

User: types "/999 !color 0,0,1"
System: "Default color: <0,0,1>"

User: types "/999 !rez Sphere"
System: "Rezzing 'Sphere' at <0.00,0.00,2.00>"
System: Blue sphere appears above rezzer
```