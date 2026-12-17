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

def is_codex_or_chatgpt_running() -> bool:
    """Check if Codex or ChatGPT process is currently running (including background/tray)."""
    try:
        import psutil
        for p in psutil.process_iter(['name', 'exe']):
            try:
                name = (p.info.get('name') or '').lower()
                if name in ('codex.exe', 'chatgpt.exe'):
                    exe = (p.info.get('exe') or '').lower()
                    if 'codex-startup-animation' in exe:
                        continue
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                continue
    except Exception:
        pass
    return False

def get_running_codex_pids() -> set[int]:
    """Get PIDs of currently running Codex or ChatGPT processes."""
    pids: set[int] = set()
    try:
        import psutil
        for p in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                name = (p.info.get('name') or '').lower()
                if name in ('codex.exe', 'chatgpt.exe'):
                    exe = (p.info.get('exe') or '').lower()
                    if 'codex-startup-animation' in exe:
                        continue
                    pids.add(p.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                continue
    except Exception:
        pass
    return pids

def find_codex_window(pids: set[int] | None = None) -> int | None:
    """Find a real, visible top-level window belonging to Codex/ChatGPT."""
    if sys.platform != 'win32':
        return None
    if pids is None:
        pids = get_running_codex_pids()
    if not pids:
        return None

    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32

        candidates = []
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def enum_cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd) or user32.IsHungAppWindow(hwnd):
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in pids:
                buff = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buff, 256)
                title = buff.value.strip()
                if title and title not in ("Default IME", "MSCTFIME UI"):
                    rect = wintypes.RECT()
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    w = rect.right - rect.left
                    h = rect.bottom - rect.top
                    if w > 100 and h > 100:
                        candidates.append(hwnd)
            return True

        proc = WNDENUMPROC(enum_cb)
        user32.EnumWindows(proc, 0)
        if candidates:
            return candidates[0]
    except Exception:
        pass
    return None

def bring_window_to_front(hwnd: int) -> bool:
    """Restore and bring a window HWND to foreground safely without key simulation or thread hijacking."""
    if not hwnd or sys.platform != 'win32':
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        SW_RESTORE = 9
        SW_SHOW = 5
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(hwnd, SW_SHOW)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False

def activate_running_codex() -> bool:
    """If Codex/ChatGPT already has an active visible window, bring it directly to front."""
    pids = get_running_codex_pids()
    if not pids:
        return False

    hwnd = find_codex_window(pids)
    if hwnd and bring_window_to_front(hwnd):
        return True

    # Try waking up tray / background window via URI protocol or shell package
    for uri in ('codex://', 'chatgpt://', 'shell:AppsFolder\\OpenAI.Codex_2p2nqsd0c76g0!App'):
        try:
            os.startfile(uri)
            break
        except OSError:
            pass

    # Wait briefly up to 600ms for a real visible window to present
    for _ in range(6):
        time.sleep(0.1)
        hwnd = find_codex_window(pids)
        if hwnd and bring_window_to_front(hwnd):
            return True

    return False

def launch_startup_animation(from_pet: bool = False, restart: bool = False) -> bool:
    """Launch Codex Startup Animation cleanly without suppressing GUI presentation."""
    anim_dir = get_startup_animation_dir()
    if not anim_dir.is_dir():
        return False

    env = os.environ.copy()
    if from_pet:
        env["CODEX_LAUNCHED_FROM_PET"] = "1"

    extra_args = []
    if from_pet:
        extra_args.append("--from-desktop-pet")
    if restart:
        extra_args.append("--restart")

    # 1. Prefer Khoi dong Codex.vbs via wscript (standard user entry point)
    for vbs_name in ("Khoi dong Codex.vbs", "Khởi động Codex.vbs"):
        vbs = anim_dir / vbs_name
        if vbs.is_file():
            try:
                wscript = Path(os.environ.get("SystemRoot", "C:\\Windows")) / "System32" / "wscript.exe"
                cmd = [str(wscript), str(vbs)] + extra_args
                subprocess.Popen(cmd, cwd=str(anim_dir), env=env)
                return True
            except Exception:
                pass

    # 2. Prefer dist/Codex.exe directly
    for exe_name in ("dist/Codex.exe", "Codex.exe"):
        exe = anim_dir / exe_name
        if exe.is_file():
            try:
                subprocess.Popen([str(exe)] + extra_args, cwd=str(anim_dir), env=env)
                return True
            except Exception:
                pass

    # 3. Fallback: Node.js runner directly
    mjs = anim_dir / "extension" / "run-windows.mjs"
    if mjs.is_file():
        try:
            cmd = ["node", str(mjs)] + extra_args
            subprocess.Popen(cmd, cwd=str(anim_dir), env=env)
            return True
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

    env = os.environ.copy()
    env["CODEX_LAUNCHED_FROM_PET"] = "1"
    creationflags = 0x08000000 | 0x00004000

    vbs = anim_dir / "Khoi dong Codex.vbs"
    if vbs.is_file():
        try:
            wscript = Path(os.environ.get("SystemRoot", "C:\\Windows")) / "System32" / "wscript.exe"
            cmd = [str(wscript), str(vbs), "--from-desktop-pet"]
            subprocess.Popen(cmd, cwd=str(anim_dir), creationflags=creationflags, env=env)
            return True
        except Exception:
            pass

    cand = anim_dir / "dist" / "Codex.exe"
    if cand.is_file():
        try:
            cmd = [str(cand), "--from-desktop-pet"]
            subprocess.Popen(cmd, cwd=str(anim_dir), creationflags=creationflags, env=env)
            return True
        except Exception:
            pass

    return False
