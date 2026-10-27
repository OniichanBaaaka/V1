$targets = @(
    'C:\Users\dvu56\OneDrive\Máy tính',
    'C:\Users\dvu56\Desktop',
    'C:\Users\dvu56\AppData\Roaming\Microsoft\Windows\Start Menu\Programs',
    'D:\ChatGPT\BailongEnhanced',
    'D:\ChatGPT'
)

$ws = New-Object -ComObject WScript.Shell
$root = 'D:\ChatGPT\codex-bailong-desktop-pet'

foreach ($t in $targets) {
    if (Test-Path $t) {
        $lnk = Join-Path $t 'Bạch Long Desktop Pet.lnk'
        $s = $ws.CreateShortcut($lnk)
        $s.TargetPath = 'wscript.exe'
        $s.Arguments = "`"$root\Khởi Động Bạch Long.vbs`""
        $s.WorkingDirectory = $root
        $s.IconLocation = "$root\app\branding\bailong.ico,0"
        $s.Description = 'Khởi động Bạch Long Desktop Pet'
        $s.Save()
        Write-Host "Created shortcut: $lnk"

        # Also create ASCII fallback name for maximum compatibility
        $lnkA = Join-Path $t 'Bailong Desktop Pet.lnk'
        $sA = $ws.CreateShortcut($lnkA)
        $sA.TargetPath = 'wscript.exe'
        $sA.Arguments = "`"$root\Khởi Động Bạch Long.vbs`""
        $sA.WorkingDirectory = $root
        $sA.IconLocation = "$root\app\branding\bailong.ico,0"
        $sA.Description = 'Khởi động Bạch Long Desktop Pet'
        $sA.Save()
    }
}

Copy-Item "$root\Khởi Động Bạch Long.bat" 'D:\ChatGPT\BailongEnhanced\' -Force
Copy-Item "$root\Khởi Động Bạch Long.vbs" 'D:\ChatGPT\BailongEnhanced\' -Force
Copy-Item "$root\Khoi Dong Bach Long.bat" 'D:\ChatGPT\BailongEnhanced\' -Force
Copy-Item "$root\Khoi Dong Bach Long.vbs" 'D:\ChatGPT\BailongEnhanced\' -Force
Write-Host "Copied launchers to D:\ChatGPT\BailongEnhanced"
