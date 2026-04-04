#!/usr/bin/env python3
"""
niri-anim-switcher — Animation switcher for niri + DMS Dank Material Shell
"""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Pango

import os
import re
import subprocess
import threading
import glob
import urllib.request
import shutil
import json
import signal
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any

REPO_URL = "https://github.com/jgarza9788/niri-animation-collection"
NIRI_CONFIG = os.path.expanduser("~/.config/niri/config.kdl")
ANIM_DIR_PRIMARY = os.path.expanduser("~/.config/niri/niri-animation-collection/animations")
ANIM_DIR_SECONDARY = os.path.expanduser("~/.config/niri/animations")

DEMO_BASE = "https://raw.githubusercontent.com/jgarza9788/niri-animation-collection/main/demos"

# Cache and state directories
CACHE_DIR = os.path.expanduser("~/.cache/niri-anim-switcher")
STATE_FILE = os.path.join(CACHE_DIR, "state.json")
BACKUP_DIR = os.path.expanduser("~/.config/niri/backups")

# Known animations from the collection with descriptions
KNOWN_ANIMATIONS = {
    "bloom": ("bloom", "Organic bloom effect"),
    "Blur": ("Blur", "Soft blur fade"),
    "chromatic_edge": ("chromatic_edge", "Chromatic edge bloom + hue shift"),
    "Dither-glitch": ("Dither-glitch", "Dither fade in, glitch out"),
    "energize_b_niri": ("energize_b_niri", "Burn-My-Windows Energize B style"),
    "fold-window": ("fold-window", "Window fold effect"),
    "glide": ("glide", "Smooth Apple-like glide"),
    "glitch_00": ("glitch_00", "Glitch effect v1"),
    "glitch_01": ("glitch_01", "Glitch animation preset"),
    "incinerate": ("incinerate", "Fire burn effect"),
    "mushroom": ("mushroom", "8-bit mushroom grow"),
    "pixelate": ("pixelate", "Pixel dissolve"),
    "pixel-sort": ("pixel-sort", "Pixel sort effect"),
    "pop-drop": ("pop-drop", "Pop and drop"),
    "prism_fold": ("prism_fold", "Full chromatic prism fold"),
    "ribbons": ("ribbons", "Ribbon unfurl"),
    "roll-drop": ("roll-drop", "Roll and drop"),
    "smoke": ("smoke", "Smoke dissipate"),
    "tv_crt": ("tv_crt", "CRT TV power on/off"),
}

CSS = """
* {
    font-family: 'JetBrains Mono', 'Fira Code', 'Monospace', monospace;
}

window {
    background-color: #0d1117;
    color: #e6edf3;
}

.header {
    background: linear-gradient(135deg, #161b22 0%, #0d1117 100%);
    border-bottom: 1px solid #30363d;
    padding: 16px 24px;
}

.title-label {
    color: #79c0ff;
    font-size: 20px;
    font-weight: bold;
    letter-spacing: 1px;
}

.subtitle-label {
    color: #8b949e;
    font-size: 11px;
    letter-spacing: 2px;
}

.status-bar {
    background-color: #161b22;
    border-top: 1px solid #30363d;
    padding: 8px 16px;
}

.status-label {
    color: #8b949e;
    font-size: 11px;
}

.status-ok {
    color: #3fb950;
}

.status-warn {
    color: #e3b341;
}

.status-err {
    color: #f85149;
}

.anim-list {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
}

.anim-row {
    padding: 10px 14px;
    border-bottom: 1px solid #21262d;
}

.anim-row:hover {
    background-color: #1c2128;
}

.anim-row:selected {
    background-color: #1f6feb;
}

.anim-name {
    font-weight: bold;
    font-size: 13px;
    color: #e6edf3;
}

.anim-desc {
    font-size: 11px;
    color: #8b949e;
}

.anim-badge {
    background-color: #21262d;
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 2px 8px;
    font-size: 10px;
    color: #8b949e;
}

.anim-badge-active {
    background-color: #0d419d;
    border-color: #1f6feb;
    color: #79c0ff;
}

.btn-primary {
    background-color: #238636;
    color: #ffffff;
    border: 1px solid #2ea043;
    border-radius: 6px;
    padding: 8px 20px;
    font-weight: bold;
    font-size: 13px;
}

.btn-primary:hover {
    background-color: #2ea043;
}

.btn-primary:disabled {
    background-color: #21262d;
    color: #484f58;
    border-color: #30363d;
}

.btn-secondary {
    background-color: #21262d;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 12px;
}

.btn-secondary:hover {
    background-color: #30363d;
    border-color: #8b949e;
}

.btn-danger {
    background-color: #21262d;
    color: #f85149;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 12px;
}

.btn-danger:hover {
    background-color: #2d1117;
    border-color: #f85149;
}

.section-label {
    color: #8b949e;
    font-size: 11px;
    letter-spacing: 1px;
    font-weight: bold;
}

.preview-box {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    min-height: 160px;
}

.preview-label {
    color: #484f58;
    font-size: 12px;
}

.current-include {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 12px;
    color: #79c0ff;
    font-family: monospace;
}

.separator {
    background-color: #30363d;
    min-height: 1px;
}

.clone-banner {
    background-color: #161b22;
    border: 1px solid #e3b341;
    border-radius: 6px;
    padding: 12px 16px;
    margin: 8px;
}

.clone-banner-label {
    color: #e3b341;
    font-size: 12px;
}

scrolledwindow {
    background-color: transparent;
}

.search-entry {
    background-color: #0d1117;
    border: 1px solid #30363d;
    border-radius: 6px;
    color: #e6edf3;
}

.progress-bar {
    background-color: #21262d;
    border-radius: 4px;
}

.progress-bar trough {
    background-color: #0d1117;
    border-radius: 4px;
    border: 1px solid #30363d;
}

.progress-bar progress {
    background-color: #1f6feb;
    border-radius: 3px;
}
"""


