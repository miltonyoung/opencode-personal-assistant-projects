"""
setup.py for building Sunday Album Photo Watcher.app on macOS.

Usage (from repo root):
    python3 booth/watcher/setup.py py2app

Or from this directory:
    cd booth/watcher
    python3 setup.py py2app

Prerequisites:
    pip3 install --user watchdog iptcinfo3 Pillow wxPython py2app
"""
import os
from setuptools import setup

# Make the app path relative to this setup.py so it works regardless of CWD.
HERE = os.path.dirname(os.path.abspath(__file__))
APP = [os.path.join(HERE, "sundayalbum-watcher.py")]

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
