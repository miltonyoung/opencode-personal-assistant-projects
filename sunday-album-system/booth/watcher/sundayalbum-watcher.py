#!/usr/bin/env python3
"""
Sunday Album photo router for the booth Mac.

Watches a staging directory (Capture One export output) for new JPEGs, reads the
party keyword from IPTC metadata, and copies each file into:

    /Users/sundayalbum/sunday_album/parties/<party_id>/<filename>

Files are copied, not moved, so the originals remain in the staging area.
Uses wxPython for a native macOS user interface.

The destination is fixed to the Synology SMB-mounted parties folder. The operator
only selects the staging folder where Capture One exports JPEGs.
"""

import json
import re
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import wx
from iptcinfo3 import IPTCInfo
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

CONFIG_DIR = Path.home() / ".sunday_album"
CONFIG_PATH = CONFIG_DIR / "watcher-config.json"
LOG_PATH = CONFIG_DIR / "watcher.log"
PARTY_KEYWORD_RE = re.compile(r"^party-(.+)$")

# Fixed destination on the SMB-mounted Synology share.
DEFAULT_DESTINATION = Path.home() / "sunday_album" / "parties"


def _destination_key(destination_base: Path) -> str:
    return str(destination_base.resolve())


def load_state(destination_base: Path) -> dict:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    state_path = CONFIG_DIR / "watcher-state.json"
    data = {"destinations": {}}
    if state_path.exists():
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    dest_key = _destination_key(destination_base)
    return data["destinations"].get(dest_key, {"copied": {}})


