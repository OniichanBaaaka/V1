import os
import shutil
from pathlib import Path

ROOT = Path(r"D:\ChatGPT\codex-bailong-desktop-pet")
DESKTOPS = [
    Path(os.environ.get("USERPROFILE", "")) / r"OneDrive\Máy tính",
    Path(os.environ.get("USERPROFILE", "")) / "Desktop",
    Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
    Path(r"D:\ChatGPT\BailongEnhanced"),
    Path(r"D:\ChatGPT"),
]

vbs_path = ROOT / "Khởi Động Bạch Long.vbs"
bat_path = ROOT / "Khởi Động Bạch Long.bat"
icon_path = ROOT / "app" / "branding" / "bailong.ico"

# Copy batch and vbs to D:\ChatGPT\BailongEnhanced
chatgpt_dir = Path(r"D:\ChatGPT\BailongEnhanced")
if chatgpt_dir.exists():
    shutil.copy2(bat_path, chatgpt_dir / "Khởi Động Bạch Long.bat")
    shutil.copy2(vbs_path, chatgpt_dir / "Khởi Động Bạch Long.vbs")
    print("Copied launchers to D:\\ChatGPT\\BailongEnhanced")

vbs_script = f'''
Set ws = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

targets = Array("{DESKTOPS[0]}", "{DESKTOPS[1]}", "{DESKTOPS[2]}")

For Each d In targets
    If fso.FolderExists(d) Then
        lnk = d & "\\Bailong Desktop Pet.lnk"
        Set s = ws.CreateShortcut(lnk)
        s.TargetPath = "wscript.exe"
        s.Arguments = Chr(34) & "{vbs_path}" & Chr(34)
        s.WorkingDirectory = "{ROOT}"
        s.IconLocation = "{icon_path},0"
        s.Description = "Bailong Desktop Pet"
        s.Save
        WScript.Echo "Created shortcut: " & lnk
    End If
Next
'''

temp_vbs = ROOT / "_mklink.vbs"
temp_vbs.write_text(vbs_script, encoding="utf-16")
os.system(f'cscript //nologo "{temp_vbs}"')
temp_vbs.unlink(missing_ok=True)

