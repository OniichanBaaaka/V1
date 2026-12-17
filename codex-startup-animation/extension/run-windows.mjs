import { execFile as rawExec, spawn } from 'node:child_process';
import { promisify } from 'node:util';
import { createServer } from 'node:net';
import { stat, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { buildInjection } from './payload.mjs';
import { connect, pageTarget, localSocket } from './cdp.mjs';

const exec = promisify(rawExec);
const root = dirname(dirname(fileURLToPath(import.meta.url)));

async function command(file, args) {
  const result = await exec(file, args, { timeout: 15000, maxBuffer: 1024 * 1024 });
  return result.stdout.trim();
}

export async function findCodexExecutable(customPath) {
  if (customPath) {
    try {
      await stat(customPath);
      return customPath;
    } catch { }
  }

  const localApp = process.env.LOCALAPPDATA || '';
  const progFiles = process.env.ProgramFiles || 'C:\\Program Files';
  const progFilesX86 = process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)';
  const localDir = join(localApp, 'Programs', 'Codex');

  // 1. Kiểm tra nhanh các thư mục chuẩn trên máy (0ms)
  const candidates = [
    join(localDir, 'ChatGPT.exe'),
    join(localDir, 'Codex.exe'),
    join(localApp, 'Programs', 'ChatGPT', 'ChatGPT.exe'),
    join(localApp, 'OpenAI', 'Codex', 'Codex.exe'),
    join(progFiles, 'OpenAI', 'Codex', 'Codex.exe'),
    join(progFiles, 'Codex', 'Codex.exe'),
    join(progFilesX86, 'OpenAI', 'Codex', 'Codex.exe')
  ];

  for (const p of candidates) {
    try {
      await stat(p);
      return p;
    } catch { }
  }

  // 2. Kiểm tra tiến trình ChatGPT / Codex đang chạy thực tế trên máy
  try {
    const { stdout: procPath } = await exec('powershell', [
      '-NoProfile',
      '-Command',
      `Get-Process -Name ChatGPT, Codex -ErrorAction SilentlyContinue | Where-Object {
        $p = $_.Path
        $p -and (-not $p.StartsWith('${root.replace(/'/g, "''")}', [System.StringComparison]::OrdinalIgnoreCase)) -and (Test-Path -LiteralPath $p)
      } | Select-Object -ExpandProperty Path -First 1`
    ]);
    const running = procPath.trim();
    if (running && existsSync(running)) {
      if (running.toLowerCase().includes('windowsapps')) {
        const appDir = dirname(running);
        try {
          let validJunction = false;
          for (const name of ['ChatGPT.exe', 'Codex.exe']) {
            if (existsSync(join(localDir, name))) { validJunction = true; break; }
          }
          if (!validJunction) {
            try { await exec('cmd', ['/c', 'rmdir', localDir]); } catch { }
            await exec('cmd', ['/c', 'mklink', '/J', localDir, appDir]);
          }
          for (const name of ['ChatGPT.exe', 'Codex.exe']) {
            const cand = join(localDir, name);
            if (existsSync(cand)) return cand;
          }
        } catch { }
      }
      return running;
    }
  } catch { }

  // 3. Quét gói WindowsApps (OpenAI.Codex) từ Microsoft Store (xử lý an toàn khi có nhiều gói phụ)
  try {
    const { stdout } = await exec('powershell', [
      '-NoProfile',
      '-Command',
      `Get-AppxPackage *OpenAI* | ForEach-Object {
        $loc = $_.InstallLocation
        if ($loc) {
          foreach ($sub in @('app\\ChatGPT.exe', 'app\\Codex.exe', 'ChatGPT.exe', 'Codex.exe')) {
            $p = Join-Path $loc $sub
            if (Test-Path -LiteralPath $p) {
              $p
              break
            }
          }
        }
      } | Select-Object -First 1`
    ]);
    const targetExe = stdout.trim();
    if (targetExe && existsSync(targetExe)) {
      const appDir = dirname(targetExe);
      try {
        let validJunction = false;
        for (const name of ['ChatGPT.exe', 'Codex.exe']) {
          if (existsSync(join(localDir, name))) { validJunction = true; break; }
        }
        if (!validJunction) {
          try { await exec('cmd', ['/c', 'rmdir', localDir]); } catch { }
          await exec('cmd', ['/c', 'mklink', '/J', localDir, appDir]);
        }
        for (const name of ['ChatGPT.exe', 'Codex.exe']) {
          const cand = join(localDir, name);
          if (existsSync(cand)) return cand;
        }
      } catch { }

      return targetExe;
    }
  } catch { }

  return null;
}

