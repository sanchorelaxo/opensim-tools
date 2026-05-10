# OpenSim Console Commands Reference

## All Command Categories (from `help all`)

```
backup, delete object <by-creator|id|name|owner|pos|outside>,
dump object id, edit scale <name> <x> <y> <z>,
force update, rotate scene, scale scene, translate scene,
show object <id|name|owner|pos>, show part <id|name|pos>,
alert, kick user, teleport user,
save oar, load oar, save iar, load iar,
terrain <load|save|fill|elevate|lower|max|min|modify|multiply|rescale|revert|show|stats>,
tree <active|freeze|load|plant|rate|reload|remove|statistics>,
script <start|stop|suspend|resume>, scripts show,
create region, delete region, restart, change region,
show users, show region, show scene, show stats,
config show|get|set, get log level, set log level,
debug http, modules list|load|unload, land show|clear,
estate show|reload|set,
yeng reset|resume|suspend|ls|cvv|mvv|tracecalls|verbose
```

Key finding: **no `create object` / `create prim` / `create cylinder` command exists**. All object creation must happen via viewer or in-world LSL script.

## edit scale Syntax

```
edit scale <name> <x> <y> <z>
```

Example: `set("edit scale", '"MyObject" 1 1 8')` makes a tall cylinder.

## Scripting (YEngine) Console Commands

```
yeng reset [allregions]
yeng resume [allregions]
yeng suspend [allregions]
yeng ls [-help ...]
yeng cvv   # compiler version
yeng mvv   # migration version
yeng tracecalls [yes|no]
yeng verbose [yes|no]
```

## Object Query Examples

```bash
# All objects in region
show object pos <0,0,0> to <256,256,256>

# Specific object by UUID
show object id <uuid>

# Objects by name (supports --regex)
show object name --regex "Tree.*"

# Objects by position range
show object pos <100,100,0> to <150,150,50>
```

## show scene Output Fields

- SimFPS, PhysicsFPS — performance metrics
- RootAgents, ChildAgents — avatar counts
- Prims, Scripts — object/script counts
- Objects (active/inactive), Frame time, Net time, Physics time