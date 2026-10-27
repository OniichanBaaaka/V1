"""Linkage and smooth co-launch between Bailong Desktop Pet and Codex Startup Animation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

MUTEX_NAME = "Global\\CodexStartupAnimationLauncher_Mutex"

def get_startup_animation_dir() -> Path:
    """Find the directory of codex-startup-animation."""
    candidates = [
        Path(r"D:\ChatGPT\codex-startup-animation"),
        Path(__file__).resolve().parent.parent.parent / "codex-startup-animation",
        Path(__file__).resolve().parent.parent / "codex-startup-animation",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "CodexStartupAnimation",
    ]
    for c in candidates:
        if c.is_dir() and ((c / "Native").is_dir() or (c / "animation.js").is_file() or (c / "index.html").is_file()):
            return c.resolve()
    return candidates[0]

def sync_settings_path() -> Path:
    return get_startup_animation_dir() / "sync-settings.json"

def sync_settings_js_path() -> Path:
    return get_startup_animation_dir() / "sync-settings.js"

def read_sync_settings() -> dict:
    try:
        p = sync_settings_path()
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"syncDesktopPet": False, "syncStartupAnimation": False}

def write_sync_settings(data: dict) -> bool:
    try:
        current = read_sync_settings()
        current.update(data)
        anim_dir = get_startup_animation_dir()
        anim_dir.mkdir(parents=True, exist_ok=True)
        
        # 1. Update sync-settings.json
        json_path = sync_settings_path()
        tmp_json = json_path.with_suffix(".tmp")
        tmp_json.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp_json, json_path)
        
        # 2. Update sync-settings.js for browser runtime
        js_path = sync_settings_js_path()
        tmp_js = js_path.with_suffix(".tmp")
        js_content = f"""(function(scope) {{
  'use strict';
  scope.SYNC_SETTINGS = {json.dumps(current, indent=2, ensure_ascii=False)};
}})(typeof window === 'undefined' ? globalThis : window);
"""
        tmp_js.write_text(js_content, encoding="utf-8")
        os.replace(tmp_js, js_path)
        return True
    except Exception:
        return False

def is_startup_animation_running() -> bool:
    """Check if Codex Startup Animation launcher or preview is currently active."""
    try:
        import psutil
        for proc in psutil.process_iter(["name", "cmdline"]):
            try:
                name = (proc.info.get("name") or "").lower()
                cmdline = " ".join(proc.info.get("cmdline") or []).lower()
                if "aemeath startup" in name or "previewlauncher" in cmdline:
                    return True
                if ("codex.exe" in name and "codex-startup-animation" in cmdline):
                    return True
                if "run-windows.mjs" in cmdline:
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except Exception:
        pass
    return False

def launch_startup_animation_smoothly() -> bool:
    """Launch startup-animation smoothly with lower CPU contention and loop guard."""
    if is_startup_animation_running():
        return False

    anim_dir = get_startup_animation_dir()
    if not anim_dir.is_dir():
        return False

    vbs_path = anim_dir / "Khởi động Codex.vbs"
    exe_path = anim_dir / "dist" / "Codex.exe"
    if not exe_path.is_file():
        exe_path = anim_dir / "Codex.exe"
    bat_path = anim_dir / "Khởi động Codex.bat"

    # Environment flag to prevent reverse re-triggering
    env = os.environ.copy()
    env["CODEX_LAUNCHED_FROM_PET"] = "1"

    # Flags for smooth non-blocking execution:
    # CREATE_NO_WINDOW = 0x08000000
    # BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
    creationflags = 0x08000000 | 0x00004000

    try:
        if vbs_path.is_file():
            wscript = Path(os.environ.get("SystemRoot", "C:\\Windows")) / "System32" / "wscript.exe"
            cmd = [str(wscript), str(vbs_path), "--from-desktop-pet"]
            subprocess.Popen(cmd, cwd=str(anim_dir), creationflags=creationflags, env=env)
            return True
        elif exe_path.is_file():
            cmd = [str(exe_path), "--from-desktop-pet"]
            subprocess.Popen(cmd, cwd=str(anim_dir), creationflags=creationflags, env=env)
            return True
        elif bat_path.is_file():
            cmd = ["cmd.exe", "/c", str(bat_path), "--from-desktop-pet"]
            subprocess.Popen(cmd, cwd=str(anim_dir), creationflags=creationflags, env=env)
            return True
    except Exception as ex:
        print(f"[startup_animation_link] Error launching animation: {ex}", file=sys.stderr)
        return False
    return False
