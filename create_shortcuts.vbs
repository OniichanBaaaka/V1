Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

paths = Array(_
    "C:\Users\dvu56\Desktop\Bailong Desktop Pet.lnk", _
    "C:\Users\dvu56\OneDrive\Máy tính\Bailong Desktop Pet.lnk", _
    "D:\ChatGPT\BailongEnhanced\Bailong Desktop Pet.lnk"_
)

For Each lnkPath In paths
    parentDir = fso.GetParentFolderName(lnkPath)
    If fso.FolderExists(parentDir) Then
        Set oLink = WshShell.CreateShortcut(lnkPath)
        oLink.TargetPath = "wscript.exe"
        oLink.Arguments = """d:\codex-bailong-desktop-pet\Khoi Dong Bach Long.vbs"""
        oLink.WorkingDirectory = "d:\codex-bailong-desktop-pet"
        oLink.IconLocation = "d:\codex-bailong-desktop-pet\app\branding\bailong.ico"
        oLink.Description = "Bailong Desktop Pet"
        oLink.Save
        WScript.Echo "Created shortcut: " & lnkPath
    End If
Next
