Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

appDir = "d:\ChatGPT\codex-bailong-desktop-pet"
If fso.FileExists(scriptDir & "\.venv\Scripts\pythonw.exe") Then
    appDir = scriptDir
End If

WshShell.CurrentDirectory = appDir
WshShell.Environment("PROCESS")("PYTHONPATH") = appDir & "\app"
exePath = Chr(34) & appDir & "\.venv\Scripts\pythonw.exe" & Chr(34)
scriptPath = Chr(34) & appDir & "\app\enhanced.py" & Chr(34)
WshShell.Run exePath & " " & scriptPath, 0, False
