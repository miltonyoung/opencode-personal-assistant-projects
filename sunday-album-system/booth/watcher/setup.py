"""
booth/watcher/setup.py for building Sunday Album Photo Watcher.app on macOS.

Usage:
    python3 booth/watcher/setup.py py2app

Prerequisites:
    pip3 install --user watchdog iptcinfo3 Pillow wxPython py2app
"""
from setuptools import setup

APP = ["booth/watcher/sundayalbum-watcher.py"]
DATA_FILES = []
OPTIONS = {
    "argv_emulation": False,
    "plist": {
        "CFBundleName": "Sunday Album Photo Watcher",
        "CFBundleDisplayName": "Sunday Album Photo Watcher",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1.0.0",
        "CFBundleIdentifier": "com.sundayalbum.watcher",
        "LSMinimumSystemVersion": "11.0",
        "NSRequiresAquaSystemAppearance": False,
        "LSBackgroundOnly": False,
    },
    "packages": ["watchdog", "iptcinfo3", "PIL", "wx"],
    "includes": ["wx", "wxPython"],
    "excludes": ["matplotlib", "scipy", "pandas", "PyQt5", "PyQt6", "PySide2", "PySide6", "IPython"],
}

setup(
    name="Sunday Album Photo Watcher",
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
