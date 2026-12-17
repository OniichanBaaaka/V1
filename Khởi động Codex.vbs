Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")
currentDir = FSO.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = currentDir

args = ""
For Each arg In WScript.Arguments
    args = args & " " & Chr(34) & arg & Chr(34)
Next

If FSO.FileExists(currentDir & "\dist\Codex.exe") Then
    WshShell.Run Chr(34) & currentDir & "\dist\Codex.exe" & Chr(34) & args, 1, False
Else
    WshShell.Run "node " & Chr(34) & currentDir & "\extension\run-windows.mjs" & Chr(34) & args, 0, False
End If
