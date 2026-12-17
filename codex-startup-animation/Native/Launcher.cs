using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace CodexStartup {
    static class NativeMethods {
        public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

        [DllImport("user32.dll")]
        public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);

        [DllImport("user32.dll")]
        public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);

        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);

        [DllImport("user32.dll")]
        public static extern bool IsWindowVisible(IntPtr hWnd);

        [DllImport("user32.dll")]
        public static extern bool SetForegroundWindow(IntPtr hWnd);

        [DllImport("user32.dll")]
        public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

        [DllImport("user32.dll")]
        public static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool QueryFullProcessImageName(IntPtr hProcess, int dwFlags, StringBuilder lpExeName, ref int lpdwSize);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern IntPtr OpenProcess(uint dwDesiredAccess, bool bInheritHandle, int dwProcessId);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool CloseHandle(IntPtr hObject);


        public const uint PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;
        public const uint WM_CLOSE = 0x0010;
        public const int SW_RESTORE = 9;
        public const int SW_SHOW = 5;

        public static void BringWindowToFront(IntPtr hWnd) {
            if (hWnd == IntPtr.Zero) return;
            ShowWindow(hWnd, SW_RESTORE);
            ShowWindow(hWnd, SW_SHOW);
            SetForegroundWindow(hWnd);
        }
    }

    public class RunningAppInfo {
        public string ExecutablePath { get; set; }
        public string DisplayName { get; set; }
        public List<int> ProcessIds { get; set; }
        public bool HasVisibleWindow { get; set; }
        public IntPtr MainWindowHandle { get; set; }
        public string WindowTitle { get; set; }

        public RunningAppInfo() {
            ProcessIds = new List<int>();
            MainWindowHandle = IntPtr.Zero;
            WindowTitle = string.Empty;
        }
    }

    public class RunningAppDialog : Form {
        private RunningAppInfo appInfo;
        private string projectDir;
        private Label lblStatus;
        private Button btnOpen;
        private Button btnRestart;
        private Button btnCancel;

        public RunningAppDialog(RunningAppInfo info, string prjDir) {
            appInfo = info;
            projectDir = prjDir;
            InitializeComponent();
        }

        private void InitializeComponent() {
            this.Text = "Khởi động " + appInfo.DisplayName;
            this.StartPosition = FormStartPosition.CenterScreen;
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.ShowIcon = true;
            this.AutoScaleMode = AutoScaleMode.Dpi;
            this.BackColor = Color.FromArgb(20, 18, 23); // #141217
            this.ForeColor = Color.FromArgb(245, 238, 242);
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            this.ClientSize = new Size(550, 320);

            // Cố gắng nạp icon nếu có
            try {
                string icoPath = Path.Combine(projectDir, "assets\\codex-pink.ico");
                if (File.Exists(icoPath)) {
                    this.Icon = new Icon(icoPath);
                } else if (File.Exists(Application.ExecutablePath)) {
                    this.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                }
            } catch {}

            // Thanh điểm nhấn màu hồng trên cùng
            Panel accentBar = new Panel();
            accentBar.Dock = DockStyle.Top;
            accentBar.Height = 4;
            accentBar.BackColor = Color.FromArgb(215, 164, 192); // #d7a4c0
            this.Controls.Add(accentBar);

            // Container chính
            Panel mainPanel = new Panel();
            mainPanel.Dock = DockStyle.Fill;
            mainPanel.Padding = new Padding(24, 20, 24, 18);
            this.Controls.Add(mainPanel);

            // Tiêu đề
            Label lblTitle = new Label();
            lblTitle.Text = appInfo.DisplayName + " đang chạy";
            lblTitle.Font = new Font("Segoe UI", 13.5f, FontStyle.Bold);
            lblTitle.ForeColor = Color.FromArgb(255, 240, 246);
            lblTitle.Location = new Point(24, 20);
            lblTitle.AutoSize = true;
            mainPanel.Controls.Add(lblTitle);

            // Mô tả
            Label lblDesc = new Label();
            lblDesc.Text = "Bạn có thể tiếp tục phiên hiện tại hoặc đóng ứng dụng để phát lại hoạt ảnh khởi động.\r\nHãy lưu công việc trước khi khởi động lại.";
            lblDesc.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);
            lblDesc.ForeColor = Color.FromArgb(195, 180, 192);
            lblDesc.Location = new Point(24, 56);
            lblDesc.AutoSize = true;
            lblDesc.MaximumSize = new Size(500, 0);
            mainPanel.Controls.Add(lblDesc);

            int currentY = 116;

            // Nhắc nhở chạy nền nếu không có cửa sổ
            if (!appInfo.HasVisibleWindow) {
                Label lblNotice = new Label();
                lblNotice.Text = "• Lưu ý: Ứng dụng hiện đang chạy nền trong khay hệ thống (chưa có cửa sổ trên màn hình).";
                lblNotice.Font = new Font("Segoe UI", 9.0f, FontStyle.Italic);
                lblNotice.ForeColor = Color.FromArgb(235, 186, 128); // Cam nhạt cảnh báo
                lblNotice.Location = new Point(24, currentY);
                lblNotice.AutoSize = true;
                lblNotice.MaximumSize = new Size(500, 0);
                mainPanel.Controls.Add(lblNotice);
                currentY += 28;
            }

            // Dòng trạng thái (khi đang đóng ứng dụng hoặc thông báo lỗi)
            lblStatus = new Label();
            lblStatus.Text = string.Empty;
            lblStatus.Font = new Font("Segoe UI", 9.0f, FontStyle.Regular);
            lblStatus.ForeColor = Color.FromArgb(255, 140, 180);
            lblStatus.Location = new Point(24, currentY);
            lblStatus.Size = new Size(500, 48);
            mainPanel.Controls.Add(lblStatus);

            // Khu vực nút bấm
            Panel buttonPanel = new Panel();
            buttonPanel.Location = new Point(24, 245);
            buttonPanel.Size = new Size(500, 45);
            mainPanel.Controls.Add(buttonPanel);

            // Nút 1: "Mở cửa sổ đang chạy"
            btnOpen = new Button();
            btnOpen.Text = "Mở cửa sổ đang chạy";
            btnOpen.Size = new Size(160, 36);
            btnOpen.Location = new Point(0, 4);
            btnOpen.FlatStyle = FlatStyle.Flat;
            btnOpen.FlatAppearance.BorderColor = Color.FromArgb(99, 70, 92);
            btnOpen.BackColor = Color.FromArgb(36, 27, 38);
            btnOpen.ForeColor = Color.FromArgb(245, 235, 242);
            btnOpen.Cursor = Cursors.Hand;
            btnOpen.Click += BtnOpen_Click;
            buttonPanel.Controls.Add(btnOpen);

            // Nút 2: "Đóng và khởi động lại"
            btnRestart = new Button();
            btnRestart.Text = "Đóng và khởi động lại";
            btnRestart.Size = new Size(170, 36);
            btnRestart.Location = new Point(168, 4);
            btnRestart.FlatStyle = FlatStyle.Flat;
            btnRestart.FlatAppearance.BorderSize = 0;
            btnRestart.BackColor = Color.FromArgb(215, 164, 192); // Hồng
            btnRestart.ForeColor = Color.FromArgb(27, 18, 28);   // Chữ tối tương phản cao
            btnRestart.Font = new Font("Segoe UI", 9.5f, FontStyle.Bold);
            btnRestart.Cursor = Cursors.Hand;
            btnRestart.Click += BtnRestart_Click;
            buttonPanel.Controls.Add(btnRestart);

            // Nút 3: "Hủy"
            btnCancel = new Button();
            btnCancel.Text = "Hủy";
            btnCancel.Size = new Size(95, 36);
            btnCancel.Location = new Point(395, 4);
            btnCancel.FlatStyle = FlatStyle.Flat;
            btnCancel.FlatAppearance.BorderColor = Color.FromArgb(70, 60, 72);
            btnCancel.BackColor = Color.FromArgb(25, 22, 28);
            btnCancel.ForeColor = Color.FromArgb(175, 162, 172);
            btnCancel.Cursor = Cursors.Hand;
            btnCancel.Click += (s, e) => { this.DialogResult = DialogResult.Cancel; this.Close(); };
            buttonPanel.Controls.Add(btnCancel);

            // Thiết lập điều hướng bàn phím an toàn
            this.CancelButton = btnCancel;
            if (appInfo.HasVisibleWindow) {
                this.AcceptButton = btnOpen;
                btnOpen.TabIndex = 0;
                btnRestart.TabIndex = 1;
                btnCancel.TabIndex = 2;
            } else {
                this.AcceptButton = btnCancel;
                btnCancel.TabIndex = 0;
                btnRestart.TabIndex = 1;
                btnOpen.TabIndex = 2;
            }
        }

        private void BtnOpen_Click(object sender, EventArgs e) {
            btnOpen.Enabled = false;
            btnRestart.Enabled = false;
            btnCancel.Enabled = false;
            lblStatus.ForeColor = Color.FromArgb(160, 230, 160);
            lblStatus.Text = "Đang mở cửa sổ " + appInfo.DisplayName + "...";
            Application.DoEvents();

            Program.RefreshAppStatus(appInfo, projectDir);

            if (appInfo.ProcessIds.Count == 0) {
                lblStatus.Text = "Ứng dụng đã đóng. Đang chuẩn bị khởi động hoạt ảnh...";
                this.DialogResult = DialogResult.OK;
                this.Close();
                return;
            }

            // 1. Chỉ đưa cửa sổ hiện có lên trước NẾU đang thực sự hiển thị
            if (appInfo.HasVisibleWindow && appInfo.MainWindowHandle != IntPtr.Zero) {
                NativeMethods.BringWindowToFront(appInfo.MainWindowHandle);
            } else {
                // 2. Nếu đang chạy ngầm trong khay/đã đóng tab, kích hoạt sạch qua protocol để Electron tự phục hồi
                try {
                    ProcessStartInfo psiProto = new ProcessStartInfo {
                        FileName = "codex://",
                        UseShellExecute = true
                    };
                    Process.Start(psiProto);
                } catch {
                    try {
                        ProcessStartInfo psiProto = new ProcessStartInfo {
                            FileName = "chatgpt:",
                            UseShellExecute = true
                        };
                        Process.Start(psiProto);
                    } catch {}
                }
            }

            // 3. Đợi tối đa 600ms để cửa sổ bung lên và đảm bảo đưa lên trước nếu đã hiển thị
            for (int i = 0; i < 5; i++) {
                Thread.Sleep(120);
                Program.RefreshAppStatus(appInfo, projectDir);
                if (appInfo.HasVisibleWindow && appInfo.MainWindowHandle != IntPtr.Zero) {
                    NativeMethods.BringWindowToFront(appInfo.MainWindowHandle);
                    break;
                }
            }

            // Đã kích hoạt xong, đóng launcher an toàn
            this.DialogResult = DialogResult.Ignore;
            this.Close();
        }

        private void BtnRestart_Click(object sender, EventArgs e) {
            btnOpen.Enabled = false;
            btnRestart.Enabled = false;
            btnCancel.Enabled = false;
            lblStatus.ForeColor = Color.FromArgb(255, 140, 180);
            lblStatus.Text = "Đang đóng " + appInfo.DisplayName + " và khởi chạy hoạt ảnh...";
            Application.DoEvents();

            // 1. Đóng dứt điểm toàn bộ tiến trình của ứng dụng
            Program.KillRunningApp(appInfo);

            // 2. Chờ 400ms để hệ điều hành giải phóng hoàn toàn cổng và tài nguyên
            System.Threading.Thread.Sleep(400);

            // 3. Đóng hộp thoại và bắt đầu khởi chạy hoạt ảnh ngay lập tức
            this.DialogResult = DialogResult.OK;
            this.Close();
        }
    }

    static class Program {
        private static Mutex singleInstanceMutex = null;

        [STAThread]
        static void Main(string[] args) {
            // Ngăn người dùng click đúp nhiều lần làm mở nhiều hộp thoại chồng nhau
            bool isNewInstance = false;
            try {
                singleInstanceMutex = new Mutex(true, "Global\\CodexStartupAnimationLauncher_Mutex", out isNewInstance);
            } catch (AbandonedMutexException) {
                isNewInstance = true;
            } catch {
                isNewInstance = true;
            }

            if (!isNewInstance) {
                try {
                    if (singleInstanceMutex != null && singleInstanceMutex.WaitOne(1500, false)) {
                        isNewInstance = true;
                    }
                } catch {}
            }

            if (!isNewInstance) {
                // Đã có launcher khác đang chạy, nhẹ nhàng thoát
                return;
            }

            try {
                string baseDir = AppDomain.CurrentDomain.BaseDirectory;
                string projectDir = baseDir;

                if (File.Exists(Path.Combine(baseDir, "extension\\run-windows.mjs"))) {
                    projectDir = baseDir;
                } else if (File.Exists(Path.Combine(baseDir, "..\\extension\\run-windows.mjs"))) {
                    projectDir = Path.GetFullPath(Path.Combine(baseDir, ".."));
                } else if (File.Exists(Path.Combine(Directory.GetCurrentDirectory(), "extension\\run-windows.mjs"))) {
                    projectDir = Directory.GetCurrentDirectory();
                }

                string scriptPath = Path.Combine(projectDir, "extension\\run-windows.mjs");
                if (!File.Exists(scriptPath)) {
                    MessageBox.Show("Không tìm thấy tệp: " + scriptPath, "Codex Startup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }

                // 1. Phân tích tham số dòng lệnh tùy chọn
                string customExe = null;
                bool isRestartArg = false;
                bool fromPetArg = false;
                for (int i = 0; i < args.Length; i++) {
                    if (args[i] == "--executable" && i + 1 < args.Length) {
                        customExe = args[i + 1];
                    }
                    if (args[i] == "--restart" || args[i] == "--force") {
                        isRestartArg = true;
                    }
                    if (args[i] == "--from-desktop-pet") {
                        fromPetArg = true;
                    }
                }
                if (Environment.GetEnvironmentVariable("CODEX_LAUNCHED_FROM_PET") == "1") {
                    fromPetArg = true;
                }

                // 2. Tìm đường dẫn thực thi của ứng dụng chính thức
                string targetExe = FindOfficialExecutable(customExe);
                if (string.IsNullOrEmpty(targetExe)) {
                    MessageBox.Show(
                        "Không tìm thấy ứng dụng ChatGPT / Codex trên máy tính.\r\nVui lòng cài đặt từ Microsoft Store hoặc chỉ định đường dẫn qua cờ --executable.",
                        "Codex Startup",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Warning
                    );
                    return;
                }

                // 3. Kiểm tra xem ứng dụng chính thức có đang chạy hay không
                RunningAppInfo appInfo = DetectRunningApp(targetExe, projectDir);

                bool forceRestart = isRestartArg;

                if (appInfo.ProcessIds.Count > 0) {
                    if (forceRestart) {
                        // Người dùng hoặc Desktop Pet yêu cầu khởi động lại: đóng an toàn và dọn dẹp
                        KillRunningApp(appInfo);
                        Thread.Sleep(300);
                    } else if (fromPetArg) {
                        // Khi gọi từ Desktop Pet:
                        // Nếu cửa sổ đang thực sự hiển thị trên màn hình: đưa lên trước
                        if (appInfo.HasVisibleWindow && appInfo.MainWindowHandle != IntPtr.Zero) {
                            NativeMethods.BringWindowToFront(appInfo.MainWindowHandle);
                            return;
                        } else {
                            // Ứng dụng chỉ đang chạy ngầm trong khay hệ thống (không có cửa sổ mở):
                            // Tự động đóng phiên ngầm để mở hoạt ảnh khởi động mới
                            KillRunningApp(appInfo);
                            Thread.Sleep(300);
                            forceRestart = true;
                        }
                    } else {
                        // Khởi chạy thủ công từ Windows (bấm đúp Codex.exe / bat / vbs):
                        if (appInfo.HasVisibleWindow && appInfo.MainWindowHandle != IntPtr.Zero) {
                            Application.EnableVisualStyles();
                            Application.SetCompatibleTextRenderingDefault(false);

                            RunningAppDialog dlg = new RunningAppDialog(appInfo, projectDir);
                            DialogResult res = dlg.ShowDialog();

                            if (res == DialogResult.Ignore || res == DialogResult.Cancel) {
                                return;
                            }
                            if (res == DialogResult.OK) {
                                forceRestart = true;
                            }
                        } else {
                            // Ứng dụng chỉ chạy ngầm trong khay hệ thống: không cần làm phiền bằng hộp thoại,
                            // đóng phiên ngầm và khởi động ngay phiên mới cùng hoạt ảnh
                            KillRunningApp(appInfo);
                            Thread.Sleep(300);
                            forceRestart = true;
                        }
                    }
                }

                // 4. Khởi chạy phiên ứng dụng mới cùng hoạt ảnh
                LaunchCodexWithAnimation(scriptPath, projectDir, targetExe, args, forceRestart);

                // 5. Khởi chạy Bạch Long Desktop Pet mượt mà nếu bật liên kết
                LaunchDesktopPetIfEnabled(projectDir, args);

            } catch (Exception ex) {
                MessageBox.Show("Lỗi: " + ex.Message, "Codex Startup", MessageBoxButtons.OK, MessageBoxIcon.Error);
            } finally {
                if (singleInstanceMutex != null) {
                    try { singleInstanceMutex.ReleaseMutex(); } catch {}
                    singleInstanceMutex.Dispose();
                }
            }
        }

        private static void LaunchDesktopPetIfEnabled(string projectDir, string[] args) {
            foreach (string arg in args) {
                if (arg == "--from-desktop-pet") return;
            }
            if (Environment.GetEnvironmentVariable("CODEX_LAUNCHED_FROM_PET") == "1") return;

            try {
                string syncPath = Path.Combine(projectDir, "sync-settings.json");
                if (!File.Exists(syncPath)) {
                    string altPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "sync-settings.json");
                    if (File.Exists(altPath)) syncPath = altPath;
                }
                if (!File.Exists(syncPath)) return;

                string json = File.ReadAllText(syncPath, Encoding.UTF8);
                if (!json.Contains("\"syncDesktopPet\": true") && !json.Contains("\"syncDesktopPet\":true")) {
                    return;
                }

                // Kiểm tra xem Bạch Long Desktop Pet có đang chạy hay không
                bool isRunning = false;
                foreach (Process p in Process.GetProcesses()) {
                    try {
                        string name = p.ProcessName.ToLowerInvariant();
                        if (name.Contains("bailongenhanced") || name.Contains("pythonw")) {
                            isRunning = true;
                            break;
                        }
                    } catch {}
                }
                if (isRunning) return;

                string[] candidates = new string[] {
                    Path.GetFullPath(Path.Combine(projectDir, "..\\codex-bailong-desktop-pet\\Khởi Động Bạch Long.vbs")),
                    Path.GetFullPath(Path.Combine(projectDir, "..\\codex-bailong-desktop-pet\\Khoi Dong Bach Long.vbs")),
                    Path.GetFullPath(Path.Combine(projectDir, "..\\codex-bailong-desktop-pet\\Khoi Dong Bach Long.bat")),
                    Path.GetFullPath(Path.Combine(projectDir, "..\\BailongEnhanced\\Khởi Động Bạch Long.vbs")),
                };

                string petScript = null;
                foreach (string c in candidates) {
                    if (File.Exists(c)) { petScript = c; break; }
                }
                if (string.IsNullOrEmpty(petScript)) return;

                ThreadPool.QueueUserWorkItem(state => {
                    try {
                        Thread.Sleep(1600);
                        string workingDir = Path.GetDirectoryName(petScript);
                        ProcessStartInfo psiPet = new ProcessStartInfo();
                        psiPet.WorkingDirectory = workingDir;
                        psiPet.UseShellExecute = false;
                        psiPet.CreateNoWindow = true;
                        psiPet.EnvironmentVariables["CODEX_LAUNCHED_FROM_ANIMATION"] = "1";

                        if (petScript.EndsWith(".vbs", StringComparison.OrdinalIgnoreCase)) {
                            psiPet.FileName = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "wscript.exe");
                            psiPet.Arguments = "\"" + petScript + "\" --from-startup-animation";
                        } else {
                            psiPet.FileName = "cmd.exe";
                            psiPet.Arguments = "/c \"" + petScript + "\" --from-startup-animation";
                        }
                        Process.Start(psiPet);
                    } catch {}
                });
            } catch {}
        }

        public static string FindOfficialExecutable(string customPath) {
            if (!string.IsNullOrEmpty(customPath) && File.Exists(customPath)) {
                return Path.GetFullPath(customPath);
            }

            // 1. Kiểm tra nhanh các thư mục chuẩn trên máy (0ms, không tốn CPU)
            string localAppData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string progFilesX86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            string localPrograms = Path.Combine(localAppData, "Programs\\Codex");

            string[] candidates = new string[] {
                Path.Combine(localPrograms, "ChatGPT.exe"),
                Path.Combine(localPrograms, "Codex.exe"),
                Path.Combine(localAppData, "Programs\\ChatGPT\\ChatGPT.exe"),
                Path.Combine(localAppData, "OpenAI\\Codex\\Codex.exe"),
                Path.Combine(progFiles, "OpenAI\\Codex\\Codex.exe"),
                Path.Combine(progFiles, "Codex\\Codex.exe"),
                Path.Combine(progFilesX86, "OpenAI\\Codex\\Codex.exe")
            };

            foreach (string c in candidates) {
                if (File.Exists(c)) return Path.GetFullPath(c);
            }

            // 2. Kiểm tra các tiến trình ChatGPT / Codex đang chạy thực tế trên máy
            try {
                string baseDir = AppDomain.CurrentDomain.BaseDirectory;
                foreach (string name in new string[] { "ChatGPT", "Codex" }) {
                    foreach (Process proc in Process.GetProcessesByName(name)) {
                        string p = GetProcessPathSafe(proc);
                        if (!string.IsNullOrEmpty(p) && File.Exists(p)) {
                            if (string.IsNullOrEmpty(baseDir) || !p.StartsWith(baseDir, StringComparison.OrdinalIgnoreCase)) {
                                if (p.EndsWith("ChatGPT.exe", StringComparison.OrdinalIgnoreCase) || p.EndsWith("Codex.exe", StringComparison.OrdinalIgnoreCase)) {
                                    if (p.ToLowerInvariant().Contains("windowsapps")) {
                                        EnsureJunction(Path.GetDirectoryName(p), localPrograms);
                                        foreach (string exeName in new string[] { "ChatGPT.exe", "Codex.exe" }) {
                                            string cand = Path.Combine(localPrograms, exeName);
                                            if (File.Exists(cand)) return Path.GetFullPath(cand);
                                        }
                                    }
                                    return Path.GetFullPath(p);
                                }
                            }
                        }
                    }
                }
            } catch {}

            // 3. Quét gói WindowsApps (OpenAI.Codex) từ Microsoft Store (xử lý an toàn khi có nhiều gói phụ)
            try {
                ProcessStartInfo psi = new ProcessStartInfo {
                    FileName = "powershell",
                    Arguments = "-NoProfile -Command \"Get-AppxPackage *OpenAI* | ForEach-Object { $l = $_.InstallLocation; if ($l) { foreach ($s in @('app\\ChatGPT.exe', 'app\\Codex.exe', 'ChatGPT.exe', 'Codex.exe')) { $p = Join-Path $l $s; if (Test-Path -LiteralPath $p) { $p; break } } } } | Select-Object -First 1\"",
                    CreateNoWindow = true,
                    UseShellExecute = false,
                    RedirectStandardOutput = true
                };
                using (Process p = Process.Start(psi)) {
                    string foundExe = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit(5000);
                    if (!string.IsNullOrEmpty(foundExe) && File.Exists(foundExe)) {
                        string appDir = Path.GetDirectoryName(foundExe);
                        EnsureJunction(appDir, localPrograms);

                        foreach (string name in new string[] { "ChatGPT.exe", "Codex.exe" }) {
                            string candidate = Path.Combine(localPrograms, name);
                            if (File.Exists(candidate)) return Path.GetFullPath(candidate);
                        }

                        return Path.GetFullPath(foundExe);
                    }
                }
            } catch {}

            return null;
        }

        private static void EnsureJunction(string targetDir, string junctionPath) {
            try {
                bool validJunction = false;
                foreach (string name in new string[] { "ChatGPT.exe", "Codex.exe" }) {
                    if (File.Exists(Path.Combine(junctionPath, name))) { validJunction = true; break; }
                }
                if (!validJunction) {
                    try {
                        ProcessStartInfo psiRm = new ProcessStartInfo {
                            FileName = "cmd.exe",
                            Arguments = "/c rmdir \"" + junctionPath + "\"",
                            CreateNoWindow = true,
                            UseShellExecute = false
                        };
                        using (Process pRm = Process.Start(psiRm)) { pRm.WaitForExit(500); }
                    } catch {}

                    ProcessStartInfo psiLink = new ProcessStartInfo {
                        FileName = "cmd.exe",
                        Arguments = "/c mklink /J \"" + junctionPath + "\" \"" + targetDir + "\"",
                        CreateNoWindow = true,
                        UseShellExecute = false
                    };
                    using (Process pLink = Process.Start(psiLink)) {
                        pLink.WaitForExit(1000);
                    }
                }
            } catch {}
        }

        public static RunningAppInfo DetectRunningApp(string officialExePath, string projectDir) {
            RunningAppInfo info = new RunningAppInfo();
            info.ExecutablePath = officialExePath;
            info.DisplayName = Path.GetFileNameWithoutExtension(officialExePath);
            if (string.Equals(info.DisplayName, "ChatGPT", StringComparison.OrdinalIgnoreCase)) {
                info.DisplayName = "ChatGPT";
            } else {
                info.DisplayName = "Codex";
            }

            RefreshAppStatus(info, projectDir);
            return info;
        }

        public static void RefreshAppStatus(RunningAppInfo info, string projectDir = null) {
            info.ProcessIds.Clear();
            info.HasVisibleWindow = false;
            info.MainWindowHandle = IntPtr.Zero;
            info.WindowTitle = string.Empty;

            int currentPid = Process.GetCurrentProcess().Id;
            string targetPath = (info.ExecutablePath ?? string.Empty).ToLowerInvariant();

            // Tìm toàn bộ tiến trình có tên tương ứng
            List<Process> candidates = new List<Process>();
            candidates.AddRange(Process.GetProcessesByName("ChatGPT"));
            candidates.AddRange(Process.GetProcessesByName("Codex"));

            HashSet<int> matchedPids = new HashSet<int>();

            foreach (Process p in candidates) {
                if (p.Id == currentPid) continue;

                string procPath = GetProcessPathSafe(p);
                if (string.IsNullOrEmpty(procPath)) continue;

                // Loại trừ bất kỳ tiến trình nào chạy từ chính thư mục mã nguồn dự án
                if (!string.IsNullOrEmpty(projectDir) && procPath.StartsWith(projectDir, StringComparison.OrdinalIgnoreCase)) {
                    continue;
                }

                // Kiểm tra xem có đúng đường dẫn ứng dụng chính thức hay không
                bool isTargetAppx = targetPath.Contains("openai.codex") || targetPath.Contains("programs\\codex");
                bool isProcAppx = procPath.ToLowerInvariant().Contains("openai.codex") || procPath.ToLowerInvariant().Contains("programs\\codex");

                bool isMatch = string.Equals(procPath, targetPath, StringComparison.OrdinalIgnoreCase);
                if (!isMatch && isTargetAppx && isProcAppx) {
                    isMatch = true;
                }

                if (isMatch) {
                    matchedPids.Add(p.Id);
                }
            }

            info.ProcessIds.AddRange(matchedPids);

            if (matchedPids.Count == 0) return;

            // Tìm cửa sổ của các tiến trình đó bằng EnumWindows
            IntPtr foundHwnd = IntPtr.Zero;
            string foundTitle = string.Empty;
            bool foundVisible = false;

            NativeMethods.EnumWindows((hWnd, lParam) => {
                uint pid;
                NativeMethods.GetWindowThreadProcessId(hWnd, out pid);
                if (matchedPids.Contains((int)pid)) {
                    StringBuilder sb = new StringBuilder(256);
                    NativeMethods.GetWindowText(hWnd, sb, 256);
                    string title = sb.ToString().Trim();
                    if (!string.IsNullOrEmpty(title) && title != "Default IME" && title != "MSCTFIME UI") {
                        bool vis = NativeMethods.IsWindowVisible(hWnd);
                        if (!foundVisible || vis) {
                            foundHwnd = hWnd;
                            foundTitle = title;
                            foundVisible = vis;
                        }
                        if (vis) {
                            return false; // Đã tìm thấy cửa sổ đang hiển thị, dừng duyệt
                        }
                    }
                }
                return true;
            }, IntPtr.Zero);

            if (foundHwnd != IntPtr.Zero) {
                info.HasVisibleWindow = foundVisible;
                info.MainWindowHandle = foundHwnd;
                info.WindowTitle = foundTitle;
            }
        }

        private static string GetProcessPathSafe(Process proc) {
            try {
                if (proc.MainModule != null && !string.IsNullOrEmpty(proc.MainModule.FileName)) {
                    return Path.GetFullPath(proc.MainModule.FileName);
                }
            } catch {}

            IntPtr hProc = NativeMethods.OpenProcess(NativeMethods.PROCESS_QUERY_LIMITED_INFORMATION, false, proc.Id);
            if (hProc != IntPtr.Zero) {
                try {
                    StringBuilder sb = new StringBuilder(1024);
                    int size = sb.Capacity;
                    if (NativeMethods.QueryFullProcessImageName(hProc, 0, sb, ref size)) {
                        return Path.GetFullPath(sb.ToString());
                    }
                } catch {} finally {
                    NativeMethods.CloseHandle(hProc);
                }
            }

            return null;
        }

        public static void KillRunningApp(RunningAppInfo info) {
            if (info == null || info.ProcessIds == null || info.ProcessIds.Count == 0) return;

            // 1. Gửi yêu cầu đóng lịch sự tới cửa sổ chính nếu có
            if (info.MainWindowHandle != IntPtr.Zero) {
                try {
                    NativeMethods.PostMessage(info.MainWindowHandle, NativeMethods.WM_CLOSE, IntPtr.Zero, IntPtr.Zero);
                } catch {}
            }

            // 2. Yêu cầu các tiến trình mục tiêu đóng an toàn (đóng bình thường)
            List<Process> targetProcs = new List<Process>();
            foreach (int pid in info.ProcessIds) {
                try {
                    Process p = Process.GetProcessById(pid);
                    if (!p.HasExited) {
                        p.CloseMainWindow();
                        targetProcs.Add(p);
                    }
                } catch {}
            }

            // 3. Chờ tối đa 2500ms để tiến trình tự giải phóng tài nguyên
            DateTime deadline = DateTime.Now.AddMilliseconds(2500);
            while (DateTime.Now < deadline && targetProcs.Count > 0) {
                targetProcs.RemoveAll(p => {
                    try { return p.HasExited; } catch { return true; }
                });
                if (targetProcs.Count > 0) Thread.Sleep(100);
            }

            // 4. Nếu người dùng chọn "Đóng và khởi động lại" mà tiến trình bị treo sau timeout,
            // mới dừng riêng tiến trình đó (chỉ trên đúng các PID đã xác định)
            foreach (Process p in targetProcs) {
                try {
                    if (!p.HasExited) p.Kill();
                } catch {}
            }
        }

        private static string FindNodeExecutable() {
            try {
                ProcessStartInfo psi = new ProcessStartInfo {
                    FileName = "where.exe",
                    Arguments = "node",
                    CreateNoWindow = true,
                    UseShellExecute = false,
                    RedirectStandardOutput = true
                };
                using (Process p = Process.Start(psi)) {
                    string output = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit(1000);
                    if (!string.IsNullOrEmpty(output)) {
                        string[] lines = output.Split(new char[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
                        if (lines.Length > 0 && File.Exists(lines[0].Trim())) {
                            return lines[0].Trim();
                        }
                    }
                }
            } catch {}

            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string progFilesX86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

            string[] candidates = new string[] {
                Path.Combine(progFiles, "nodejs\\node.exe"),
                Path.Combine(progFilesX86, "nodejs\\node.exe"),
                Path.Combine(localApp, "Programs\\node\\node.exe")
            };
            foreach (string c in candidates) {
                if (File.Exists(c)) return c;
            }

            return "node";
        }

        private static void LaunchCodexWithAnimation(string scriptPath, string projectDir, string targetExe, string[] args, bool forceRestart = false) {
            // Giải phóng mutex trước khi bàn giao quyền khởi chạy
            if (singleInstanceMutex != null) {
                try {
                    singleInstanceMutex.ReleaseMutex();
                    singleInstanceMutex.Dispose();
                } catch {}
                singleInstanceMutex = null;
            }

            string nodeExe = FindNodeExecutable();

            string extraArgs = "";
            bool isRestart = forceRestart;
            if (args != null) {
                foreach (string a in args) {
                    string clean = (a ?? string.Empty).Trim('"', ' ', '\'');
                    if (string.Equals(clean, "--from-desktop-pet", StringComparison.OrdinalIgnoreCase)) extraArgs += " --from-desktop-pet";
                    if (string.Equals(clean, "--restart", StringComparison.OrdinalIgnoreCase) || string.Equals(clean, "--force", StringComparison.OrdinalIgnoreCase)) isRestart = true;
                }
            }

            // Chỉ truyền --force khi người dùng bấm rõ ràng "Đóng và khởi động lại" (--restart) hoặc khởi động lại phiên ngầm
            string forceFlag = isRestart ? " --force" : "";

            ProcessStartInfo psi = new ProcessStartInfo {
                FileName = nodeExe,
                Arguments = "\"" + scriptPath + "\" --executable \"" + targetExe + "\"" + forceFlag + extraArgs,
                WorkingDirectory = projectDir,
                CreateNoWindow = true,
                UseShellExecute = false
            };

            try {
                Process.Start(psi);
            } catch (Exception ex) {
                MessageBox.Show("Không thể khởi chạy Node.js: " + ex.Message, "Khởi động Codex", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }
    }
}
