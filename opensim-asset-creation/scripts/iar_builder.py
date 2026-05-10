#!/usr/bin/env python3
"""
OpenSim Inventory Asset Collector & IAR Builder
Proper OpenSim IAR format with XML manifest and binary assets
"""

import os
import sys
import json
import tarfile
import argparse
import uuid
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional

# Asset type to file extension mapping
ASSET_EXTENSIONS = {
    'animation': ['.anim', '.bvh'],
    'sound': ['.wav', '.ogg', '.mp3'],
    'texture': ['.jp2', '.png', '.jpg', '.jpeg', '.tga'],
    'notecard': ['.txt', '.lnc', '.nc'],
    'gesture': ['.gesture'],
    'script': ['.lsl'],
    'object': ['.xml', '.prim', '.scene', '.obj'],
}

# SL Asset type codes
ASSET_TYPE = {
    'animation': 20,
    'sound': 1,
    'texture': 0,
    'notecard': 3,
    'gesture': 18,
    'script': 10,
    'object': 6,
    'category': 14,
    'folder': 14,
}

# Inventory folder type codes
FOLDER_TYPE = {
    'animation': 20,
    'sound': 1,
    'texture': 0,
    'notecard': 3,
    'gesture': 18,
    'script': 10,
    'object': 6,
    'root': -1,
    'default': 14,
}

# Inventory item types
INVENTORY_TYPE = {
    'animation': 3,  # AnimationItem
    'sound': 1,      # SoundItem
    'texture': 0,     # TextureItem
    'notecard': 2,    # NotecardItem
    'gesture': 4,     # GestureItem
    'script': 10,     # LSLItem
    'object': 5,      # ObjectItem
    'folder': 14,     # Category
}


class AssetInfo:
    """Information about a single asset file"""
    def __init__(self, path: str, asset_type: str):
        self.path = path
        self.asset_type = asset_type
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.extension = os.path.splitext(path)[1].lower()
        self.uuid = None
        self.size = os.path.getsize(path)
        self.checksum = None

    def generate_uuid(self) -> str:
        """Generate a deterministic UUID based on file content"""
        with open(self.path, 'rb') as f:
            content = f.read()
        hash_val = hashlib.md5(content).hexdigest()
        self.uuid = str(uuid.UUID(bytes=bytes.fromhex(hash_val)[:16]))
        self.checksum = hashlib.sha256(content).hexdigest()
        return self.uuid

    def to_dict(self) -> dict:
        return {
            'uuid': self.uuid,
            'name': self.name,
            'type': self.asset_type,
            'path': self.path,
            'extension': self.extension,
            'size': self.size,
        }


def scan_directory(path: str, asset_type: str, recursive: bool = True) -> List[AssetInfo]:
    """Scan a directory for files of the given asset type"""
    extensions = ASSET_EXTENSIONS.get(asset_type.lower(), [])
    if not extensions:
        print(f"Unknown asset type: {asset_type}")
        return []

    assets = []
    pattern = '**/*' if recursive else '*'

    base_path = Path(path)
    if not base_path.exists():
        print(f"Path does not exist: {path}")
        return []

    print(f"Scanning {path} for {asset_type} files...")

    for ext in extensions:
        for file_path in base_path.glob(f'{pattern}{ext}'):
            if file_path.is_file():
                if any(part.startswith('.') or part.startswith('_')
                       for part in file_path.parts):
                    continue
                asset = AssetInfo(str(file_path), asset_type)
                asset.generate_uuid()
                assets.append(asset)

    print(f"Found {len(assets)} {asset_type} files")
    return assets