def save_state(destination_base: Path, state: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    state_path = CONFIG_DIR / "watcher-state.json"
    data = {"destinations": {}}
    if state_path.exists():
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    dest_key = _destination_key(destination_base)
    data["destinations"][dest_key] = state
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class WatcherFrame(wx.Frame):
    def __init__(self) -> None:
        super().__init__(
            None,
            title="Sunday Album Photo Watcher",
            size=(750, 520),
            style=wx.DEFAULT_FRAME_STYLE & ~(wx.RESIZE_BORDER | wx.MAXIMIZE_BOX),
        )

        self.staging_path = ""
        self.destination_path = str(DEFAULT_DESTINATION)
        self.observer: Optional[Observer] = None
        self.handler: Optional[WatcherHandler] = None

        self._build_ui()
        self._load_config()
        self.Center()

    def _build_ui(self) -> None:
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)

        # Header
        header = wx.StaticText(panel, label="Sunday Album Photo Watcher")
        header.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        sizer.Add(header, flag=wx.LEFT | wx.RIGHT | wx.TOP, border=16)

        subheader = wx.StaticText(panel, label="Pick the Capture One export folder, then click Start Watcher.")
        sizer.Add(subheader, flag=wx.LEFT | wx.RIGHT | wx.TOP, border=16)

        # Staging row
        staging_label = wx.StaticText(panel, label="Staging folder (where Capture One exports JPEGs):")
        sizer.Add(staging_label, flag=wx.LEFT | wx.RIGHT | wx.TOP, border=16)

        staging_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.staging_text = wx.TextCtrl(panel, style=wx.TE_READONLY)
        staging_browse = wx.Button(panel, label="Browse…")
        staging_browse.Bind(wx.EVT_BUTTON, self._on_choose_staging)
        staging_sizer.Add(self.staging_text, proportion=1, flag=wx.EXPAND | wx.RIGHT, border=8)
        staging_sizer.Add(staging_browse, flag=wx.EXPAND)
        sizer.Add(staging_sizer, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, border=16)

        staging_hint = wx.StaticText(panel, label="Example: /Users/sundayalbum/Pictures/Export")
        staging_hint.SetForegroundColour(wx.Colour(120, 120, 120))
        sizer.Add(staging_hint, flag=wx.LEFT | wx.RIGHT, border=16)

        # Destination (read-only info box)
        dest_box = wx.StaticBox(panel, label="Destination (fixed)")
        dest_box_sizer = wx.StaticBoxSizer(dest_box, wx.VERTICAL)

        dest_info = wx.TextCtrl(
            dest_box,
            value=self.destination_path,
            style=wx.TE_READONLY | wx.TE_MULTILINE,
        )
        dest_info.SetMinSize((-1, 44))
        dest_info.SetBackgroundColour(wx.Colour(245, 245, 247))
        dest_box_sizer.Add(dest_info, flag=wx.EXPAND | wx.ALL, border=10)

        dest_hint = wx.StaticText(
            dest_box,
            label=f"Photos copied to {self.destination_path}/<party_id>/<filename>",
        )
        dest_hint.SetForegroundColour(wx.Colour(120, 120, 120))
        dest_box_sizer.Add(dest_hint, flag=wx.LEFT | wx.RIGHT | wx.BOTTOM, border=10)

        sizer.Add(dest_box_sizer, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, border=16)

        # Control buttons
        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.start_button = wx.Button(panel, label="Start Watcher")
        self.start_button.SetBackgroundColour(wx.Colour(52, 199, 89))
        self.start_button.SetForegroundColour(wx.Colour(255, 255, 255))
        self.start_button.Bind(wx.EVT_BUTTON, self._on_start)

        self.stop_button = wx.Button(panel, label="Stop Watcher")
        self.stop_button.Disable()
        self.stop_button.Bind(wx.EVT_BUTTON, self._on_stop)

        self.status_text = wx.StaticText(panel, label="Ready")
        self.status_text.SetForegroundColour(wx.Colour(120, 120, 120))

        button_sizer.Add(self.start_button, flag=wx.RIGHT, border=8)
        button_sizer.Add(self.stop_button, flag=wx.RIGHT, border=8)
        button_sizer.AddStretchSpacer()
        button_sizer.Add(self.status_text, flag=wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(button_sizer, flag=wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, border=16)

        # Log
        log_label = wx.StaticText(panel, label="Log:")
        sizer.Add(log_label, flag=wx.LEFT | wx.RIGHT | wx.TOP, border=16)

        self.log_box = wx.TextCtrl(
            panel,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.HSCROLL,
        )
        self.log_box.SetFont(wx.Font(12, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        sizer.Add(self.log_box, proportion=1, flag=wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, border=16)

    def _on_choose_staging(self, event) -> None:
        dlg = wx.DirDialog(self, "Select Capture One export (staging) folder")
        if dlg.ShowModal() == wx.ID_OK:
            self.staging_path = dlg.GetPath()
            self.staging_text.SetValue(self.staging_path)
        dlg.Destroy()

    def _load_config(self) -> None:
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    config = json.load(f)
                self.staging_path = config.get("staging", "")
                self.staging_text.SetValue(self.staging_path)
            except Exception as e:
                self._log(f"Could not load config: {e}")

    def _save_config(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        config = {
            "staging": self.staging_path,
        }
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)

    def _log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] {message}\n"
        print(line.strip())
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line)
        wx.CallAfter(self.log_box.AppendText, line)

    def _on_start(self, event) -> None:
        if not self.staging_path:
            wx.MessageBox("Please select the staging folder.", "Missing folder", wx.OK | wx.ICON_WARNING)
            return

        staging = Path(self.staging_path)
        destination = Path(self.destination_path)

        if not staging.exists() or not staging.is_dir():
            wx.MessageBox(f"Folder does not exist:\n{staging}", "Invalid staging folder", wx.OK | wx.ICON_ERROR)
            return
        if not destination.exists() or not destination.is_dir():
            try:
                destination.mkdir(parents=True, exist_ok=True)
                self._log(f"Created destination folder: {destination}")
            except Exception as e:
                wx.MessageBox(
                    f"Could not create destination folder:\n{destination}\n\n{e}",
                    "Destination error",
                    wx.OK | wx.ICON_ERROR,
                )
                return

        self._save_config()
        state = load_state(destination)
        self._log(f"Starting watcher: {staging} -> {destination}/<party_id>/")

        threading.Thread(
            target=self._route_existing,
            args=(staging, destination, state),
            daemon=True,
        ).start()

        self.handler = WatcherHandler(destination, self._log, state)
        self.observer = Observer()
        self.observer.schedule(self.handler, str(staging), recursive=False)
        self.observer.start()

        self.start_button.Disable()
        self.stop_button.Enable()
        self.status_text.SetLabel("Watching")
        self.status_text.SetForegroundColour(wx.Colour(52, 199, 89))

    def _on_stop(self, event) -> None:
        if self.observer:
            self._log("Stopping watcher...")
            self.observer.stop()
            self.observer.join()
            self.observer = None
            self.handler = None

        self.start_button.Enable()
        self.stop_button.Disable()
        self.status_text.SetLabel("Stopped")
        self.status_text.SetForegroundColour(wx.Colour(255, 59, 48))
        self._log("Watcher stopped")

    def _route_existing(self, staging_path: Path, destination_base: Path, state: dict) -> None:
        for item in sorted(staging_path.iterdir()):
            route_file(item, destination_base, self._log, state)


class WatcherHandler(FileSystemEventHandler):
    def __init__(self, destination_base: Path, log_func, state: dict) -> None:
        self.destination_base = destination_base
        self._log = log_func
        self.state = state

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        time.sleep(0.5)
        route_file(Path(event.src_path), self.destination_base, self._log, self.state)

    def on_moved(self, event) -> None:
        if event.is_directory:
            return
        time.sleep(0.5)
        route_file(Path(event.dest_path), self.destination_base, self._log, self.state)


def _file_fingerprint(path: Path) -> dict:
    stat = path.stat()
    return {
        "size": stat.st_size,
        "mtime": stat.st_mtime,
    }


def route_file(staging_path: Path, destination_base: Path, log_func, state: dict) -> None:
    if not staging_path.is_file():
        return

    if staging_path.suffix.lower() not in {".jpg", ".jpeg"}:
        log_func(f"Skipping non-JPEG: {staging_path.name}")
        return

    party_id = extract_party_id(staging_path)
    if not party_id:
        log_func(f"No party keyword in {staging_path.name}, skipping")
        return

    source_key = str(staging_path.resolve())
    fingerprint = _file_fingerprint(staging_path)
    copied = state.get("copied", {})

    if source_key in copied:
        if copied[source_key].get("size") == fingerprint["size"] and copied[source_key].get("mtime") == fingerprint["mtime"]:
            log_func(f"Already copied: {staging_path.name}")
            return

    dest_dir = destination_base / party_id
    dest_dir.mkdir(parents=True, exist_ok=True)

    dest_path = dest_dir / staging_path.name
    counter = 1
    while dest_path.exists():
        stem = staging_path.stem
        suffix = staging_path.suffix
        dest_path = dest_dir / f"{stem}_{counter:03d}{suffix}"
        counter += 1

    try:
        shutil.copy2(staging_path, dest_path)
        copied[source_key] = {
            "size": fingerprint["size"],
            "mtime": fingerprint["mtime"],
            "destination": str(dest_path.resolve()),
            "copied_at": datetime.now().isoformat(),
        }
        save_state(destination_base, state)
        log_func(f"Copied {staging_path.name} -> {dest_path}")
    except Exception as e:
        log_func(f"Failed to copy {staging_path.name}: {e}")


def extract_party_id(path: Path) -> Optional[str]:
    try:
        info = IPTCInfo(str(path), force=True)
        keywords = info["keywords"] if "keywords" in info else []
        for kw in keywords:
            text = kw.decode("utf-8") if isinstance(kw, bytes) else str(kw)
            match = PARTY_KEYWORD_RE.match(text)
            if match:
                return match.group(1)
    except Exception as e:
        log_to_file(f"Could not read IPTC from {path}: {e}")
    return None


def log_to_file(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {message}"
    print(line)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> None:
    app = wx.App(False)
    frame = WatcherFrame()
    frame.Show()
    app.MainLoop()


if __name__ == "__main__":
    main()