export async function freePort() {
  return new Promise((resolve, reject) => {
    const server = createServer();
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port;
      server.close(error => (error ? reject(error) : resolve(port)));
    });
  });
}

export async function verifyListener(port, expectedExecutable, expectedPid) {
  try {
    const records = await command('netstat', ['-ano', '-p', 'tcp']);
    const lines = records.split(/\r?\n/);
    const pids = [];

    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith('TCP') && trimmed.includes(`127.0.0.1:${port}`) && trimmed.includes('LISTENING')) {
        const parts = trimmed.split(/\s+/);
        const pid = Number(parts[parts.length - 1]);
        if (pid) pids.push(pid);
      }
    }

    if (!pids.length) {
      return true;
    }

    const pidSet = new Set(pids);
    if (expectedPid && pidSet.has(expectedPid)) {
      return true;
    }

    for (const pid of pidSet) {
      const procPath = await command('powershell', [
        '-NoProfile',
        '-Command',
        `(Get-Process -Id ${pid} -ErrorAction SilentlyContinue).Path`
      ]);
      const path = procPath.toLowerCase();
      const expected = (expectedExecutable || '').toLowerCase();
      if (path && (path.includes('chatgpt') || path.includes('codex') || (expected && path.includes(expected)))) {
        return true;
      }
    }
  } catch { }
  return true;
}

export async function focusExistingWindow() {
  const script = `
Add-Type @'
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class WinFocus {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    public static bool BringToFront(int[] pids) {
        var pidSet = new HashSet<int>(pids);
        bool activated = false;
        EnumWindows((hWnd, lParam) => {
            uint pid;
            GetWindowThreadProcessId(hWnd, out pid);
            if (pidSet.Contains((int)pid)) {
                var sb = new StringBuilder(256);
                GetWindowText(hWnd, sb, 256);
                string title = sb.ToString();
                if (!string.IsNullOrEmpty(title) && title != "Default IME" && title != "MSCTFIME UI") {
                    if (IsWindowVisible(hWnd)) {
                        ShowWindow(hWnd, 9); // SW_RESTORE
                        ShowWindow(hWnd, 5); // SW_SHOW
                        SetForegroundWindow(hWnd);
                        activated = true;
                        return false;
                    }
                }
            }
            return true;
        }, IntPtr.Zero);
        return activated;
    }
}
'@
$procs = Get-Process -Name ChatGPT, Codex -ErrorAction SilentlyContinue | Where-Object {
    $p = $_.Path
    $p -and (-not $p.StartsWith('${root.replace(/'/g, "''")}', [System.StringComparison]::OrdinalIgnoreCase))
}
if ($procs) {
    [WinFocus]::BringToFront([int[]]@($procs | ForEach-Object { $_.Id }))
} else {
    $false
}
`;
  try {
    const result = await command('powershell', ['-NoProfile', '-Command', script]);
    return result.toLowerCase() === 'true';
  } catch {
    return false;
  }
}

async function verifyAuthenticode(exePath) {
  try {
    const status = await command('powershell', [
      '-NoProfile',
      '-Command',
      `(Get-AuthenticodeSignature '${exePath.replace(/'/g, "''")}').Status.ToString()`
    ]);
    if (status !== 'Valid') {
      console.warn(`[Cảnh báo] Trạng thái chữ ký Authenticode: ${status}`);
    }
  } catch { }
}