def create_iar_xml(folders: Dict, items: List, assets: Dict[str, str], asset_data: Dict[str, bytes]) -> str:
    """Create proper OpenSim IAR XML manifest"""
    
    # Create XML structure
    root = ET.Element('InventoryArchiveManifest')
    root.set('version', '2')
    
    # Add folder for creation date
    created_str = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    
    # Folders section
    folders_elem = ET.SubElement(root, 'Folders')
    for folder_path, folder_data in folders.items():
        folder_elem = ET.SubElement(folders_elem, 'Folder')
        ET.SubElement(folder_elem, 'UUID').text = folder_data['uuid']
        ET.SubElement(folder_elem, 'Name').text = folder_data['name']
        ET.SubElement(folder_elem, 'Type').text = str(folder_data['type'])
        parent = folder_data.get('parent', '')
        if parent:
            # Find parent UUID
            parent_data = folders.get(parent, {})
            parent_uuid = parent_data.get('uuid', '00000000-0000-0000-0000-000000000000')
            ET.SubElement(folder_elem, 'ParentFolderUUID').text = parent_uuid
        else:
            ET.SubElement(folder_elem, 'ParentFolderUUID').text = '00000000-0000-0000-0000-000000000000'
        ET.SubElement(folder_elem, 'CreationDate').text = str(int(datetime.now().timestamp()))
    
    # Items section
    items_elem = ET.SubElement(root, 'Items')
    for item in items:
        item_elem = ET.SubElement(items_elem, 'Item')
        ET.SubElement(item_elem, 'UUID').text = item['uuid']
        ET.SubElement(item_elem, 'Name').text = item['name']
        ET.SubElement(item_elem, 'Description').text = item.get('description', '')
        ET.SubElement(item_elem, 'AssetType').text = str(ASSET_TYPE.get(item['asset_type'], 14))
        
        # Find folder UUID
        folder_data = folders.get(item.get('folder_path', ''), {})
        folder_uuid = folder_data.get('uuid', '00000000-0000-0000-0000-000000000000')
        ET.SubElement(item_elem, 'FolderUUID').text = folder_uuid
        
        # Creator (use system creator)
        ET.SubElement(item_elem, 'CreatorUUID').text = '00000000-0000-0000-0000-000000000001'
        ET.SubElement(item_elem, 'Owner').text = '00000000-0000-0000-0000-000000000001'
        
        ET.SubElement(item_elem, 'InventoryType').text = str(INVENTORY_TYPE.get(item['asset_type'], 14))
        ET.SubElement(item_elem, 'Flags').text = '0'
        ET.SubElement(item_elem, 'SalePrice').text = '0'
        ET.SubElement(item_elem, 'SaleType').text = '0'
        ET.SubElement(item_elem, 'AssetID').text = item['asset_uuid']
        ET.SubElement(item_elem, 'CreationDate').text = str(int(datetime.now().timestamp()))
    
    return ET.tostring(root, encoding='unicode')


def create_iar(output_path: str, folders: Dict, items: List, assets: Dict[str, str]):
    """Create an OpenSim-compatible IAR file"""
    print(f"Creating IAR: {output_path}")
    
    with tarfile.open(output_path, 'w:gz') as tar:
        # Create manifest.xml (proper OpenSim format)
        import io
        manifest_xml = create_iar_xml(folders, items, assets, {})
        manifest_bytes = manifest_xml.encode('utf-8')
        
        # Add manifest.xml
        manifest_buffer = io.BytesIO(manifest_bytes)
        tarinfo = tarfile.TarInfo(name='manifest.xml')
        tarinfo.size = len(manifest_bytes)
        tarinfo.mtime = datetime.now().timestamp()
        tar.addfile(tarinfo, manifest_buffer)
        
        # Add asset files
        asset_count = 0
        for item in items:
            asset_uuid = item['asset_uuid']
            if asset_uuid in assets and asset_uuid not in [None, '']:
                asset_path = assets[asset_uuid]
                if os.path.exists(asset_path):
                    asset_name = os.path.basename(asset_path)
                    tar.add(asset_path, arcname=f'assets/{asset_uuid}/{asset_name}')
                    asset_count += 1
        
        print(f"Added {asset_count} assets to IAR")
    
    print(f"IAR created: {output_path}")
    return True


def list_iar(iar_path: str):
    """List contents of an IAR file"""
    if not os.path.exists(iar_path):
        print(f"IAR file not found: {iar_path}")
        return

    with tarfile.open(iar_path, 'r:gz') as tar:
        # Read manifest.xml
        try:
            manifest_file = tar.extractfile('manifest.xml')
            if manifest_file:
                content = manifest_file.read().decode('utf-8')
                root = ET.fromstring(content)
                
                print(f"\n=== IAR Contents: {iar_path} ===\n")
                
                folders = {}
                for folder_elem in root.findall('.//Folder'):
                    uuid_elem = folder_elem.find('UUID')
                    name_elem = folder_elem.find('Name')
                    if uuid_elem is not None and name_elem is not None:
                        folders[uuid_elem.text] = name_elem.text
                
                items = root.findall('.//Item')
                print(f"Folders: {len(folders)}")
                print(f"Items: {len(items)}\n")
                
                # Group by folder
                by_folder = {}
                for item in items:
                    folder_uuid = item.find('FolderUUID')
                    name = item.find('Name')
                    asset_type = item.find('AssetType')
                    if folder_uuid is not None and name is not None:
                        folder_name = folders.get(folder_uuid.text, folder_uuid.text)
                        if folder_name not in by_folder:
                            by_folder[folder_name] = []
                        type_name = get_asset_type_name(int(asset_type.text)) if asset_type is not None else 'unknown'
                        by_folder[folder_name].append(f"  └── {name.text} [{type_name}]")
                
                for folder_name, item_list in by_folder.items():
                    print(f"📁 {folder_name} ({len(item_list)} items)")
                    for item_str in item_list:
                        print(item_str)
                    print()
                    
        except Exception as e:
            print(f"Error reading IAR: {e}")
            print("\nChecking file structure...")
            for member in tar.getmembers():
                print(f"  {member.name}")


