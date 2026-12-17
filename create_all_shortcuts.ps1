# Script tao Shortcut cho Bach Long Desktop Pet & Codex Startup Animation
$csharp = @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

[ComImport]
[Guid("00021401-0000-0000-C000-000000000046")]
public class ShellLink {}

[ComImport]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
[Guid("000214F9-0000-0000-C000-000000000046")]
public interface IShellLinkW {
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszFile, int cchMaxPath, out IntPtr pfd, uint fFlags);
    void GetIDList(out IntPtr ppidl);
    void SetIDList(IntPtr pidl);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszName, int cchMaxName);
    void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string pszName);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszDir, int cchMaxPath);
    void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string pszDir);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszArgs, int cchMaxPath);
    void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string pszArgs);
    void GetHotkey(out short pwHotkey);
    void SetHotkey(short wHotkey);
    void GetShowCmd(out int piShowCmd);
    void SetShowCmd(int iShowCmd);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder pszIconPath, int cchIconPath, out int piIcon);
    void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string pszIconPath, int iIcon);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string pszPathRel, uint dwReserved);
    void Resolve(IntPtr hwnd, uint fFlags);
    void SetPath([MarshalAs(UnmanagedType.LPWStr)] string pszFile);
}

public static class NativeShortcut {
    public static bool Create(string lnkPath, string target, string args, string workingDir, string iconPath, int iconIndex, string description) {
        try {
            IShellLinkW link = (IShellLinkW)new ShellLink();
            link.SetPath(target);
            if (!string.IsNullOrEmpty(args)) link.SetArguments(args);
            if (!string.IsNullOrEmpty(workingDir)) link.SetWorkingDirectory(workingDir);
            if (!string.IsNullOrEmpty(iconPath)) link.SetIconLocation(iconPath, iconIndex);
            if (!string.IsNullOrEmpty(description)) link.SetDescription(description);
            
            IPersistFile file = (IPersistFile)link;
            file.Save(lnkPath, true);
            return true;
        } catch (Exception ex) {
            Console.WriteLine("Error creating " + lnkPath + ": " + ex.Message);
            return false;
        }
    }
}
"@

Add-Type -TypeDefinition $csharp -ErrorAction SilentlyContinue

$desktopSpecial = [Environment]::GetFolderPath("Desktop")
$programsSpecial = [Environment]::GetFolderPath("Programs")

$targets = @(
    $desktopSpecial,
    'C:\Users\dvu56\Desktop',
    $programsSpecial,
    'D:\ChatGPT\BailongEnhanced',
    'D:\ChatGPT'
) | Select-Object -Unique

$petRoot = 'D:\ChatGPT\codex-bailong-desktop-pet'
$petExe = "$petRoot\.venv\Scripts\pythonw.exe"
$petArgs = "app\enhanced.py"
$petIcon = "$petRoot\app\branding\bailong.ico"

$animRoot = 'D:\ChatGPT\codex-startup-animation'
$animVbs = "$animRoot\Khoi dong Codex.vbs"
$animIcon = "$animRoot\assets\codex-pink.ico"

Write-Host "Creating shortcuts for Bailong Desktop Pet and Codex Startup Animation..." -ForegroundColor Cyan

foreach ($t in $targets) {
    if (Test-Path -LiteralPath $t) {
        Write-Host "Target: $t" -ForegroundColor Yellow

        $isDesktop = ($t -eq $desktopSpecial -or $t -eq 'C:\Users\dvu56\Desktop' -or $t -like "*Desktop*" -or $t -like "*Máy tính*")

        $correctPetLnkName = "B$([char]0x00E9) Long Desktop Pet.lnk"
        $correctAnimLnkName = "Codex Startup Animation.lnk"
        Get-ChildItem -LiteralPath $t -Filter "*.lnk" -ErrorAction SilentlyContinue | Where-Object {
            ($_.Name -like "*Desktop*Pet.lnk" -and $_.Name -ne $correctPetLnkName) -or
            ($_.Name -match "BAc Long|BÃ© Long|Bailong Desktop|Bạch Long") -or
            ($_.Name -like "*Codex*.lnk" -and $_.Name -ne $correctAnimLnkName)
        } | ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
            Write-Host "  [-] Removed $($_.FullName)" -ForegroundColor DarkGray
        }

        # 1. Be Long Desktop Pet
        $lnk1Name = "B$([char]0x00E9) Long Desktop Pet.lnk"
        $lnk1 = Join-Path $t $lnk1Name
        [NativeShortcut]::Create($lnk1, $petExe, $petArgs, $petRoot, $petIcon, 0, "Khoi dong Be Long Desktop Pet") | Out-Null
        Write-Host "  [+] $lnk1" -ForegroundColor Green

        # 2. Codex Startup Animation (Shortcut tren Desktop, Start Menu va D:\ChatGPT)
        $lnk2 = Join-Path $t $correctAnimLnkName
        [NativeShortcut]::Create($lnk2, "wscript.exe", "`"$animVbs`"", $animRoot, $animIcon, 0, "Khoi dong Codex Animation") | Out-Null
        Write-Host "  [+] $lnk2" -ForegroundColor Green
    }
}

# Sync launchers to BailongEnhanced
if (Test-Path 'D:\ChatGPT\BailongEnhanced') {
    Copy-Item "$petRoot\Khởi Động Bạch Long.bat" 'D:\ChatGPT\BailongEnhanced\' -Force -ErrorAction SilentlyContinue
    Copy-Item "$petRoot\Khởi Động Bạch Long.vbs" 'D:\ChatGPT\BailongEnhanced\' -Force -ErrorAction SilentlyContinue
    Copy-Item "$petRoot\Khoi Dong Bach Long.bat" 'D:\ChatGPT\BailongEnhanced\' -Force -ErrorAction SilentlyContinue
    Copy-Item "$petRoot\Khoi Dong Bach Long.vbs" 'D:\ChatGPT\BailongEnhanced\' -Force -ErrorAction SilentlyContinue
}

Write-Host "`n[DONE] Successfully created all shortcuts!" -ForegroundColor Cyan