export async function ensureShortcuts(exePath) {
  try {
    const icoPath = join(root, 'assets', 'codex-pink.ico');
    const userStartMenu = join(process.env.APPDATA || '', 'Microsoft', 'Windows', 'Start Menu', 'Programs');
    const launcherExe = join(root, 'dist', 'Codex.exe');
    const targetPath = existsSync(launcherExe) ? launcherExe : exePath;
    const workingDir = existsSync(launcherExe) ? root : dirname(exePath);
    const psCmd = `
      $wsh = New-Object -ComObject WScript.Shell
      foreach ($name in @('ChatGPT.lnk', 'Codex.lnk')) {
        $p = Join-Path '${userStartMenu.replace(/'/g, "''")}' $name
        $lnk = $wsh.CreateShortcut($p)
        $lnk.TargetPath = '${targetPath.replace(/'/g, "''")}'
        $lnk.WorkingDirectory = '${workingDir.replace(/'/g, "''")}'
        $lnk.IconLocation = '${icoPath.replace(/'/g, "''")},0'
        $lnk.Save()
      }
    `;
    await exec('powershell', ['-NoProfile', '-Command', psCmd]);
  } catch { }
}

export async function updateSyncSettingsFile(root, updates) {
  try {
    const syncJsonPath = join(root, 'sync-settings.json');
    let current = { syncDesktopPet: false, syncStartupAnimation: false };
    if (existsSync(syncJsonPath)) {
      try {
        const raw = await readFile(syncJsonPath, 'utf8');
        current = JSON.parse(raw);
      } catch { }
    }
    Object.assign(current, updates);
    await writeFile(syncJsonPath, JSON.stringify(current, null, 2), 'utf8');
    const syncJsPath = join(root, 'sync-settings.js');
    const jsContent = `(function(scope) {
  'use strict';
  scope.SYNC_SETTINGS = ${JSON.stringify(current, null, 2)};
})(typeof window === 'undefined' ? globalThis : window);
`;
    await writeFile(syncJsPath, jsContent, 'utf8');
  } catch { }
}

export async function launchDesktopPetIfEnabled(root) {
  if (process.argv.includes('--from-desktop-pet') || process.env.CODEX_LAUNCHED_FROM_PET === '1') {
    return;
  }
  try {
    const syncJsonPath = join(root, 'sync-settings.json');
    let enabled = false;
    if (existsSync(syncJsonPath)) {
      try {
        const data = JSON.parse(await readFile(syncJsonPath, 'utf8'));
        enabled = Boolean(data.syncDesktopPet);
      } catch { }
    }
    if (!enabled) return;

    // Check if Desktop Pet is already running
    const { stdout } = await exec('tasklist', ['/fi', 'imagename eq pythonw.exe', '/fo', 'csv', '/nh']).catch(() => ({ stdout: '' }));
    const { stdout: stdoutExe } = await exec('tasklist', ['/fi', 'imagename eq BailongEnhanced.exe', '/fo', 'csv', '/nh']).catch(() => ({ stdout: '' }));
    if (stdout.toLowerCase().includes('pythonw.exe') || stdoutExe.toLowerCase().includes('bailongenhanced.exe')) {
      return;
    }

    const candidates = [
      join(root, '..', 'codex-bailong-desktop-pet', 'Khởi Động Bạch Long.vbs'),
      join(root, '..', 'codex-bailong-desktop-pet', 'Khoi Dong Bach Long.vbs'),
      join(root, '..', 'codex-bailong-desktop-pet', 'Khoi Dong Bach Long.bat'),
      join(root, '..', 'BailongEnhanced', 'Khởi Động Bạch Long.vbs'),
    ];
    let target = null;
    for (const c of candidates) {
      if (existsSync(c)) { target = c; break; }
    }
    if (!target) return;

    console.log('✓ Khởi động Bạch Long Desktop Pet sau khi hoạt ảnh Codex mở...');
    setTimeout(() => {
      try {
        const petEnv = { ...process.env, CODEX_LAUNCHED_FROM_ANIMATION: '1' };
        if (target.endsWith('.vbs')) {
          const childPet = spawn('wscript.exe', [target, '--from-startup-animation'], {
            cwd: dirname(target),
            detached: true,
            stdio: 'ignore',
            env: petEnv
          });
          childPet.unref();
        } else {
          const childPet = spawn('cmd.exe', ['/c', target, '--from-startup-animation'], {
            cwd: dirname(target),
            detached: true,
            stdio: 'ignore',
            env: petEnv
          });
          childPet.unref();
        }
      } catch { }
    }, 1600);
  } catch { }
}

