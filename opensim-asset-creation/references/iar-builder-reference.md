# IAR Builder Reference

## What is an IAR?

Inventory Archive (IAR) — a `.tar.gz` file containing:
- `manifest.xml` — inventory folder/item structure in XML
- `assets/` directory — binary asset files (animations, sounds, textures, etc.)

OpenSim `load iar` command imports this into a user's inventory folder.

## IAR Format Details

### Manifest XML Structure

```xml
<?xml version="1.0"?>
<InventoryArchiveManifest version="2">
  <Folders>
    <Folder>
      <UUID>uuid-here</UUID>
      <Name>FolderName</Name>
      <Type>14</Type>           <!-- 14=category, 20=animation, 1=sound, etc. -->
      <ParentFolderUUID>parent-uuid-or-0000...</ParentFolderUUID>
      <CreationDate>timestamp</CreationDate>
    </Folder>
  </Folders>
  <Items>
    <Item>
      <UUID>item-uuid</UUID>
      <Name>ItemName</Name>
      <Description>Description</Description>
      <AssetType>20</AssetType>  <!-- Matches ASSET_TYPE table below -->
      <FolderUUID>folder-uuid</FolderUUID>
      <CreatorUUID>creator-uuid</CreatorUUID>
      <Owner>owner-uuid</Owner>
      <InventoryType>3</InventoryType>  <!-- Matches INVENTORY_TYPE table below -->
      <Flags>0</Flags>
      <SalePrice>0</SalePrice>
      <SaleType>0</SaleType>
      <AssetID>asset-uuid</AssetID>  <!-- Points to asset file in archive -->
      <CreationDate>timestamp</CreationDate>
    </Item>
  </Items>
</InventoryArchiveManifest>
```

### Asset Type Codes (SL AssetType enum)

| Type | Code | Description |
|------|------|-------------|
| texture | 0 | Image textures |
| sound | 1 | Audio files |
| callingcard | 2 | Avatar references |
| landmark | 3 | Teleport markers |
| script | 4 | LSL scripts |
| clothing | 5 | Wearable clothing |
| object | 6 | Rezzable objects |
| notecard | 7 | Text notecards |
| category | 14 | Folder/category |
| script | 10 | LSL script |
| animation | 20 | BVH/anim files |
| gesture | 18 | Gesture sequences |
| mesh | 31 | Collada mesh files |

### Inventory Type Codes (InventoryItemType enum)

| Type | Code | Description |
|------|------|-------------|
| texture | 0 | TextureItem |
| sound | 1 | SoundItem |
| callingcard | 2 | CallingCardItem |
| notecard | 3 | NotecardItem |
| script | 4 | LSLItem |
| clothing | 5 | WearableClothingItem |
| object | 6 | ObjectItem |
| object | 9 | AttachmentItem |
| animation | 20 | AnimationItem |
| gesture | 23 | GestureItem |

### Folder Type Codes

| Type | Code |
|------|------|
| root | -1 |
| category | 14 |
| animation | 20 |
| sound | 1 |
| texture | 0 |
| notecard | 3 |
| gesture | 18 |
| script | 10 |

## OpenSim Console Commands for IAR

```bash
# Save user inventory to IAR
save iar <FirstName> <LastName> <path> <password>

# Load IAR into user inventory
load iar <FirstName> <LastName> <inventory-path> <password> <filename>

# Example:
load iar sancho telaxo /Inventory/sancho telaxo/MyFolder secret myassets.iar
```

## IAR Builder Script Commands

```bash
# Scan directory for assets of a type
python iar_builder.py scan <type> <path> [--recursive] [--output scan.json]

# Create IAR from multiple asset paths
python iar_builder.py create <output.iar> \
  --assets animation:/path \
  --assets sound:/path \
  --assets texture:/path \
  [--inventory-root "Folder Name"]

# List contents of existing IAR
python iar_builder.py list <output.iar>

# Import IAR into running OpenSim
python iar_builder.py import <output.iar> <FirstName> <LastName> <password> \
  [--url http://127.0.0.1:9000] \
  [--console-user Test] \
  [--console-pass secret]
```

## Supported File Extensions

| Asset Type | Extensions |
|------------|------------|
| animation | .anim, .bvh |
| sound | .wav, .ogg, .mp3 |
| texture | .jp2, .png, .jpg, .jpeg, .tga |
| notecard | .txt, .lnc, .nc |
| gesture | .gesture |
| script | .lsl |
| object | .xml, .prim, .scene, .obj |

## Workflow: Import Assets to OpenSim

1. **Scan** source directories to discover assets
2. **Create** IAR with all assets organized into type folders
3. **Import** via REST console (script copies IAR to bin/, then runs `load iar`)
4. **Verify** in viewer — inventory appears at `/Inventory/FirstName LastName/<inventory-root>/`

## Import via MCP (Alternative)

```python
# Using the MCP server tools directly:
set("load iar", "FirstName LastName /Inventory/FirstName LastName/MyFolder password myassets.iar")
```

The MCP import copies the IAR to the bin directory automatically before loading.

## Limitations

- **BVH animations**: The viewer upload path is more reliable than console IAR for animations (BVH conversion is not fully validated in our Python converter)
- **UUIDs**: Our IAR builder generates deterministic UUIDs from file content hash — OpenSim may generate different ones on import. This is fine for import; the UUID mapping matters for round-trip exports.
- **Large IARs**: Very large archives may timeout the REST console — test with small batches first.