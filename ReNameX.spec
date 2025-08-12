# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['ReNameX.py'],
    pathex=[],
    binaries=[],
    # Include all necessary data files
    datas=[
        ('icon.ico', '.'),
        ('db.json', '.'),
        ('config.json', '.')
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
    optimize=0,
)

# Include any binary dependencies if needed
# a.binaries = a.binaries + [('dll_name', 'path/to/dll', 'BINARY')]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ReNameX',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico',      # Application icon
    onefile=True,         # Create a single executable file
)
