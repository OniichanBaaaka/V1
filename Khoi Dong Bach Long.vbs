Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

appDir = "d:\ChatGPT\codex-bailong-desktop-pet"
If fso.FileExists(scriptDir & "\.venv\Scripts\pythonw.exe") Then
    appDir = scriptDir
End If

WshShell.CurrentDirectory = appDir
WshShell.Environment("PROCESS")("PYTHONPATH") = appDir & "\app"
WshShell.Run """" & appDir & "\.venv\Scripts\pythonw.exe"" app\enhanced.py", 0, False
