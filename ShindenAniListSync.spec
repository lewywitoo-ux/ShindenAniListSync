# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

BASE_DIR = Path(SPECPATH).resolve()
BUILD_MODE = os.environ.get("BUILD_MODE", "onefile" if sys.platform == "win32" else "onedir")

ICON_ICO = BASE_DIR / "app_icon.ico"
ICON_PNG = BASE_DIR / "app_icon.png"
ICON_ICNS = BASE_DIR / "app_icon.icns"

datas = []
for icon_file in (ICON_ICO, ICON_PNG):
    if icon_file.exists():
        datas.append((str(icon_file), "."))
datas += collect_data_files("webview")

hiddenimports = ["ui_head", "ui_script", "bottle", "proxy_tools"]
if sys.platform == "darwin":
    hiddenimports += [
        "AppKit",
        "Foundation",
        "WebKit",
        "UniformTypeIdentifiers",
        "PyObjCTools.AppHelper",
    ]
elif sys.platform.startswith("linux"):
    hiddenimports += [
        "gi",
        "gi.repository.Gtk",
        "gi.repository.Gdk",
        "gi.repository.GLib",
        "gi.repository.Gio",
        "gi.repository.WebKit2",
        "gi.repository.Soup",
    ]

if sys.platform == "win32":
    exe_icon = [str(ICON_ICO)] if ICON_ICO.exists() else None
elif sys.platform == "darwin":
    exe_icon = str(ICON_ICNS) if ICON_ICNS.exists() else (str(ICON_PNG) if ICON_PNG.exists() else None)
else:
    exe_icon = str(ICON_PNG) if ICON_PNG.exists() else None

a = Analysis(
    [str(BASE_DIR / "ShindenAniListSync.py")],
    pathex=[str(BASE_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

if BUILD_MODE == "onedir":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="ShindenAniListSync",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=exe_icon,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name="ShindenAniListSync",
    )
    if sys.platform == "darwin":
        app = BUNDLE(
            coll,
            name="ShindenAniListSync.app",
            icon=exe_icon,
            bundle_identifier="pl.lewywitoo.shindenanilistsync",
            info_plist={
                "CFBundleDisplayName": "ShindenAniListSync",
                "CFBundleShortVersionString": "2.0.0",
                "CFBundleVersion": "2.0.0",
                "NSHighResolutionCapable": True,
                "LSMinimumSystemVersion": "12.0",
            },
        )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="ShindenAniListSync",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=sys.platform == "win32",
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=exe_icon,
    )