class ConfigBackup:
    """Handle configuration backups with rotation"""
    
    @staticmethod
    def create_backup(config_path: str) -> Tuple[bool, Optional[str]]:
        """Create a timestamped backup of the config file"""
        try:
            if not os.path.exists(config_path):
                return False, "Config file does not exist"
            
            os.makedirs(BACKUP_DIR, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"config.kdl.backup_{timestamp}"
            backup_path = os.path.join(BACKUP_DIR, backup_name)
            
            shutil.copy2(config_path, backup_path)
            
            # Rotate backups - keep only last 10
            ConfigBackup._rotate_backups()
            
            return True, backup_path
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def _rotate_backups(max_backups: int = 10):
        """Keep only the most recent N backups"""
        try:
            backups = sorted(glob.glob(os.path.join(BACKUP_DIR, "config.kdl.backup_*")))
            for old_backup in backups[:-max_backups]:
                os.remove(old_backup)
        except Exception:
            pass
    
    @staticmethod
    def restore_latest() -> Tuple[bool, str]:
        """Restore the most recent backup"""
        try:
            backups = sorted(glob.glob(os.path.join(BACKUP_DIR, "config.kdl.backup_*")))
            if not backups:
                return False, "No backups found"
            
            latest_backup = backups[-1]
            shutil.copy2(latest_backup, NIRI_CONFIG)
            return True, f"Restored from {os.path.basename(latest_backup)}"
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def list_backups() -> List[str]:
        """List available backups"""
        return sorted(glob.glob(os.path.join(BACKUP_DIR, "config.kdl.backup_*")))


class ConfigValidator:
    """Validate niri configuration before and after changes"""
    
    @staticmethod
    def validate_syntax(content: str) -> Tuple[bool, str]:
        """Basic KDL syntax validation"""
        try:
            # Check for balanced quotes
            if content.count('"') % 2 != 0:
                return False, "Unbalanced quotes detected"
            
            # Check for unmatched brackets/parentheses
            brackets = []
            for char in content:
                if char in '({[':
                    brackets.append(char)
                elif char in ')}]':
                    if not brackets:
                        return False, f"Unmatched closing bracket: {char}"
                    last = brackets.pop()
                    if (char == ')' and last != '(') or \
                       (char == '}' and last != '{') or \
                       (char == ']' and last != '['):
                        return False, f"Mismatched bracket: expected {last} but got {char}"
            
            if brackets:
                return False, f"Unclosed brackets: {''.join(brackets)}"
            
            return True, "Syntax valid"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    @staticmethod
    def test_reload() -> Tuple[bool, str]:
        """Test if niri can reload the config"""
        try:
            result = subprocess.run(
                ["niri", "msg", "action", "reload-config"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, "Config reload successful"
            else:
                return False, f"niri reload failed: {result.stderr}"
        except subprocess.TimeoutExpired:
            return False, "niri reload timeout"
        except FileNotFoundError:
            return False, "niri command not found (is niri running?)"
        except Exception as e:
            return False, f"Unexpected error: {str(e)}"


class StateManager:
    """Manage application state persistence"""
    
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.state = self._load_state()
    
    def _load_state(self) -> Dict[str, Any]:
        """Load state from JSON file"""
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {"last_selected": None, "window_size": [680, 560], "window_position": None}
    
    def _save_state(self):
        """Save state to JSON file"""
        try:
            with open(STATE_FILE, 'w') as f:
                json.dump(self.state, f, indent=2)
        except Exception:
            pass
    
    def get_last_selected(self) -> Optional[str]:
        """Get last selected animation name"""
        return self.state.get("last_selected")
    
    def set_last_selected(self, anim_name: str):
        """Set last selected animation name"""
        self.state["last_selected"] = anim_name
        self._save_state()
    
    def get_window_size(self) -> Tuple[int, int]:
        """Get saved window size"""
        size = self.state.get("window_size", [680, 560])
        return tuple(size)
    
    def set_window_size(self, width: int, height: int):
        """Save window size"""
        self.state["window_size"] = [width, height]
        self._save_state()
    
    def get_window_position(self) -> Optional[Tuple[int, int]]:
        """Get saved window position"""
        pos = self.state.get("window_position")
        return tuple(pos) if pos else None
    
    def set_window_position(self, x: int, y: int):
        """Save window position"""
        self.state["window_position"] = [x, y]
        self._save_state()


def get_current_animation(config_path: str) -> Optional[str]:
    """Parse config.kdl and return the current animation include path if any."""
    if not os.path.exists(config_path):
        return None
    try:
        with open(config_path, 'r') as f:
            content = f.read()
        
        # Validate syntax before parsing
        valid, _ = ConfigValidator.validate_syntax(content)
        if not valid:
            return None
        
        # Look for include lines pointing to animations
        pattern = r'include\s+"([^"]*animations[^"]*\.kdl)"'
        match = re.search(pattern, content)
        if match:
            return match.group(1)
    except Exception:
        pass
    return None


def scan_animations(anim_dirs: List[str]) -> List[Tuple[str, str]]:
    """Scan animation directories for .kdl files with deduplication."""
    found = {}
    for d in anim_dirs:
        if os.path.isdir(d):
            for f in sorted(glob.glob(os.path.join(d, "*.kdl"))):
                name = os.path.splitext(os.path.basename(f))[0]
                # Prefer primary directory over secondary
                if name not in found or d == ANIM_DIR_PRIMARY:
                    found[name] = (name, f)
    return list(found.values())


def set_animation(config_path: str, kdl_path: str) -> Tuple[bool, str]:
    """Update or insert the animation include line in config.kdl with validation."""
    if not os.path.exists(config_path):
        return False, f"Config not found: {config_path}"
    
    # Create backup before modification
    backup_ok, backup_msg = ConfigBackup.create_backup(config_path)
    if not backup_ok:
        return False, f"Backup failed: {backup_msg}"
    
    try:
        with open(config_path, 'r') as f:
            original_content = f.read()
        
        # Normalize path for include - use relative if inside ~/.config/niri
        niri_dir = os.path.expanduser("~/.config/niri")
        if kdl_path.startswith(niri_dir):
            include_path = os.path.relpath(kdl_path, niri_dir)
        else:
            include_path = kdl_path
        
        new_include = f'include "{include_path}"'
        
        pattern = r'include\s+"[^"]*animations[^"]*\.kdl"'
        if re.search(pattern, original_content):
            new_content = re.sub(pattern, new_include, original_content)
        else:
            # Append before last line or at end
            new_content = original_content.rstrip() + f"\n\n// niri-animation-switcher\n{new_include}\n"
        
        # Validate new content
        valid, validation_msg = ConfigValidator.validate_syntax(new_content)
        if not valid:
            return False, f"Invalid config would be created: {validation_msg}"
        
        with open(config_path, 'w') as f:
            f.write(new_content)
        
        return True, include_path
    except Exception as e:
        # Attempt to restore from backup
        ConfigBackup.restore_latest()
        return False, str(e)


def disable_animation(config_path: str) -> Tuple[bool, str]:
    """Comment out animation include lines with backup."""
    if not os.path.exists(config_path):
        return False, "Config not found"
    
    # Create backup before modification
    backup_ok, backup_msg = ConfigBackup.create_backup(config_path)
    if not backup_ok:
        return False, f"Backup failed: {backup_msg}"
    
    try:
        with open(config_path, 'r') as f:
            content = f.read()
        
        pattern = r'(include\s+"[^"]*animations[^"]*\.kdl")'
        new_content = re.sub(pattern, r'// \1', content)
        
        # Validate new content
        valid, validation_msg = ConfigValidator.validate_syntax(new_content)
        if not valid:
            return False, f"Invalid config would be created: {validation_msg}"
        
        with open(config_path, 'w') as f:
            f.write(new_content)
        
        return True, "Animation disabled"
    except Exception as e:
        # Attempt to restore from backup
        ConfigBackup.restore_latest()
        return False, str(e)


def reload_niri_config() -> Tuple[bool, str]:
    """Reload niri configuration with retry logic"""
    for attempt in range(3):
        try:
            result = subprocess.run(
                ["niri", "msg", "action", "reload-config"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, "niri config reloaded"
            else:
                if attempt == 2:
                    return False, f"niri reload failed after 3 attempts: {result.stderr}"
        except subprocess.TimeoutExpired:
            if attempt == 2:
                return False, "niri reload timeout - check if niri is responding"
        except FileNotFoundError:
            return False, "niri command not found (is niri installed and running?)"
        except Exception as e:
            if attempt == 2:
                return False, f"Unexpected error: {str(e)}"
        
        # Wait before retry
        GLib.usleep(500000)  # 0.5 seconds
    
    return False, "Unknown error reloading niri"


class PreviewCache:
    """Handle preview image caching and async loading"""
    
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self._cache = {}
        self._loading = set()
    
    def get_preview_path(self, anim_name: str) -> Optional[str]:
        """Get cached preview path if exists"""
        # Check for exact match
        gif_path = os.path.join(CACHE_DIR, f"{anim_name}.gif")
        if os.path.exists(gif_path):
            return gif_path
        
        # Check for lowercase version
        gif_path_lower = os.path.join(CACHE_DIR, f"{anim_name.lower()}.gif")
        if os.path.exists(gif_path_lower):
            return gif_path_lower
        
        # Check local demos directory
        local_gif = os.path.join(ANIM_DIR_PRIMARY.replace("animations", "demos"), f"{anim_name}.gif")
        if os.path.exists(local_gif):
            return local_gif
        
        local_gif_lower = os.path.join(ANIM_DIR_PRIMARY.replace("animations", "demos"), f"{anim_name.lower()}.gif")
        if os.path.exists(local_gif_lower):
            return local_gif_lower
        
        return None
    
    def load_async(self, anim_name: str, callback):
        """Load preview asynchronously"""
        if anim_name in self._loading:
            return
        
        def load_thread():
            self._loading.add(anim_name)
            try:
                # Try cache first
                cached = self.get_preview_path(anim_name)
                if cached:
                    GLib.idle_add(callback, cached)
                    return
                
                # Attempt to download
                url = f"{DEMO_BASE}/{anim_name}.gif"
                download_path = os.path.join(CACHE_DIR, f"{anim_name}.gif")
                
                try:
                    urllib.request.urlretrieve(url, download_path)
                    GLib.idle_add(callback, download_path)
                except Exception:
                    # Download failed
                    GLib.idle_add(callback, None)
            finally:
                self._loading.discard(anim_name)
        
        threading.Thread(target=load_thread, daemon=True).start()


class AnimRow(Gtk.ListBoxRow):
    def __init__(self, name: str, path: str, is_active: bool = False):
        super().__init__()
        self.anim_name = name
        self.anim_path = path

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(14)
        box.set_margin_end(14)
        self.get_style_context().add_class("anim-row")

        # Icon
        icon_label = Gtk.Label()
        desc_info = KNOWN_ANIMATIONS.get(name, None)
        icon = "✨" if desc_info else "📄"
        icon_label.set_text(icon)
        icon_label.set_width_chars(2)
        box.pack_start(icon_label, False, False, 0)

        # Name + description
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        name_lbl = Gtk.Label(label=name)
        name_lbl.set_xalign(0)
        name_lbl.get_style_context().add_class("anim-name")
        vbox.pack_start(name_lbl, False, False, 0)

        desc = desc_info[1] if desc_info else os.path.basename(path)
        desc_lbl = Gtk.Label(label=desc)
        desc_lbl.set_xalign(0)
        desc_lbl.get_style_context().add_class("anim-desc")
        vbox.pack_start(desc_lbl, False, False, 0)

        box.pack_start(vbox, True, True, 0)

        # Badge
        badge = Gtk.Label(label="ACTIVE" if is_active else "")
        badge.get_style_context().add_class("anim-badge")
        if is_active:
            badge.get_style_context().add_class("anim-badge-active")
        box.pack_end(badge, False, False, 0)

        self.add(box)
        self._badge = badge

    def set_active(self, active: bool):
        """Update active state badge"""
        ctx = self._badge.get_style_context()
        if active:
            self._badge.set_text("ACTIVE")
            ctx.add_class("anim-badge-active")
        else:
            self._badge.set_text("")
            ctx.remove_class("anim-badge-active")


class NiriAnimSwitcher(Gtk.Window):
    def __init__(self):
        super().__init__(title="Niri Animation Switcher")
        
        # Initialize managers
        self.state_manager = StateManager()
        self.preview_cache = PreviewCache()
        
        # Set window properties
        width, height = self.state_manager.get_window_size()
        self.set_default_size(width, height)
        self.set_resizable(True)
        
        # Restore window position if available
        pos = self.state_manager.get_window_position()
        if pos:
            self.move(pos[0], pos[1])
        
        self._current_path = None
        self._animations = []
        self._rows = []
        self._filtered_rows = []
        self._is_reloading = False
        self._pending_reload = None

        # CSS
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self._build_ui()
        self._setup_accelerators()
        self._refresh()
        
        # Connect window events
        self.connect("destroy", self._on_destroy)
        self.connect("configure-event", self._on_configure)

    def _setup_accelerators(self):
        """Setup keyboard shortcuts using accel group properly"""
        accel_group = Gtk.AccelGroup()
        self.add_accel_group(accel_group)
        
        # Define accelerator keys and their handlers
        # Format: (key, modifiers, handler)
        accelerators = [
            (Gdk.KEY_r, Gdk.ModifierType.CONTROL_MASK, self._refresh),
            (Gdk.KEY_f, Gdk.ModifierType.CONTROL_MASK, self._focus_search),
            (Gdk.KEY_d, Gdk.ModifierType.CONTROL_MASK, lambda: self._on_disable(None)),
            (Gdk.KEY_Escape, Gdk.ModifierType(0), self._clear_search),
            (Gdk.KEY_Return, Gdk.ModifierType.CONTROL_MASK, lambda: self._on_apply(None)),
            (Gdk.KEY_F5, Gdk.ModifierType(0), self._refresh),  # F5 to refresh
        ]
        
        for key, mod, handler in accelerators:
            accel_group.connect(key, mod, Gtk.AccelFlags.VISIBLE, handler)
    
    def _focus_search(self):
        """Focus the search entry"""
        self._search_entry.grab_focus()
    
    def _clear_search(self):
        """Clear search entry text"""
        self._search_entry.set_text("")

    def _build_ui(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(outer)

        # ── Header ──────────────────────────────────────────────────────
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header.get_style_context().add_class("header")
        header.set_margin_bottom(0)

        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label(label="⚡ NIRI ANIMATION SWITCHER")
        title.get_style_context().add_class("title-label")
        title.set_xalign(0)
        subtitle = Gtk.Label(label="DMS DANK MATERIAL SHELL · NIRI + WAYLAND")
        subtitle.get_style_context().add_class("subtitle-label")
        subtitle.set_xalign(0)
        title_box.pack_start(title, False, False, 0)
        title_box.pack_start(subtitle, False, False, 0)
        header.pack_start(title_box, True, True, 0)

        # Button box
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        
        backup_btn = Gtk.Button(label="💾 Backup")
        backup_btn.get_style_context().add_class("btn-secondary")
        backup_btn.set_tooltip_text("Create a backup of current config")
        backup_btn.connect("clicked", self._on_backup)
        btn_box.pack_end(backup_btn, False, False, 0)
        
        refresh_btn = Gtk.Button(label="↻ Refresh")
        refresh_btn.get_style_context().add_class("btn-secondary")
        refresh_btn.set_tooltip_text("Refresh animation list (Ctrl+R / F5)")
        refresh_btn.connect("clicked", lambda _: self._refresh())
        btn_box.pack_end(refresh_btn, False, False, 0)
        
        header.pack_end(btn_box, False, False, 0)

        outer.pack_start(header, False, False, 0)

        # ── Clone Banner (shown when repo not found) ──────────────────
        self._clone_banner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._clone_banner.set_no_show_all(True)

        banner_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        banner_inner.get_style_context().add_class("clone-banner")
        banner_lbl = Gtk.Label(
            label="⚠  Animation collection not found. Clone the repo first.")
        banner_lbl.get_style_context().add_class("clone-banner-label")
        banner_lbl.set_xalign(0)
        banner_inner.pack_start(banner_lbl, True, True, 0)
        self._clone_status = Gtk.Label(label="")
        self._clone_status.get_style_context().add_class("clone-banner-label")
        banner_inner.pack_start(self._clone_status, False, False, 0)
        clone_btn = Gtk.Button(label="⬇ Clone Repo")
        clone_btn.get_style_context().add_class("btn-secondary")
        clone_btn.set_tooltip_text("Clone animation collection from GitHub")
        clone_btn.connect("clicked", self._on_clone)
        banner_inner.pack_end(clone_btn, False, False, 0)
        self._clone_banner.pack_start(banner_inner, False, False, 0)
        outer.pack_start(self._clone_banner, False, False, 0)

        # ── Main area ────────────────────────────────────────────────
        main = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        outer.pack_start(main, True, True, 0)

        # Left: animation list
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        left.set_margin_top(16)
        left.set_margin_start(16)
        left.set_margin_bottom(16)
        left.set_margin_end(8)

        # Search entry
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Filter animations... (Ctrl+F)")
        self._search_entry.get_style_context().add_class("search-entry")
        self._search_entry.connect("search-changed", self._on_search)
        search_box.pack_start(self._search_entry, True, True, 0)
        
        # Animation count label
        self._anim_count_label = Gtk.Label(label="0 animations")
        self._anim_count_label.get_style_context().add_class("section-label")
        search_box.pack_start(self._anim_count_label, False, False, 0)
        
        left.pack_start(search_box, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_width(280)

        self._listbox = Gtk.ListBox()
        self._listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._listbox.get_style_context().add_class("anim-list")
        self._listbox.connect("row-selected", self._on_row_selected)
        scroll.add(self._listbox)
        left.pack_start(scroll, True, True, 0)

        main.pack_start(left, False, False, 0)

        # Right: details + actions
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        right.set_margin_top(16)
        right.set_margin_start(8)
        right.set_margin_bottom(16)
        right.set_margin_end(16)

        # Current config
        cur_lbl = Gtk.Label(label="CURRENT INCLUDE")
        cur_lbl.get_style_context().add_class("section-label")
        cur_lbl.set_xalign(0)
        right.pack_start(cur_lbl, False, False, 0)

        self._current_lbl = Gtk.Label(label='no animation include found')
        self._current_lbl.get_style_context().add_class("current-include")
        self._current_lbl.set_xalign(0)
        self._current_lbl.set_line_wrap(True)
        self._current_lbl.set_line_wrap_mode(Pango.WrapMode.CHAR)
        right.pack_start(self._current_lbl, False, False, 0)

        # Preview
        prev_lbl = Gtk.Label(label="PREVIEW")
        prev_lbl.get_style_context().add_class("section-label")
        prev_lbl.set_xalign(0)
        right.pack_start(prev_lbl, False, False, 0)

        self._preview_box = Gtk.Box()
        self._preview_box.get_style_context().add_class("preview-box")
        self._preview_box.set_halign(Gtk.Align.FILL)
        self._preview_box.set_valign(Gtk.Align.FILL)

        self._preview_label = Gtk.Label(label="Select an animation\nto see the preview")
        self._preview_label.get_style_context().add_class("preview-label")
        self._preview_label.set_justify(Gtk.Justification.CENTER)
        self._preview_box.set_center_widget(self._preview_label)

        self._preview_img = Gtk.Image()
        self._preview_img.set_no_show_all(True)
        self._preview_box.add(self._preview_img)

        right.pack_start(self._preview_box, True, True, 0)

        # Action buttons
        sep = Gtk.Separator()
        sep.get_style_context().add_class("separator")
        right.pack_start(sep, False, False, 4)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        self._apply_btn = Gtk.Button(label="⚡ Apply Animation")
        self._apply_btn.get_style_context().add_class("btn-primary")
        self._apply_btn.set_tooltip_text("Apply selected animation and reload niri (Ctrl+Enter)")
        self._apply_btn.connect("clicked", self._on_apply)
        self._apply_btn.set_sensitive(False)
        btn_row.pack_start(self._apply_btn, True, True, 0)

        self._disable_btn = Gtk.Button(label="✕ Disable")
        self._disable_btn.get_style_context().add_class("btn-danger")
        self._disable_btn.set_tooltip_text("Disable all animations (Ctrl+D)")
        self._disable_btn.connect("clicked", self._on_disable)
        btn_row.pack_start(self._disable_btn, False, False, 0)

        right.pack_start(btn_row, False, False, 0)

        # Additional buttons row
        btn_row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        
        restore_btn = Gtk.Button(label="↺ Restore Backup")
        restore_btn.get_style_context().add_class("btn-secondary")
        restore_btn.set_tooltip_text("Restore from latest backup")
        restore_btn.connect("clicked", self._on_restore)
        btn_row2.pack_start(restore_btn, True, True, 0)
        
        open_btn = Gtk.Button(label="📂 Open Config Dir")
        open_btn.get_style_context().add_class("btn-secondary")
        open_btn.set_tooltip_text("Open niri configuration directory")
        open_btn.connect("clicked", self._on_open_dir)
        btn_row2.pack_start(open_btn, True, True, 0)
        
        right.pack_start(btn_row2, False, False, 0)

        main.pack_start(right, True, True, 0)

        # ── Status bar ──────────────────────────────────────────────
        status_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        status_bar.get_style_context().add_class("status-bar")

        self._status_lbl = Gtk.Label(label="Ready")
        self._status_lbl.get_style_context().add_class("status-label")
        self._status_lbl.set_xalign(0)
        status_bar.pack_start(self._status_lbl, True, True, 0)
        
        # Spinner for long operations
        self._spinner = Gtk.Spinner()
        status_bar.pack_start(self._spinner, False, False, 0)

        # Shortcut hint
        shortcut_hint = Gtk.Label(label="⌨ Ctrl+R | Ctrl+F | Ctrl+D | Esc")
        shortcut_hint.get_style_context().add_class("status-label")
        status_bar.pack_end(shortcut_hint, False, False, 0)

        cfg_lbl = Gtk.Label(label=NIRI_CONFIG.replace(os.path.expanduser("~"), "~"))
        cfg_lbl.get_style_context().add_class("status-label")
        status_bar.pack_end(cfg_lbl, False, False, 0)

        outer.pack_end(status_bar, False, False, 0)

        self.show_all()

    def _on_search(self, entry):
        """Filter animations based on search text"""
        search_text = entry.get_text().lower()
        
        for row in self._rows:
            if search_text in row.anim_name.lower():
                row.show()
            else:
                row.hide()
        
        # Update visible count
        visible = sum(1 for row in self._rows if row.get_visible())
        self._anim_count_label.set_text(f"{visible} animations")
        
        # Clear selection if current is hidden
        selected = self._listbox.get_selected_row()
        if selected and not selected.get_visible():
            self._listbox.unselect_all()
            self._apply_btn.set_sensitive(False)

    def _refresh(self, *args):
        """Refresh animation list with error handling"""
        if self._is_reloading:
            self._set_status("Already refreshing...", "warn")
            return
        
        self._is_reloading = True
        self._spinner.start()
        self._set_status("Scanning for animations...", "warn")
        
        def refresh_thread():
            try:
                # Check for collection
                has_collection = os.path.isdir(ANIM_DIR_PRIMARY)
                
                # Scan animations
                anims = scan_animations([ANIM_DIR_PRIMARY, ANIM_DIR_SECONDARY])
                
                # Get current
                current = get_current_animation(NIRI_CONFIG)
                
                GLib.idle_add(self._update_ui, has_collection, current, anims)
            except Exception as e:
                GLib.idle_add(self._refresh_error, str(e))
        
        threading.Thread(target=refresh_thread, daemon=True).start()
    
    def _update_ui(self, has_collection: bool, current: Optional[str], anims: List[Tuple[str, str]]):
        """Update UI after refresh"""
        if has_collection:
            self._clone_banner.hide()
        else:
            self._clone_banner.show()
        
        self._current_path = current
        
        if current:
            self._current_lbl.set_text(f'include "{current}"')
            self._current_lbl.get_style_context().add_class("status-ok")
        else:
            self._current_lbl.set_text("no animation include found")
            self._current_lbl.get_style_context().remove_class("status-ok")
        
        # Clear list
        for child in self._listbox.get_children():
            self._listbox.remove(child)
        self._rows.clear()
        self._animations = anims
        
        for name, path in anims:
            is_active = current and (
                name in (current or "") or
                os.path.basename(path).replace(".kdl", "") in (current or "")
            )
            row = AnimRow(name, path, is_active)
            self._listbox.add(row)
            self._rows.append(row)
        
        self._listbox.show_all()
        
        # Apply search filter
        self._on_search(self._search_entry)
        
        count = len(anims)
        if count:
            self._set_status(f"Found {count} animation(s)", "ok")
        else:
            self._set_status("No animations found — clone the collection or add .kdl files", "warn")
        
        # Restore last selection if available
        last_selected = self.state_manager.get_last_selected()
        if last_selected:
            for row in self._rows:
                if row.anim_name == last_selected:
                    self._listbox.select_row(row)
                    break
        
        self._is_reloading = False
        self._spinner.stop()
    
    def _refresh_error(self, error_msg: str):
        """Handle refresh errors"""
        self._set_status(f"Refresh error: {error_msg}", "err")
        self._is_reloading = False
        self._spinner.stop()

    def _on_row_selected(self, listbox: Gtk.ListBox, row: Optional[AnimRow]):
        """Handle row selection with async preview loading"""
        if row is None:
            self._apply_btn.set_sensitive(False)
            return
        
        self._apply_btn.set_sensitive(True)
        name = row.anim_name
        
        # Save last selection
        self.state_manager.set_last_selected(name)
        
        # Show loading indicator
        self._preview_label.set_text(f"Loading preview for\n{name}...")
        self._preview_label.show()
        self._preview_img.hide()
        
        # Load preview asynchronously
        def on_preview_loaded(path: Optional[str]):
            if path:
                self._load_preview(path)
            else:
                self._preview_label.set_text(f"No preview available for\n{name}")
                self._preview_label.show()
        
        self.preview_cache.load_async(name, on_preview_loaded)

    def _load_preview(self, path: str):
        """Load preview image from file"""
        try:
            # Validate file size to prevent memory issues
            file_size = os.path.getsize(path)
            if file_size > 10 * 1024 * 1024:  # 10MB limit
                self._preview_label.set_text("Preview too large to display")
                self._preview_label.show()
                return
            
            anim = GdkPixbuf.PixbufAnimation.new_from_file(path)
            self._preview_img.set_from_animation(anim)
            self._preview_img.show()
            self._preview_label.hide()
        except Exception as e:
            self._preview_label.set_text(f"Preview unavailable\n({str(e)[:30]})")
            self._preview_img.hide()
            self._preview_label.show()

    def _on_apply(self, _):
        """Apply selected animation with validation"""
        row = self._listbox.get_selected_row()
        if not row:
            return
        
        # Disable buttons during operation
        self._apply_btn.set_sensitive(False)
        self._disable_btn.set_sensitive(False)
        self._spinner.start()
        self._set_status(f"Applying {row.anim_name}...", "warn")
        
        def apply_thread():
            try:
                # Set animation
                ok, result = set_animation(NIRI_CONFIG, row.anim_path)
                
                if not ok:
                    GLib.idle_add(self._apply_error, result)
                    return
                
                # Reload niri config
                reload_ok, reload_msg = reload_niri_config()
                
                GLib.idle_add(self._apply_success, row, result, reload_ok, reload_msg)
            except Exception as e:
                GLib.idle_add(self._apply_error, str(e))
        
        threading.Thread(target=apply_thread, daemon=True).start()
    
    def _apply_success(self, row: AnimRow, include_path: str, reload_ok: bool, reload_msg: str):
        """Handle successful application"""
        self._set_status(f"Applied: {include_path} - {reload_msg}", "ok" if reload_ok else "warn")
        self._current_lbl.set_text(f'include "{include_path}"')
        
        # Update badges
        for r in self._rows:
            r.set_active(r.anim_name == row.anim_name)
        
        # Re-enable buttons
        self._apply_btn.set_sensitive(True)
        self._disable_btn.set_sensitive(True)
        self._spinner.stop()
    
    def _apply_error(self, error_msg: str):
        """Handle application error"""
        self._set_status(f"Error: {error_msg}", "err")
        self._apply_btn.set_sensitive(True)
        self._disable_btn.set_sensitive(True)
        self._spinner.stop()

    def _on_disable(self, _):
        """Disable animations with validation"""
        self._disable_btn.set_sensitive(False)
        self._apply_btn.set_sensitive(False)
        self._spinner.start()
        self._set_status("Disabling animations...", "warn")
        
        def disable_thread():
            try:
                ok, msg = disable_animation(NIRI_CONFIG)
                
                if not ok:
                    GLib.idle_add(self._disable_error, msg)
                    return
                
                # Reload niri config
                reload_ok, reload_msg = reload_niri_config()
                
                GLib.idle_add(self._disable_success, msg, reload_ok, reload_msg)
            except Exception as e:
                GLib.idle_add(self._disable_error, str(e))
        
        threading.Thread(target=disable_thread, daemon=True).start()
    
    def _disable_success(self, msg: str, reload_ok: bool, reload_msg: str):
        """Handle successful disable"""
        self._set_status(f"{msg} - {reload_msg}", "warn" if reload_ok else "err")
        self._current_lbl.set_text("no animation include found")
        
        for r in self._rows:
            r.set_active(False)
        
        self._disable_btn.set_sensitive(True)
        self._apply_btn.set_sensitive(True)
        self._spinner.stop()
    
    def _disable_error(self, error_msg: str):
        """Handle disable error"""
        self._set_status(f"Error: {error_msg}", "err")
        self._disable_btn.set_sensitive(True)
        self._apply_btn.set_sensitive(True)
        self._spinner.stop()
    
    def _on_backup(self, _):
        """Create manual backup"""
        ok, msg = ConfigBackup.create_backup(NIRI_CONFIG)
        if ok:
            self._set_status(f"Backup created: {os.path.basename(msg)}", "ok")
        else:
            self._set_status(f"Backup failed: {msg}", "err")
    
    def _on_restore(self, _):
        """Restore from latest backup with confirmation dialog"""
        dialog = Gtk.MessageDialog(
            parent=self,
            flags=Gtk.DialogFlags.MODAL,
            type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO,
            message_format="Restore from backup?"
        )
        dialog.format_secondary_text(
            "This will replace your current configuration with the latest backup.\n"
            "Your current config will be backed up first."
        )
        
        response = dialog.run()
        dialog.destroy()
        
        if response == Gtk.ResponseType.YES:
            # Create backup of current state first
            ConfigBackup.create_backup(NIRI_CONFIG)
            
            # Restore latest
            ok, msg = ConfigBackup.restore_latest()
            if ok:
                self._set_status(msg, "ok")
                self._refresh()
                
                # Reload niri
                reload_ok, reload_msg = reload_niri_config()
                if not reload_ok:
                    self._set_status(f"Config restored but reload failed: {reload_msg}", "warn")
            else:
                self._set_status(f"Restore failed: {msg}", "err")
    
    def _on_open_dir(self, _):
        """Open config directory safely"""
        try:
            config_dir = os.path.expanduser("~/.config/niri")
            if os.path.exists(config_dir):
                subprocess.Popen(["xdg-open", config_dir])
            else:
                self._set_status("Config directory does not exist", "err")
        except Exception as e:
            self._set_status(f"Cannot open directory: {str(e)}", "err")

    def _on_clone(self, btn: Gtk.Button):
        """Clone repository with progress indication"""
        btn.set_sensitive(False)
        self._clone_status.set_text("Cloning...")
        self._spinner.start()
        threading.Thread(target=self._do_clone, daemon=True).start()

    def _do_clone(self):
        """Clone repository in background thread"""
        niri_dir = os.path.expanduser("~/.config/niri")
        dest = os.path.join(niri_dir, "niri-animation-collection")
        
        try:
            # Remove existing directory if corrupted
            if os.path.exists(dest):
                shutil.rmtree(dest)
            
            result = subprocess.run(
                ["git", "clone", "--depth=1", REPO_URL, dest],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                GLib.idle_add(self._clone_done, True, None)
            else:
                GLib.idle_add(self._clone_done, False, result.stderr)
        except subprocess.TimeoutExpired:
            GLib.idle_add(self._clone_done, False, "Clone timeout (network issue?)")
        except Exception as e:
            GLib.idle_add(self._clone_done, False, str(e))

    def _clone_done(self, ok: bool, err: Optional[str] = None):
        """Handle clone completion"""
        self._spinner.stop()
        if ok:
            self._clone_status.set_text("✓ Done!")
            self._set_status("Repository cloned successfully", "ok")
            GLib.timeout_add(1500, self._refresh)
        else:
            self._clone_status.set_text(f"✗ Failed")
            self._set_status(f"Clone failed: {err[:60] if err else 'unknown'}", "err")
            # Re-enable clone button
            for child in self._clone_banner.get_children():
                if isinstance(child, Gtk.Box):
                    for btn in child.get_children():
                        if isinstance(btn, Gtk.Button) and btn.get_label() == "⬇ Clone Repo":
                            btn.set_sensitive(True)
        return False

    def _set_status(self, msg: str, level: str = "ok"):
        """Set status bar message with styling"""
        self._status_lbl.set_text(msg)
        ctx = self._status_lbl.get_style_context()
        for cls in ["status-ok", "status-warn", "status-err"]:
            ctx.remove_class(cls)
        ctx.add_class(f"status-{level}")
    
    def _on_configure(self, widget, event):
        """Save window position and size on change"""
        self.state_manager.set_window_size(event.width, event.height)
        self.state_manager.set_window_position(event.x, event.y)
    
    def _on_destroy(self, widget):
        """Clean up on exit"""
        # Ensure any pending operations are completed
        self._is_reloading = False
        Gtk.main_quit()


def setup_crash_recovery():
    """Set up signal handlers for graceful crash recovery"""
    def signal_handler(signum, frame):
        print(f"\nSignal {signum} received, attempting recovery...")
        # Attempt to restore last known good config
        ok, msg = ConfigBackup.restore_latest()
        if ok:
            print(f"Recovery: {msg}")
        else:
            print(f"Recovery failed: {msg}")
        sys.exit(1)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


if __name__ == "__main__":
    # Setup crash recovery
    setup_crash_recovery()
    
    # Ensure required directories exist
    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    
    win = NiriAnimSwitcher()
    win.show_all()
    Gtk.main()