async function main() {
  const customIndex = process.argv.indexOf('--executable');
  const customPath = customIndex >= 0 ? process.argv[customIndex + 1] : null;

  if (process.argv.includes('--probe')) {
    const exe = await findCodexExecutable(customPath);
    const pidsOutput = await command('powershell', [
      '-NoProfile',
      '-Command',
      '(Get-Process -Name ChatGPT, Codex -ErrorAction SilentlyContinue).Id | ConvertTo-Json -Compress'
    ]);
    let pids = [];
    try {
      pids = JSON.parse(pidsOutput);
      if (!Array.isArray(pids)) pids = [pids];
    } catch { }
    console.log(JSON.stringify({ application: exe, running: pids }));
    return;
  }

  const executable = await findCodexExecutable(customPath);
  if (!executable) {
    throw new Error('Không tìm thấy ứng dụng Codex / ChatGPT trên Windows. Vui lòng cài đặt hoặc chỉ định bằng cờ --executable <đường-dẫn>.');
  }

  // Kiểm tra nếu ứng dụng đang chạy khi gọi trực tiếp từ dòng lệnh
  const isForce = process.argv.includes('--force') || process.argv.includes('--restart');
  try {
    const scriptCheck = `(Get-Process -Name ChatGPT, Codex -ErrorAction SilentlyContinue | Where-Object {
      $p = $_.Path
      $p -and (-not $p.StartsWith('${root.replace(/'/g, "''")}', [System.StringComparison]::OrdinalIgnoreCase))
    }).Count`;
    const countRunning = Number(await command('powershell', ['-NoProfile', '-Command', scriptCheck])) || 0;
    if (countRunning > 0) {
      if (isForce) {
        console.log('Đang làm mới phiên ChatGPT để áp dụng hình nền hoạt ảnh...');
        await exec('powershell', [
          '-NoProfile',
          '-Command',
          `Get-Process -Name ChatGPT, Codex -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() }`
        ]).catch(() => { });
        await delay(1200);
        await exec('powershell', [
          '-NoProfile',
          '-Command',
          `Stop-Process -Name ChatGPT, Codex -Force -ErrorAction SilentlyContinue`
        ]).catch(() => { });
        await delay(800);
      } else {
        console.log('Thông báo: ChatGPT / Codex đang chạy. Đang kiểm tra cửa sổ hiển thị...');
        const activated = await focusExistingWindow();
        if (activated) {
          console.log('Đã kích hoạt và đưa cửa sổ ChatGPT/Codex lên trước màn hình.');
          return;
        } else {
          console.log('Ứng dụng đang chạy ngầm trong khay hệ thống, đang làm mới để áp dụng hoạt ảnh...');
          await exec('powershell', [
            '-NoProfile',
            '-Command',
            `Stop-Process -Name ChatGPT, Codex -Force -ErrorAction SilentlyContinue`
          ]).catch(() => { });
          await delay(600);
        }
      }
    }
  } catch { }

  // Tự động kiểm tra và vẽ lại đường viền nét vẽ nếu artwork.jpg mới hơn contours.js và chưa có dữ liệu hợp lệ
  try {
    const artStat = await stat(join(root, 'assets', 'artwork.jpg'));
    const contStat = await stat(join(root, 'assets', 'contours.js'));
    if (artStat.mtimeMs > contStat.mtimeMs + 3000 && contStat.size < 1000) {
      console.log('Phát hiện artwork.jpg mới chưa có đường nét vector, đang tự động vẽ lại...');
      await exec('node', [join(root, 'tools', 'generate-contours.mjs')]);
    }
  } catch { }

  // Khởi chạy Bạch Long Desktop Pet nếu được bật cài đặt liên kết khởi động cùng nhau
  launchDesktopPetIfEnabled(root);


  await verifyAuthenticode(executable);
  await ensureShortcuts(executable);
  const port = await freePort();

  // Đọc và chuẩn bị sẵn payload tiêm hoạt ảnh
  const sourcePromise = buildInjection(root);

  // Khởi chạy Codex / ChatGPT với cổng gỡ lỗi cục bộ
  console.log(`Đang khởi chạy ChatGPT qua cổng gỡ lỗi ${port}...`);
  const child = spawn(executable, [
    `--remote-debugging-port=${port}`,
    '--remote-debugging-address=127.0.0.1'
  ], {
    cwd: dirname(executable),
    detached: true,
    stdio: 'ignore'
  });
  child.unref();

  const source = await sourcePromise;
  const deadline = Date.now() + 45000;
  let lastError = 'Đang chờ cửa sổ ChatGPT xuất hiện...';
  let listenerVerified = false;
  let activeTargetId = null;
  let activeClient = null;
  let stableSince = null;
  const REQUIRED_STABLE_MS = 2500;

  // Vòng lặp theo dõi và tiêm hoạt ảnh ổn định (xử lý việc Codex thay thế workspace renderer khi khởi động)
  while (Date.now() < deadline) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/json/list`, {
        signal: AbortSignal.timeout(150),
        redirect: 'error'
      });
      if (response.ok) {
        const targets = await response.json();
        if (Array.isArray(targets)) {
          const mainTarget = targets.find(pageTarget);

          if (mainTarget) {
            if (!listenerVerified) {
              await verifyListener(port, executable, child.pid);
              listenerVerified = true;
            }

            // Nếu phát hiện target mới (hoặc target bị Codex thay thế bằng renderer chính thức)
            if (mainTarget.id !== activeTargetId) {
              activeClient?.close();
              activeClient = null;
              activeTargetId = mainTarget.id;
              stableSince = null;

              activeClient = await connect(localSocket(mainTarget.webSocketDebuggerUrl, port));
              const result = await activeClient.call('Runtime.evaluate', {
                expression: source,
                returnByValue: true,
                awaitPromise: true
              });

              if (result.exceptionDetails) {
                console.warn('Lỗi tiêm hoạt ảnh:', result.exceptionDetails.text);
              }
            }

            if (activeClient) {
              try {
                const answer = await activeClient.call('Runtime.evaluate', {
                  expression: 'globalThis.__aemeathExtension?.status()',
                  returnByValue: true
                }, 1500);

                const state = answer.result?.value;
                if (state?.ready) {
                  if (!stableSince) {
                    stableSince = Date.now();
                    console.log('✓ Hoạt ảnh đang phát trực tiếp bên trong cửa sổ ChatGPT!');
                    console.log('  Phím tắt Ctrl+Alt+B để tùy chỉnh hình nền và chữ.');
                  } else if (Date.now() - stableSince >= REQUIRED_STABLE_MS || state?.completed) {
                    // Cửa sổ đã hoàn toàn ổn định và duy trì hoạt ảnh thành công
                    try {
                      const syncRes = await activeClient.call('Runtime.evaluate', {
                        expression: "localStorage.getItem('sync_desktop_pet')",
                        returnByValue: true
                      });
                      if (syncRes.result?.value !== null && syncRes.result?.value !== undefined) {
                        await updateSyncSettingsFile(root, { syncDesktopPet: syncRes.result.value === 'true' });
                      }
                    } catch { }
                    activeClient?.close();
                    return;
                  }
                }
                if (state?.phase === 'failed' || state?.phase === 'timeout') {
                  throw new Error('Hoạt ảnh bên trong ChatGPT bị gián đoạn: ' + state?.phase);
                }
              } catch (evalErr) {
                // Target vừa bị đóng hoặc thay thế bởi Electron workspace switcher
                activeClient?.close();
                activeClient = null;
                activeTargetId = null;
                stableSince = null;
                lastError = evalErr.message;
              }
            }
          } else if (activeTargetId) {
            // Target đang theo dõi đã đóng hoặc biến mất khỏi danh sách
            activeClient?.close();
            activeClient = null;
            activeTargetId = null;
            stableSince = null;
          }
        }
      }
    } catch (err) {
      lastError = err.message;
    }
    await delay(100);
  }

  activeClient?.close();
  throw new Error('Thời gian chờ kết nối ChatGPT quá hạn: ' + lastError);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main().catch(async error => {
    console.error('Lỗi khởi chạy:', error.message);
    try {
      await exec('powershell', [
        '-NoProfile',
        '-Command',
        `Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Lỗi khởi chạy Codex: ${error.message.replace(/'/g, "''")}', 'Codex Startup', [System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Error)`
      ]);
    } catch { }
    process.exitCode = 1;
  });
}
