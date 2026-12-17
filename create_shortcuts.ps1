$targets = @(
    'C:\Users\dvu56\OneDrive\Máy tính',
    'C:\Users\dvu56\Desktop',
    'C:\Users\dvu56\AppData\Roaming\Microsoft\Windows\Start Menu\Programs',
    'D:\ChatGPT'
)

$ws = New-Object -ComObject WScript.Shell
$root = 'D:\ChatGPT\codex-startup-animation'
$icon = "$root\assets\codex-pink.ico,0"

foreach ($t in $targets) {
    if (Test-Path $t) {
        # 1. Main Codex Launcher (Silent VBS / dist\Codex.exe)
        $lnkMain = Join-Path $t 'Codex Startup Animation.lnk'
        $s1 = $ws.CreateShortcut($lnkMain)
        $s1.TargetPath = 'wscript.exe'
        $s1.Arguments = "`"$root\Khởi động Codex.vbs`""
        $s1.WorkingDirectory = $root
        $s1.IconLocation = $icon
        $s1.Description = 'Khởi động Codex với Startup Animation (Aemeath)'
        $s1.Save()
        Write-Host "Created shortcut: $lnkMain"

        # Vietnamese alias
        $lnkVn = Join-Path $t 'Khởi Động Codex Animation.lnk'
        $s2 = $ws.CreateShortcut($lnkVn)
        $s2.TargetPath = 'wscript.exe'
        $s2.Arguments = "`"$root\Khởi động Codex.vbs`""
        $s2.WorkingDirectory = $root
        $s2.IconLocation = $icon
        $s2.Description = 'Khởi động Codex với Startup Animation (Aemeath)'
        $s2.Save()

        # 2. Direct Native Executable
        if (Test-Path "$root\dist\Codex.exe") {
            $lnkExe = Join-Path $t 'Codex Native Launcher.lnk'
            $s3 = $ws.CreateShortcut($lnkExe)
            $s3.TargetPath = "$root\dist\Codex.exe"
            $s3.WorkingDirectory = $root
            $s3.IconLocation = $icon
            $s3.Description = 'Codex Native Executable Launcher'
            $s3.Save()
        }

        # 3. Preview Animation (in Browser)
        $lnkPreview = Join-Path $t 'Xem Trước Hoạt Ảnh Codex.lnk'
        $s4 = $ws.CreateShortcut($lnkPreview)
        $s4.TargetPath = "$root\Xem trước hoạt ảnh.bat"
        $s4.WorkingDirectory = $root
        $s4.IconLocation = $icon
        $s4.Description = 'Xem trước hoạt ảnh khởi động Codex trên trình duyệt'
        $s4.Save()
    }
}
Write-Host "Completed creating shortcuts for codex-startup-animation."