def get_asset_type_name(type_code: int) -> str:
    """Get human-readable asset type name"""
    for name, code in ASSET_TYPE.items():
        if code == type_code:
            return name
    return f"unknown({type_code})"


def import_iar(iar_path: str, first_name: str, last_name: str, password: str,
               console_url: str = "http://127.0.0.1:9000", user: str = "Test", passwd: str = "secret"):
    """Import IAR into running OpenSim via REST console"""

    if not os.path.exists(iar_path):
        print(f"IAR file not found: {iar_path}")
        return False

    print(f"Importing IAR: {iar_path}")
    print(f"Target user: {first_name} {last_name}")

    import urllib.request
    import urllib.parse
    import re

    try:
        # Start session
        data = urllib.parse.urlencode({'USER': user, 'PASS': passwd})
        req = urllib.request.Request(f"{console_url}/StartSession/", data=data.encode())
        resp = urllib.request.urlopen(req, timeout=10)
        session_xml = resp.read().decode('utf-8')

        session_match = re.search(r'<SessionID>(\S+)</SessionID>', session_xml)
        if not session_match:
            print("Failed to get session ID")
            return False

        session_id = session_match.group(1)
        print(f"Session ID: {session_id}")

        # Copy IAR to OpenSim bin directory
        iar_filename = os.path.basename(iar_path)
        bin_dir = os.path.expanduser('~/opensimulator/bin')
        
        if not os.path.exists(bin_dir):
            # Try alternate path
            bin_dir = '/home/rjodouin/opensimulator/bin'
        
        target_path = os.path.join(bin_dir, iar_filename)

        import shutil
        shutil.copy(iar_path, target_path)
        print(f"Copied IAR to: {target_path}")

        # Load IAR command
        inventory_path = f"/Inventory/{first_name} {last_name}/Imported"
        cmd = f"load iar {first_name} {last_name} {inventory_path} {password} {iar_filename}"

        print(f"Executing: {cmd}")

        # Send command
        data = urllib.parse.urlencode({'ID': session_id, 'COMMAND': cmd})
        req = urllib.request.Request(f"{console_url}/SessionCommand/", data=data.encode())
        resp = urllib.request.urlopen(req, timeout=30)
        result = resp.read().decode('utf-8')
        print(f"Command sent, result: {result[:500]}")

        # Wait for processing
        import time
        time.sleep(3)

        # Read responses
        data = urllib.parse.urlencode({'ID': session_id})
        req = urllib.request.Request(f"{console_url}/ReadResponses/{session_id}/", data=data.encode())
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            responses = resp.read().decode('utf-8')
            if responses:
                print(f"Console output: {responses[:1000]}")
            else:
                print("No response yet (may need more time)")
        except Exception as e:
            print(f"Could not read responses: {e}")

        # Close session
        data = urllib.parse.urlencode({'ID': session_id})
        req = urllib.request.Request(f"{console_url}/CloseSession/", data=data.encode())
        try:
            urllib.request.urlopen(req, timeout=5)
        except:
            pass

        print("Import command sent!")
        print("Check your viewer inventory for '/Inventory/FirstName LastName/Imported' folder")
        return True

    except Exception as e:
        print(f"Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def create_iar_from_paths(output_path: str, asset_specs: List[Tuple[str, str]], inventory_root: str = "Imported"):
    """
    Create IAR from multiple asset paths
    """
    folders = {}
    items = []
    assets = {}  # uuid -> path

    # Create root folder
    root_uuid = str(uuid.uuid4())
    folders[f"/{inventory_root}"] = {
        'uuid': root_uuid,
        'name': inventory_root,
        'type': FOLDER_TYPE['root'],
        'parent': None,
    }

    # Process each asset type/path
    all_assets = []

    for asset_type, path in asset_specs:
        # Create subfolder for this type
        folder_name = asset_type.capitalize()
        folder_path = f"/{inventory_root}/{folder_name}"
        folder_uuid = str(uuid.uuid4())
        folders[folder_path] = {
            'uuid': folder_uuid,
            'name': folder_name,
            'type': FOLDER_TYPE.get(asset_type, 14),
            'parent': f"/{inventory_root}",
        }

        # Scan for assets
        assets_found = scan_directory(path, asset_type, recursive=True)

        for asset in assets_found:
            all_assets.append(asset)
            # Map UUID -> file path
            assets[asset.uuid] = asset.path

            # Create inventory item
            item_uuid = str(uuid.uuid4())
            items.append({
                'uuid': item_uuid,
                'name': asset.name,
                'asset_uuid': asset.uuid,
                'asset_type': asset_type,
                'folder_path': folder_path,
                'description': f"Imported from {path}",
            })

    print(f"\n=== Summary ===")
    print(f"Total assets: {len(all_assets)}")
    print(f"Total items: {len(items)}")
    print(f"Folders: {len(folders)}")

    if not items:
        print("No items to add. Nothing to do.")
        return False

    # Create the IAR file
    create_iar(output_path, folders, items, assets)
    return True


def main():
    parser = argparse.ArgumentParser(
        description='OpenSim Inventory Asset Collector & IAR Builder',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s scan animation /path/to/animations --recursive
  %(prog)s list output.iar
  %(prog)s create output.iar --assets animation:/path/anims --assets sound:/path/sounds
  %(prog)s import output.iar FirstName LastName secret
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Scan command
    scan_parser = subparsers.add_parser('scan', help='Scan directory for assets')
    scan_parser.add_argument('asset_type', help='Type of asset to scan')
    scan_parser.add_argument('path', help='Path to scan')
    scan_parser.add_argument('--recursive', action='store_true', default=True,
                             help='Scan recursively (default: True)')
    scan_parser.add_argument('--output', '-o', help='Save scan results to JSON file')

    # List command
    list_parser = subparsers.add_parser('list', help='List IAR contents')
    list_parser.add_argument('iar_file', help='IAR file to list')

    # Create command
    create_parser = subparsers.add_parser('create', help='Create IAR from assets')
    create_parser.add_argument('output', help='Output .iar file path')
    create_parser.add_argument('--assets', action='append',
                               help='Asset specification (type:path), can be repeated')
    create_parser.add_argument('--inventory-root', default='Imported',
                               help='Root folder name in inventory')

    # Import command
    import_parser = subparsers.add_parser('import', help='Import IAR into OpenSim')
    import_parser.add_argument('iar_file', help='IAR file to import')
    import_parser.add_argument('first_name', help='User first name')
    import_parser.add_argument('last_name', help='User last name')
    import_parser.add_argument('password', help='User password')
    import_parser.add_argument('--url', default='http://127.0.0.1:9000',
                               help='OpenSim console URL')
    import_parser.add_argument('--console-user', default='Test',
                               help='Console authentication user')
    import_parser.add_argument('--console-pass', default='secret',
                               help='Console authentication password')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    if args.command == 'scan':
        assets = scan_directory(args.path, args.asset_type, args.recursive)
        print(f"\nFound {len(assets)} {args.asset_type} assets:")
        for asset in assets[:20]:
            print(f"  {asset.name}: {asset.uuid}")
        if len(assets) > 20:
            print(f"  ... and {len(assets) - 20} more")

        if args.output:
            with open(args.output, 'w') as f:
                json.dump([a.to_dict() for a in assets], f, indent=2)
            print(f"\nSaved to: {args.output}")

    elif args.command == 'list':
        list_iar(args.iar_file)

    elif args.command == 'create':
        if not args.assets:
            print("Error: --assets is required")
            return 1

        asset_specs = []
        for spec in args.assets:
            if ':' in spec:
                asset_type, path = spec.split(':', 1)
                asset_specs.append((asset_type.strip(), path.strip()))
            else:
                print(f"Invalid asset spec: {spec} (expected type:path)")
                return 1

        create_iar_from_paths(args.output, asset_specs, args.inventory_root)

    elif args.command == 'import':
        success = import_iar(
            args.iar_file,
            args.first_name,
            args.last_name,
            args.password,
            args.url,
            args.console_user,
            args.console_pass
        )
        return 0 if success else 1

    return 0


if __name__ == '__main__':
    sys.exit(main() or 0)