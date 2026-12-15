// ROBOX IN THIS WORLD Studio — 10 video agents, job board, frames per video, upload scheduler, YouTube analysis, heat guard.
// Modern dark UI (Ui.cs). Agents run DETACHED (cmd.exe writes their log), so closing or updating this window never kills them;
// on start the app adopts agents that are still running (work/_studio/agents/agentNN.json).
// Build: studio_app\build.bat
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

namespace RoboxKitStudio
{
    static class P
    {
        public static string Kit;
        public static string Python = @"python";
        public static string Claude = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), @".local\bin\claude.exe");
        public static string Studio { get { return Path.Combine(Kit, "work", "_studio"); } }
        public static string Logs { get { return Path.Combine(Studio, "logs"); } }
        public static string Prompts { get { return Path.Combine(Studio, "prompts"); } }
        public static string AgentsDir { get { return Path.Combine(Studio, "agents"); } }
        public static string Tools { get { return Path.Combine(Kit, "tools"); } }
        public static string Settings { get { return Path.Combine(Studio, "studio_exe.json"); } }

        public static void Init()
        {
            string here = AppDomain.CurrentDomain.BaseDirectory;
            foreach (var d in new[] { here, Path.GetDirectoryName(here.TrimEnd('\\')), @"C:\RoboxKit" })
                if (d != null && File.Exists(Path.Combine(d, "AGENTS.md"))) { Kit = d; break; }
            if (Kit == null) Kit = @"C:\RoboxKit";
            foreach (var d in new[] { Studio, Logs, Prompts, AgentsDir }) Directory.CreateDirectory(d);
        }
    }

    class Agent
    {
        public int N;
        public ComboBox Engine, Model, Profile; public TextBox Topic; public Toggle Loop; public Label Status; public Panel Dot;
        public Btn BStart, BStop, BLog; public RoundPanel Card;
        public Color DotColor = Th.Muted;
        public int ModelIdx, Fails, Runs; public long LastLen, StartLen; public DateTime LastGrowth, Started; public bool HangKill, QuotaKill, StopRequested; public DateTime NextQuotaCheck;
        public string RunModel = "", Frames = "";
        public Process Proc; public DateTime RestartAt = DateTime.MaxValue;
        public string Name { get { return "agent" + N.ToString("00"); } }
        public string LogPath { get { return Path.Combine(P.Logs, Name + ".log"); } }
        public string StatePath { get { return Path.Combine(P.AgentsDir, Name + ".json"); } }
        public bool Running { get { try { return Proc != null && !Proc.HasExited; } catch { return false; } } }
    }

    class MainForm : Form
    {
        static readonly Encoding U8 = new UTF8Encoding(false);   // no BOM: the Python tools read these files
        const int NAGENTS = 10;
        static readonly string[] ENGINES = { "Off", "OpenCode", "Antigravity (agy)", "Gemini CLI", "Qwen Code", "API gateway", "Claude Code", "Custom" };
        const string DEFAULT_MODELS = "auto";
        // "auto" = best first; the first model that is not blocked (out of quota / credits / broken) is used.
        // Entries may name another engine: agy:<model>, api:<profile>[:<model>], gemini:<m>, qwen:<m>, claude:<m>, opencode:<m>
        static readonly string[] BEST = { "coarena/deepseek-v4-1-flash-1017", "coarena/gemini-3-8-flash", "google/gemini-3.8-flash", "google/gemini-3.5-flash",
            "opencode/deepseek-v4.1-flash-free", "opencode/glm-5.3-flash-free", "opencode/mimo-v2.6-flash-free", "opencode/minimax-m3.1-flash-free",
            "opencode/nemotron-3.5-super-vl-free", "opencode/longcat-2.5-free", "opencode/big-pickle", "google/gemini-3.5-flash-lite" };
        List<string> keyedProfiles = new List<string>();
        Dictionary<string, DateTime> blocked = new Dictionary<string, DateTime>();
        string HealthPath { get { return Path.Combine(P.Studio, "model_health.json"); } }
        static readonly Regex Ansi = new Regex(@"\x1b\[[0-9;?]*[A-Za-z]");
        static readonly Regex QuotaRx = new Regex(
            @"usage is used up|free usage|usage limit|rate.?limit|quota|not part of the free tier|insufficient.?(credit|balance|funds)|no credits?|out of credits?|add credits|credit balance|\b402\b|\b429\b|billing|payment required|unauthori[sz]ed|invalid api key|model.{0,40}not (found|supported|available)|Not logged in|is not recognized as an internal",
            RegexOptions.IgnoreCase);
        readonly Dictionary<string, List<string>> modelLists = new Dictionary<string, List<string>>();
        List<string> profileNames = new List<string>();
        readonly List<Agent> agents = new List<Agent>();
        readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        Dictionary<string, object> cfg = new Dictionary<string, object>();

        readonly List<NavItem> nav = new List<NavItem>();
        readonly List<Panel> pages = new List<Panel>();
        int page;
        ListView lvJobs, lvQueue, lvLocks, lvHist, lvActivity;
        TextBox tbPlan, tbTimes, tbReport, tbChannels, tbPrompt, tbLog, tbCustom, tbPython, tbNewJob;
        ComboBox cbPerm, cbMode; NumericUpDown nuBlender, nuGap, nuHeat;
        Toggle tgAutoUpload;
        Label lblKey, lblUpload, lblAnalysis, lblModels, lblLogTitle, lblSchedMode;
        Chip chTemp, chRun;
        StatTile tAgents, tVideos, tRender, tUpload, tNext, tTemp;
        Timer tFast, tSlow;
        DateTime nextUpload = DateTime.MaxValue, nextGuardCheck = DateTime.MinValue, nextProgress = DateTime.MinValue;
        bool busyState, busyProgress, uploadRunning, analysisRunning, awake;
        Agent logAgent;
        public static string StartArg = ""; public static int StartPage = 0;

        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, string l);
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint flags);
        static void Cue(TextBox tb, string text) { tb.HandleCreated += (s, e) => SendMessage(tb.Handle, 0x1501, (IntPtr)1, text); }

        // ============================================================ window
        public MainForm()
        {
            Text = "Leos World Studio"; FormBorderStyle = FormBorderStyle.None; var ic = UiX.AppIcon(); if (ic != null) Icon = ic; StartPosition = FormStartPosition.CenterScreen;
            Size = new Size(1340, 870); MinimumSize = new Size(1120, 720); BackColor = Th.Bg; ForeColor = Th.Text; Font = Th.F(9.5f);
            Padding = new Padding(3); DoubleBuffered = true;
            LoadCfg();

            var host = new Panel { Dock = DockStyle.Fill, BackColor = Th.Bg, Padding = new Padding(0, 0, 12, 12) };
            var content = new RoundPanel { Dock = DockStyle.Fill, Fill = Th.Content, Line = Th.Border, Radius = 16, Padding = new Padding(26, 20, 26, 20) };
            content.BackColor = Th.Bg; host.Controls.Add(content);
            pages.Add(BuildHome()); pages.Add(BuildAgents()); pages.Add(BuildVideos()); pages.Add(BuildSchedule());
            pages.Add(BuildAnalysis()); pages.Add(BuildLogs()); pages.Add(BuildSettings());
            foreach (var p in pages) { p.Dock = DockStyle.Fill; p.Visible = false; content.Controls.Add(p); }

            Controls.Add(host); Controls.Add(BuildSidebar()); Controls.Add(BuildTitleBar());
            ShowPage(Math.Max(0, Math.Min(6, StartPage)));

            tFast = new Timer { Interval = 2000 }; tFast.Tick += (s, e) => FastTick(); tFast.Start();
            tSlow = new Timer { Interval = 6000 }; tSlow.Tick += (s, e) => SlowTick(); tSlow.Start();
            FormClosing += OnClosing;
            Shown += (s, e) => {
                int pref = 2; UiX.DwmSetWindowAttribute(Handle, 33, ref pref, 4);       // Windows 11 rounded corners
                int dark = 1; UiX.DwmSetWindowAttribute(Handle, 20, ref dark, 4);
                UiX.DarkAll(this);
                ActiveControl = null;
                LoadHealth(); AdoptRunning(); SlowTick(); RefreshPlan(); LoadReport(); LoadModelLists(); EnsureGuard();
                if (StartArg.Length > 0)
                {
                    int k = 0;
                    foreach (var a in agents)
                        if (!a.Running && ((StartArg == "all" && a.Engine.Text != "Off") || StartArg.Split(',').Contains(a.N.ToString())))
                            a.RestartAt = DateTime.Now.AddSeconds(3 + 4 * k++);
                }
            };
        }

        protected override CreateParams CreateParams { get { var cp = base.CreateParams; cp.ClassStyle |= 0x20000; return cp; } }   // drop shadow

        protected override void WndProc(ref Message m)
        {
            if (m.Msg == 0x84 && WindowState == FormWindowState.Normal)          // WM_NCHITTEST: resize from the 3 px frame
            {
                base.WndProc(ref m);
                var pt = PointToClient(new Point(m.LParam.ToInt32() & 0xffff, m.LParam.ToInt32() >> 16)); int g = 6;
                bool l = pt.X < g, r = pt.X > Width - g, t = pt.Y < g, b = pt.Y > Height - g;
                if (t && l) m.Result = (IntPtr)13; else if (t && r) m.Result = (IntPtr)14; else if (b && l) m.Result = (IntPtr)16; else if (b && r) m.Result = (IntPtr)17;
                else if (l) m.Result = (IntPtr)10; else if (r) m.Result = (IntPtr)11; else if (t) m.Result = (IntPtr)12; else if (b) m.Result = (IntPtr)15;
                return;
            }
            base.WndProc(ref m);
        }

        void Drag(object s, MouseEventArgs e)
        {
            if (e.Button != MouseButtons.Left) return;
            if (e.Clicks == 2) { ToggleMax(); return; }
            UiX.ReleaseCapture(); UiX.SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero);
        }

        void ToggleMax()
        {
            if (WindowState == FormWindowState.Maximized) WindowState = FormWindowState.Normal;
            else { MaximizedBounds = Screen.FromHandle(Handle).WorkingArea; WindowState = FormWindowState.Maximized; }
        }

        Control BuildTitleBar()
        {
            var bar = new Panel { Dock = DockStyle.Top, Height = 46, BackColor = Th.Bg };
            var logo = new Panel { Location = new Point(14, 5), Size = new Size(36, 36), BackColor = Th.Bg };
            logo.Paint += (s, e) => {
                e.Graphics.InterpolationMode = System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                if (UiX.Logo != null) e.Graphics.DrawImage(UiX.Logo, 0, 0, 36, 36);
            };
            var name = new Label { Text = "Leos World Studio", Font = Th.F(10.5f, FontStyle.Bold), ForeColor = Th.Text, AutoSize = true, Location = new Point(56, 14), BackColor = Th.Bg };
            bar.Controls.Add(logo); bar.Controls.Add(name);
            var close = new Btn("", BtnKind.Ghost, "\uE8BB") { Width = 44, Height = 34, Anchor = AnchorStyles.Top | AnchorStyles.Right };
            var max = new Btn("", BtnKind.Ghost, "\uE922") { Width = 44, Height = 34, Anchor = AnchorStyles.Top | AnchorStyles.Right };
            var min = new Btn("", BtnKind.Ghost, "\uE921") { Width = 44, Height = 34, Anchor = AnchorStyles.Top | AnchorStyles.Right };
            var refresh = new Btn("", BtnKind.Ghost, "\uE72C") { Width = 44, Height = 34, Anchor = AnchorStyles.Top | AnchorStyles.Right };
            close.Click += (s, e) => Close(); max.Click += (s, e) => ToggleMax(); min.Click += (s, e) => WindowState = FormWindowState.Minimized;
            refresh.Click += (s, e) => { SlowTick(); RunProgress(); RefreshPlan(); LoadModelLists(); };
            int x = 1340 - 3 - 52;
            foreach (var b in new[] { close, max, min, refresh }) { b.Location = new Point(x, 6); x -= 48; bar.Controls.Add(b); }
            bar.Resize += (s, e) => { int xx = bar.Width - 52; foreach (var b in new[] { close, max, min, refresh }) { b.Left = xx; xx -= 48; } };
            bar.MouseDown += Drag; name.MouseDown += Drag; logo.MouseDown += Drag;
            return bar;
        }

        Control BuildSidebar()
        {
            var side = new Panel { Dock = DockStyle.Left, Width = 226, BackColor = Th.Bg, Padding = new Padding(8, 6, 10, 12) };
            var list = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown, WrapContents = false, BackColor = Th.Bg };
            string[,] items = { { "\uE80F", "Ana sayfa" }, { "\uE716", "Ajanlar" }, { "\uE714", "Videolar" }, { "\uE787", "Yükleme takvimi" },
                                { "\uE9D2", "YouTube analizi" }, { "\uE8A5", "Kayıtlar" }, { "\uE713", "Ayarlar" } };
            for (int i = 0; i < items.GetLength(0); i++)
            {
                int k = i; var n = new NavItem(items[i, 0], items[i, 1]) { Width = 206, Dock = DockStyle.None, Margin = new Padding(0, 1, 0, 1) };
                n.Click += (s, e) => ShowPage(k); nav.Add(n); list.Controls.Add(n);
            }
            var bottom = new Panel { Dock = DockStyle.Bottom, Height = 214, BackColor = Th.Bg };
            chTemp = new Chip("Sıcaklık: —") { Outline = false, Dot = Th.Ok, Location = new Point(8, 4) };
            var lAuto = new Label { Text = "Otomatik yükleme", Font = Th.F(9.5f), ForeColor = Th.Text, AutoSize = true, Location = new Point(12, 52), BackColor = Th.Bg };
            tgAutoUpload = new Toggle { Location = new Point(162, 50), Checked = C("auto_upload", "False") == "True" };
            tgAutoUpload.CheckedChanged += (s, e) => { nextUpload = tgAutoUpload.Checked ? DateTime.Now.AddSeconds(5) : DateTime.MaxValue; SaveCfg(); UpdateSchedLabel(); };
            if (tgAutoUpload.Checked) nextUpload = DateTime.Now.AddMinutes(1);
            var startAll = new Btn("Hepsini başlat", BtnKind.Primary, "\uE768") { Location = new Point(8, 84), Width = 198, Height = 40 };
            startAll.Click += (s, e) => StartAll10();
            var stop = new Btn("Hepsini durdur (basılı tut)", BtnKind.Danger) { Location = new Point(8, 132), Width = 198, Height = 44, HoldMs = 1200 };
            stop.Held += (s, e) => { foreach (var a in agents) StopAgent(a); };
            var foot = new Label { Text = "Ajanlar pencere kapansa da çalışır", Font = Th.F(8f), ForeColor = Th.Muted, AutoSize = true, Location = new Point(10, 188), BackColor = Th.Bg };
            foreach (Control c in new Control[] { chTemp, lAuto, tgAutoUpload, startAll, stop, foot }) bottom.Controls.Add(c);
            side.Controls.Add(list); side.Controls.Add(bottom);
            return side;
        }

        void ShowPage(int k)
        {
            page = k;
            for (int i = 0; i < pages.Count; i++) { pages[i].Visible = i == k; nav[i].Selected = i == k; }
            if (k == 5) ShowLog();
            if (k == 2) RunProgress();
        }

        static Panel NewPage() { return new Panel { BackColor = Th.Content }; }

        /// Adds `fill` and the top rows (given top-to-bottom) so they dock in that visual order.
        static void Stack(Panel page, Control fill, params Control[] tops)
        {
            if (fill != null) page.Controls.Add(fill);
            for (int i = tops.Length - 1; i >= 0; i--) page.Controls.Add(tops[i]);
        }

        static RoundPanel CardFill(Control inner, string title = null)
        {
            var c = new RoundPanel { Dock = DockStyle.Fill, Fill = Th.Card, Radius = 14, Padding = new Padding(14, title != null ? 40 : 12, 14, 12) };
            if (title != null)
            {
                var l = new Label { Text = title, Font = Th.F(10f, FontStyle.Bold), ForeColor = Th.Text, AutoSize = true, Location = new Point(16, 13) };
                c.Controls.Add(l);
            }
            inner.Dock = DockStyle.Fill; c.Controls.Add(inner); return c;
        }

        // ============================================================ settings
        void LoadCfg()
        {
            try { if (File.Exists(P.Settings)) cfg = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(P.Settings, Encoding.UTF8)); } catch { }
            if (cfg == null) cfg = new Dictionary<string, object>();
            if (cfg.ContainsKey("python") && File.Exists(cfg["python"].ToString())) P.Python = cfg["python"].ToString();
        }
        string C(string k, string def) { object v; return cfg.TryGetValue(k, out v) && v != null ? v.ToString() : def; }

        void SaveCfg()
        {
            if (tbPython == null || tgAutoUpload == null) return;
            cfg["python"] = tbPython.Text.Trim(); if (File.Exists(tbPython.Text.Trim())) P.Python = tbPython.Text.Trim();
            cfg["perm"] = cbPerm.Text; cfg["custom"] = tbCustom.Text; cfg["auto_upload"] = tgAutoUpload.Checked;
            var ag = new ArrayList();
            foreach (var a in agents)
                ag.Add(new Dictionary<string, object> { { "engine", a.Engine.Text }, { "model", a.Model.Text }, { "topic", a.Topic.Text }, { "profile", a.Profile.Text }, { "loop", a.Loop.Checked } });
            cfg["agents"] = ag;
            File.WriteAllText(P.Settings, json.Serialize(cfg), U8);
            File.WriteAllText(Path.Combine(P.Studio, "limits.json"), "{\"max_blender\": " + (int)nuBlender.Value + ", \"shutdown_c\": " + (int)nuHeat.Value + "}", U8);
            File.WriteAllText(Path.Combine(P.Studio, "agent_prompt.txt"), tbPrompt.Text, U8);
        }

        Dictionary<string, object> Limits()
        {
            try { return json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(P.Studio, "limits.json"), Encoding.UTF8)); }
            catch { return new Dictionary<string, object>(); }
        }

        // ============================================================ HOME
        Panel BuildHome()
        {
            var pg = NewPage();
            var head = UiX.Header("Ana sayfa", "10 ajan aynı anda video yapar; biten videolar sırayla ve saatinde YouTube'a yüklenir.");
            var chips = UiX.Row(40);
            chips.Controls.Add(new Chip("Genel bakış"));
            chRun = new Chip("0/10 ajan çalışıyor") { Outline = false, Dot = Th.Muted }; chips.Controls.Add(chRun);
            var tiles = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 120, BackColor = Th.Content, WrapContents = false };
            tAgents = new StatTile("Çalışan ajan"); tVideos = new StatTile("Videolar"); tRender = new StatTile("Render kuyruğu");
            tUpload = new StatTile("Yükleme kuyruğu"); tNext = new StatTile("Sıradaki yayın"); tTemp = new StatTile("Sıcaklık (CPU / GPU)");
            foreach (var t in new[] { tAgents, tVideos, tRender, tUpload, tNext, tTemp }) tiles.Controls.Add(t);
            tiles.Resize += (s, e) => { int w = (tiles.ClientSize.Width - 6 * 12) / 6; foreach (Control c in tiles.Controls) c.Width = Math.Max(140, w); };
            var steps = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 168, BackColor = Th.Content, WrapContents = false };
            var s1 = new StepCard("1", "Modelleri seç", "Her ajana bir veya birkaç model yaz. Kredisi ya da limiti biten model atlanır, sıradaki modele geçilir.");
            var s2 = new StepCard("2", "Hepsini başlat", "10 ajan aynı anda senaryo, ses, sahne ve animasyon yapar. CapCut, Blender ve render sırayla paylaşılır.");
            var s3 = new StepCard("3", "Otomatik yükleme", "Her video bittikten N saat sonra ve bir öncekinden N saat sonra yayınlanır. PC 90 °C'yi geçerse kapanır.");
            foreach (var s in new[] { s1, s2, s3 }) steps.Controls.Add(s);
            steps.Resize += (s, e) => { int w = (steps.ClientSize.Width - 3 * 12) / 3; foreach (Control c in steps.Controls) c.Width = Math.Max(220, w); };
            var actions = UiX.Row(50);
            var bStart = new Btn("Hepsini başlat", BtnKind.Primary, "\uE768") { Height = 38 }; bStart.Click += (s, e) => StartAll10();
            var bCheck = new Btn("Kontrol et", BtnKind.Secondary, "\uE9D9") { Height = 38 }; bCheck.Click += (s, e) => { RunProgress(); ShowPage(2); };
            var bAgents = new Btn("Ajanlara git", BtnKind.Secondary, "\uE716") { Height = 38 }; bAgents.Click += (s, e) => ShowPage(1);
            actions.Controls.Add(bStart); actions.Controls.Add(bCheck); actions.Controls.Add(bAgents);
            lvActivity = UiX.List("Ajan:90", "Model:230", "Video / kareler:220", "Son satır:640");
            Stack(pg, CardFill(lvActivity, "Son etkinlik"), head, chips, tiles, UiX.Gap(6), steps, actions, UiX.Gap(6));
            return pg;
        }

        // ============================================================ AGENTS
        Panel BuildAgents()
        {
            var pg = NewPage();
            var head = UiX.Header("Ajanlar", "Model = auto: kotası olan en iyi model otomatik seçilir. Kredisi/kotası biten model 1 saat boyunca tüm ajanlar için atlanır (agy:… ve api:<profil> da yazılabilir).");
            var bar = UiX.Row(48);
            var b1 = new Btn("Hepsini başlat (10)", BtnKind.Primary, "\uE768"); b1.Click += (s, e) => StartAll10();
            var b2 = new Btn("Açık olanları başlat", BtnKind.Secondary, "\uE768"); b2.Click += (s, e) => { SaveCfg(); int k = 0; foreach (var a in agents) if (a.Engine.Text != "Off" && !a.Running) a.RestartAt = DateTime.Now.AddSeconds(4 * k++); };
            var b3 = new Btn("Kontrol et", BtnKind.Secondary, "\uE9D9"); b3.Click += (s, e) => { RunProgress(); ShowPage(2); };
            var b4 = new Btn("Modelleri yenile", BtnKind.Secondary, "\uE72C"); b4.Click += (s, e) => { lblModels.Text = "modeller yükleniyor…"; LoadModelLists(); };
            var b5 = new Btn("Kaydet", BtnKind.Ghost, "\uE74E"); b5.Click += (s, e) => SaveCfg();
            var b6 = new Btn("Kota bloklarını sıfırla", BtnKind.Ghost, "\uE894");
            b6.Click += (s, e) => { blocked.Clear(); SaveHealth(); foreach (var x in agents) if (!x.Running && x.RestartAt != DateTime.MaxValue) x.RestartAt = DateTime.Now.AddSeconds(3); };
            lblModels = UiX.L("modeller yükleniyor…");
            foreach (Control c in new Control[] { b1, b2, b3, b4, b6, b5, lblModels }) bar.Controls.Add(c);
            var list = new FlowLayoutPanel { FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoScroll = true, BackColor = Th.Content, Padding = new Padding(0, 4, 0, 0) };
            ArrayList saved = cfg.ContainsKey("agents") ? cfg["agents"] as ArrayList : null;
            for (int n = 1; n <= NAGENTS; n++)
            {
                var a = new Agent { N = n };
                string eng = n <= 4 ? "OpenCode" : "Off", mdl = DEFAULT_MODELS, topic = "", prof = ""; bool loop = false;
                if (saved != null && saved.Count >= n)
                {
                    var d = saved[n - 1] as Dictionary<string, object>;
                    if (d != null)
                    {
                        if (d.ContainsKey("engine")) eng = d["engine"].ToString();
                        if (d.ContainsKey("model")) mdl = d["model"].ToString();
                        if (d.ContainsKey("topic")) topic = d["topic"].ToString();
                        if (d.ContainsKey("profile")) prof = d["profile"].ToString();
                        loop = d.ContainsKey("loop") && (bool)d["loop"];
                    }
                }
                if (mdl.Replace(" ", "").StartsWith("coarena/deepseek-v4-1-flash-1017,coarena/gemini-3-8-flash") ||
                    mdl.Replace(" ", "").StartsWith("opencode/deepseek-v4.1-flash-free,coarena/deepseek")) mdl = "auto";
                list.Controls.Add(BuildAgentCard(a, eng, mdl, topic, prof, loop));
                agents.Add(a);
            }
            list.Resize += (s, e) => { if (list.ClientSize.Width < 600) return; foreach (Control c in list.Controls) c.Width = list.ClientSize.Width - 8; };
            var note = new Label { Dock = DockStyle.Bottom, Height = 40, ForeColor = Th.Muted, Font = Th.F(8.5f), BackColor = Th.Content, Padding = new Padding(4, 8, 4, 0),
                Text = "Ortak kaynaklar sırayla kullanılır: CapCut sesi (tek pencere, o sırada fareye dokunma), Blender (Ayarlar'da en fazla 2), render (tek GPU kuyruğu). Bitmiş videolar upload_queue/ klasörüne gider." };
            pg.Controls.Add(list); pg.Controls.Add(note); pg.Controls.Add(bar); pg.Controls.Add(head);
            list.Dock = DockStyle.Fill;
            return pg;
        }

        RoundPanel BuildAgentCard(Agent a, string eng, string mdl, string topic, string prof, bool loop)
        {
            int W = 1000;
            var card = new RoundPanel { Width = W, Height = 100, Fill = Th.Card, Radius = 14, Margin = new Padding(0, 0, 0, 10), Padding = new Padding(0) };
            a.Card = card;
            var badge = new Panel { Location = new Point(16, 16), Size = new Size(30, 30) };
            badge.Paint += (s, e) => {
                e.Graphics.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
                using (var b = new SolidBrush(Th.Input)) e.Graphics.FillEllipse(b, 0, 0, 29, 29);
                using (var f = Th.F(9f, FontStyle.Bold)) TextRenderer.DrawText(e.Graphics, a.N.ToString(), f, new Rectangle(0, 0, 30, 30), Th.Text, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
            };
            var name = new Label { Text = "Ajan " + a.N.ToString("00"), Font = Th.F(10.5f, FontStyle.Bold), ForeColor = Th.Text, AutoSize = true, Location = new Point(56, 20) };
            a.Engine = UiX.Combo(150); a.Engine.Items.AddRange(ENGINES); a.Engine.Location = new Point(140, 14);
            a.Engine.SelectedItem = ENGINES.Contains(eng) ? eng : "Off";
            a.Model = UiX.Combo(W - 300 - 330, true); a.Model.Location = new Point(300, 14); a.Model.Text = mdl; a.Model.DropDownWidth = 380;
                        var lLoop = new Label { Text = "Döngü", Font = Th.F(9f), ForeColor = Th.Muted, AutoSize = true };
            a.Loop = new Toggle { Checked = loop };
            a.BStart = new Btn("Başlat", BtnKind.Primary) { Width = 72 };
            a.BStop = new Btn("Durdur", BtnKind.Secondary) { Width = 70 };
            a.BLog = new Btn("Kayıt", BtnKind.Ghost) { Width = 58 };
            a.Dot = new Panel { Location = new Point(58, 66), Size = new Size(10, 10) };
            a.Dot.Paint += (s, e) => { e.Graphics.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias; using (var b = new SolidBrush(a.DotColor)) e.Graphics.FillEllipse(b, 0, 0, 9, 9); };
            a.Status = new Label { Text = "boşta", Font = Th.F(9f), ForeColor = Th.Muted, AutoSize = false, AutoEllipsis = true, Location = new Point(74, 62), Size = new Size(W - 74 - 336, 20) };
            a.Topic = new TextBox { Text = topic }; Cue(a.Topic, "Konu (boş = otomatik)");
            var topicField = UiX.Field(a.Topic, 196, 30); topicField.Fill = Th.Input;
            a.Profile = UiX.Combo(118, true); a.Profile.Text = prof;
            var aa = a;
            a.BStart.Click += (s, e) => { SaveCfg(); aa.Fails = 0; StartAgent(aa); };
            a.BStop.Click += (s, e) => StopAgent(aa);
            a.BLog.Click += (s, e) => { logAgent = aa; ShowPage(5); };
            a.Engine.SelectedIndexChanged += (s, e) => FillModelItems(aa);
            a.Model.DropDown += (s, e) => FillModelItems(aa);
            a.Profile.DropDown += (s, e) => { aa.Profile.Items.Clear(); aa.Profile.Items.AddRange(profileNames.ToArray()); };
            foreach (Control c in new Control[] { badge, name, a.Engine, a.Model, lLoop, a.Loop, a.BStart, a.BStop, a.BLog, a.Dot, a.Status, topicField, a.Profile }) card.Controls.Add(c);
            badge.BackColor = Th.Card; a.Dot.BackColor = Th.Card;
            Action lay = () => {
                int w = Math.Max(900, card.Width);
                a.Model.SetBounds(300, 14, w - 300 - 330, a.Model.Height);
                lLoop.Location = new Point(w - 318, 19); a.Loop.Location = new Point(w - 270, 17);
                a.BStart.Location = new Point(w - 222, 12); a.BStop.Location = new Point(w - 144, 12); a.BLog.Location = new Point(w - 70, 12);
                a.Status.SetBounds(74, 62, w - 74 - 336, 20);
                topicField.Location = new Point(w - 326, 56); a.Profile.Location = new Point(w - 126, 57);
            };
            card.Resize += (s, e) => lay(); lay();
            return card;
        }

        void SetStatus(Agent a, string text, Color dot)
        {
            if (a.Status.Text != text) a.Status.Text = text;
            a.Status.ForeColor = dot == Th.Muted ? Th.Muted : Th.Text;
            if (a.DotColor != dot) { a.DotColor = dot; a.Dot.Invalidate(); }
        }

        void StartAll10()
        {
            foreach (var a in agents)
            {
                if (a.Engine.Text == "Off") a.Engine.SelectedItem = "OpenCode";
                if (a.Model.Text.Trim().Length == 0) a.Model.Text = DEFAULT_MODELS;
                a.Loop.Checked = true;
            }
            SaveCfg(); int k = 0;
            foreach (var a in agents) if (!a.Running) { a.Fails = 0; a.RestartAt = DateTime.Now.AddSeconds(4 * k++); SetStatus(a, "başlatılıyor…", Th.Warn); }
        }

        string PromptTemplate()
        {
            if (tbPrompt != null && tbPrompt.Text.Trim().Length > 0) return tbPrompt.Text;
            string f = Path.Combine(P.Studio, "agent_prompt.txt");
            return File.Exists(f) ? File.ReadAllText(f, Encoding.UTF8) : DefaultPrompt;
        }

        const string DefaultPrompt =
@"You are ROBOX IN THIS WORLD studio agent {AGENT}. Up to 10 agents work in this kit at the same time; you make ONE complete YouTube Short.
Use the robox MCP for everything. Do not ask questions: decide and keep going.

1. Read guide('rules'), guide('lessons'), guide('realism_vfx'), guide('animation') and yt_report() (what works on the big 'In this world' channels: titles, length, hooks).
2. Job: call studio_board(). {TOPIC_LINE}
   Claim exactly one job with job_claim('{AGENT}'). Never work on a job another agent owns.
3. Make the video end to end like video07: original 'In this world...' story (length from the job notes, default 45-60 s; strong hook in the first 2 s, twist, callback ending;
   short title of 1-3 words + 1 emoji like the top story channels in yt_report),
   Adam voice with capcut_voice_script (if it answers busy, another agent has CapCut: do other work and retry later),
   music as usual (Numbers), realistic: IK cast, real 3D sets for indoors (never an indoor photo HDRI), VFX, good animation, captions.
   Preview every shot and fix problems before rendering. render_final only queues (one GPU): wait with render_status.
   Call job_update('<slug>', '{AGENT}', '<state>', note) at every step.
4. When the final mp4 is done and checked: copy it to upload_queue/<slug>.mp4 and write upload_queue/<slug>.json
   {""title"": ""<short title with 1 emoji> #roblox #inthisworld"", ""description"": ""<2 lines + hashtags + CC-BY credits>"", ""made_for_kids"": false}.
   Then job_update(..., 'upload_queued'). Do NOT upload yourself: the Studio scheduler gives every video its own publish time.
5. Never open or print anything in secrets/. Never kill processes you did not start. Never shut down or sleep the PC.
   If you are completely blocked: job_update(..., 'failed', '<reason>') and stop.";

        static string Q(string s) { return "\"" + (s ?? "").Replace("\"", "") + "\""; }

        void StartAgent(Agent a)
        {
            if (a.Running) return;
            a.RestartAt = DateTime.MaxValue;
            string eng = a.Engine.Text;
            if (eng == "Off") { SetStatus(a, "kapalı (motor seç)", Th.Muted); return; }
            string topicLine = a.Topic.Text.Trim().Length > 0
                ? "Your topic is: \"" + a.Topic.Text.Trim() + "\" — if no open job has it, job_add it first (topic_check it), then claim it."
                : "If there is an open job, take it. If not: inthisworld_auto_topic(), write candidates, topic_check each, job_add the best GOOD one and claim it.";
            string prompt = PromptTemplate().Replace("{AGENT}", a.Name).Replace("{TOPIC_LINE}", topicLine);
            string pf = Path.Combine(P.Prompts, a.Name + ".txt");
            File.WriteAllText(pf, prompt, U8);
            string msg = Q("Read the file work/_studio/prompts/" + a.Name + ".txt completely and do exactly what it says.");
            var models = ModelsOf(a);
            string entry = "";
            if (models.Count > 0)
            {
                int n = models.Count, k = 0, start = a.ModelIdx % n;
                while (k < n && IsBlocked(models[(start + k) % n])) k++;
                if (k == n)
                {
                    DateTime until = models.Select(x => blocked.ContainsKey(x) ? blocked[x] : DateTime.Now).Min();
                    a.RestartAt = until.AddSeconds(10);
                    SetStatus(a, "tüm modellerin kotası/kredisi dolu — " + until.ToString("HH:mm") + "'de tekrar denenecek", Th.Warn);
                    return;
                }
                a.ModelIdx = (start + k) % n; entry = models[a.ModelIdx];
            }
            string m, profR;
            Resolve(entry, eng, a.Profile.Text.Trim(), out eng, out m, out profR);
            a.RunModel = entry;
            string inner;
            switch (eng)
            {
                case "OpenCode": inner = "opencode run --print-logs --log-level ERROR" + (m.Length > 0 ? " -m " + Q(m) : "") + " " + msg; break;
                case "Antigravity (agy)": inner = "agy -p " + msg + (m.Length > 0 ? " --model " + Q(m) : "") + " --dangerously-skip-permissions"; break;
                case "Gemini CLI": inner = "gemini --yolo" + (m.Length > 0 ? " -m " + Q(m) : "") + " -p " + msg; break;
                case "Qwen Code": inner = "qwen --yolo" + (m.Length > 0 ? " -m " + Q(m) : "") + " -p " + msg; break;
                case "API gateway":
                    string prof = profR;
                    if (prof.Length == 0) { SetStatus(a, "önce bir API profili seç", Th.Danger); return; }
                    inner = Q(P.Python) + " " + Q(Path.Combine(P.Tools, "studio.py")) + " worker " + Q(prof) + (m.Length > 0 ? " --model " + Q(m) : ""); break;
                case "Claude Code":
                    string mcp = WriteClaudeMcp();
                    string perm = cbPerm.Text.StartsWith("bypass") ? "bypassPermissions" : "acceptEdits";
                    inner = Q(File.Exists(P.Claude) ? P.Claude : "claude") + " -p --permission-mode " + perm + " --mcp-config " + Q(mcp) + " --output-format text --verbose" +
                            (m.Length > 0 ? " --model " + Q(m) : "") + (perm == "acceptEdits" ? " --allowedTools \"Bash Read Edit Write Glob Grep mcp__robox\"" : "") + " < " + Q(pf); break;
                default:
                    string c = tbCustom.Text.Trim();
                    if (c.Length == 0) { SetStatus(a, "özel komut boş (Ayarlar)", Th.Danger); return; }
                    inner = c.Replace("{PROMPT_FILE}", pf).Replace("{AGENT}", a.Name).Replace("{MODEL}", m); break;
            }
            try
            {
                a.StopRequested = false; a.HangKill = false; a.QuotaKill = false;
                File.AppendAllText(a.LogPath, "\r\n===== " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " start " + eng + (m.Length > 0 ? " [" + m + "]" : "") + " (run " + (a.Runs + 1) + ") =====\r\n", U8);
                a.StartLen = new FileInfo(a.LogPath).Length; a.LastLen = a.StartLen; a.LastGrowth = DateTime.Now;
                // the relay keeps a pipe to the agent (CLIs only stream live into a pipe) and appends every line to the log;
                // it is its own process, so closing this window never stops the agent
                string cmdFile = Path.Combine(P.AgentsDir, a.Name + ".cmd.txt");
                File.WriteAllText(cmdFile, inner, U8);
                string pyw = Path.Combine(Path.GetDirectoryName(P.Python), "pythonw.exe");
                var psi = new ProcessStartInfo(File.Exists(pyw) ? pyw : P.Python, Q(Path.Combine(P.Tools, "agent_relay.py")) + " " + Q(a.LogPath) + " " + Q(cmdFile))
                          { WorkingDirectory = P.Kit, UseShellExecute = false, CreateNoWindow = true };
                psi.EnvironmentVariables["ROBOX_AGENT"] = a.Name;
                psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
                psi.EnvironmentVariables["NO_COLOR"] = "1";
                var p = Process.Start(psi);
                Watch(a, p);
                a.Started = DateTime.Now; a.Runs++;
                SaveAgentState(a);
                SetStatus(a, "çalışıyor [" + Short(entry) + "]", Th.Ok);
                EnsureRunner();
            }
            catch (Exception ex) { SetStatus(a, "başlatılamadı: " + ex.Message, Th.Danger); }
        }

        void Watch(Agent a, Process p)
        {
            a.Proc = p;
            try { p.EnableRaisingEvents = true; p.Exited += (s, e) => { try { BeginInvoke((Action)(() => OnAgentExit(a))); } catch { } }; } catch { }
        }

        void SaveAgentState(Agent a)
        {
            try
            {
                File.WriteAllText(a.StatePath, json.Serialize(new Dictionary<string, object> {
                    { "pid", a.Proc.Id }, { "started", a.Started.ToString("o") }, { "model", a.RunModel }, { "model_idx", a.ModelIdx },
                    { "start_len", a.StartLen }, { "runs", a.Runs }, { "fails", a.Fails } }), U8);
            }
            catch { }
        }

        /// Agents started by an earlier window keep running (detached): take them over.
        void AdoptRunning()
        {
            foreach (var a in agents)
            {
                try
                {
                    if (!File.Exists(a.StatePath)) continue;
                    var d = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(a.StatePath, Encoding.UTF8));
                    int pid = Convert.ToInt32(d["pid"]); var started = DateTime.Parse(d["started"].ToString());
                    Process p; try { p = Process.GetProcessById(pid); } catch { continue; }
                    if (!p.ProcessName.StartsWith("python", StringComparison.OrdinalIgnoreCase) || Math.Abs((p.StartTime - started).TotalSeconds) > 10) continue;
                    a.Started = started; a.RunModel = d["model"].ToString(); a.ModelIdx = Convert.ToInt32(d["model_idx"]);
                    a.StartLen = Convert.ToInt64(d["start_len"]); a.Runs = Convert.ToInt32(d["runs"]); a.Fails = Convert.ToInt32(d["fails"]);
                    a.LastLen = a.StartLen; a.LastGrowth = DateTime.Now;
                    Watch(a, p);
                    SetStatus(a, "devam ediyor [" + Short(a.RunModel) + "]", Th.Ok);
                }
                catch { }
            }
        }

        static string Short(string m) { return string.IsNullOrEmpty(m) ? "-" : m.Split('/').Last(); }

        string WriteClaudeMcp()
        {
            string f = Path.Combine(P.Studio, "mcp_claude.json");
            var d = new Dictionary<string, object> { { "mcpServers", new Dictionary<string, object> {
                { "robox", new Dictionary<string, object> { { "command", P.Python }, { "args", new[] { Path.Combine(P.Kit, "mcp", "robox_mcp.py") } } } } } } };
            File.WriteAllText(f, json.Serialize(d), U8); return f;
        }

        void OnAgentExit(Agent a)
        {
            int code = -1; try { code = a.Proc.ExitCode; } catch { }
            if (code == -1) { var mm = Regex.Match(RunLog(a), @"===== exit (-?\d+) at"); if (mm.Success) code = int.Parse(mm.Groups[1].Value); }   // adopted agent
            try { File.Delete(a.StatePath); } catch { }
            if (a.StopRequested) { SetStatus(a, "durduruldu", Th.Muted); return; }
            string run = RunLog(a);
            bool quota = a.QuotaKill || QuotaRx.IsMatch(run);
            bool early = (DateTime.Now - a.Started).TotalMinutes < 5;
            var models = ModelsOf(a);
            if (a.HangKill || a.QuotaKill || (quota && (DateTime.Now - a.Started).TotalMinutes < 30) || (early && code != 0))
            {
                string why = a.HangKill ? "cevap yok (takıldı)" : (quota ? "kredi/kota bitti" : "hata " + code);
                Block(a.RunModel, quota ? 60 : (a.HangKill ? 20 : 30), why);      // every agent skips it now
                if (models.Count > 0) a.ModelIdx = (a.ModelIdx + 1) % models.Count;
                string next = models.FirstOrDefault(x => !IsBlocked(x));
                try { File.AppendAllText(a.LogPath, "===== " + a.RunModel + " failed (" + why + ") -> " + (next ?? "all models blocked") + " =====\r\n", U8); } catch { }
                SetStatus(a, Short(a.RunModel) + ": " + why + (next != null ? " → " + Short(next) + " deneniyor (20 sn)" : " → bütün modeller dolu, bekleniyor"), Th.Warn);
                a.RestartAt = DateTime.Now.AddSeconds(20);
                return;
            }
            a.Fails = 0;
            SetStatus(a, (code == 0 ? "bitti" : "çıktı (" + code + ")") + " [" + Short(a.RunModel) + "] " + (DateTime.Now - a.Started).ToString(@"h\:mm") + " sürdü", code == 0 ? Th.Info : Th.Danger);
            if (a.Loop.Checked && code == 0) { a.RestartAt = DateTime.Now.AddSeconds(30); a.Status.Text += " — sıradaki video 30 sn sonra"; }
        }

        void StopAgent(Agent a)
        {
            a.RestartAt = DateTime.MaxValue;
            if (!a.Running) return;
            a.StopRequested = true;
            try { Process.Start(new ProcessStartInfo("taskkill", "/PID " + a.Proc.Id + " /T /F") { CreateNoWindow = true, UseShellExecute = false }); } catch { }
            SetStatus(a, "durduruluyor…", Th.Muted);
        }

        List<string> ModelsOf(Agent a)
        {
            var t = a.Model.Text.Trim();
            if (t.Length == 0 || t.Equals("auto", StringComparison.OrdinalIgnoreCase)) return BestList();
            var l = new List<string>();
            foreach (var x in t.Split(new[] { ',', ';' }, StringSplitOptions.RemoveEmptyEntries).Select(y => y.Trim()).Where(y => y.Length > 0))
                if (x.Equals("auto", StringComparison.OrdinalIgnoreCase)) l.AddRange(BestList()); else l.Add(x);
            return l;
        }

        /// Best first: Antigravity (pro before flash) -> API profiles that have a key -> free OpenCode models.
        List<string> BestList()
        {
            var l = new List<string>(); List<string> agy, oc;
            if (modelLists.TryGetValue("Antigravity (agy)", out agy))
                l.AddRange(agy.OrderBy(x => x.Contains("pro") ? 0 : x.Contains("lite") ? 2 : 1).Select(x => "agy:" + x));
            l.AddRange(NvidiaRanked());                        // build.nvidia.com through OpenCode's 'nvidia' provider
            l.AddRange(keyedProfiles.Select(x => "api:" + x));
            bool known = modelLists.TryGetValue("OpenCode", out oc) && oc.Count > 0;
            l.AddRange(BEST.Where(x => !known || oc.Contains(x)).Where(x => !l.Contains(x)));
            return l;
        }

        static void Resolve(string entry, string defEngine, string defProfile, out string eng, out string model, out string prof)
        {
            eng = defEngine; model = entry; prof = defProfile;
            string[,] pre = { { "agy:", "Antigravity (agy)" }, { "gemini:", "Gemini CLI" }, { "qwen:", "Qwen Code" }, { "claude:", "Claude Code" }, { "opencode:", "OpenCode" } };
            for (int i = 0; i < pre.GetLength(0); i++)
                if (entry.StartsWith(pre[i, 0], StringComparison.OrdinalIgnoreCase)) { eng = pre[i, 1]; model = entry.Substring(pre[i, 0].Length); return; }
            if (entry.StartsWith("api:", StringComparison.OrdinalIgnoreCase))
            {
                eng = "API gateway"; var rest = entry.Substring(4); int c = rest.IndexOf(':');
                prof = c < 0 ? rest : rest.Substring(0, c); model = c < 0 ? "" : rest.Substring(c + 1);
            }
        }

        bool IsBlocked(string entry) { DateTime t; return blocked.TryGetValue(entry, out t) && t > DateTime.Now; }

        void Block(string entry, int minutes, string why)
        {
            if (string.IsNullOrEmpty(entry)) return;
            blocked[entry] = DateTime.Now.AddMinutes(minutes);
            SaveHealth();
            try { File.AppendAllText(Path.Combine(P.Logs, "models.log"), DateTime.Now.ToString("yyyy-MM-dd HH:mm") + "  " + entry + " blocked " + minutes + " min (" + why + ")\r\n", U8); } catch { }
        }

        void LoadHealth()
        {
            try
            {
                var d = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(HealthPath, Encoding.UTF8));
                foreach (var kv in d) { DateTime t; if (DateTime.TryParse(kv.Value.ToString(), out t) && t > DateTime.Now) blocked[kv.Key] = t; }
            }
            catch { }
        }

        void SaveHealth()
        {
            try { File.WriteAllText(HealthPath, json.Serialize(blocked.Where(kv => kv.Value > DateTime.Now).ToDictionary(kv => kv.Key, kv => (object)kv.Value.ToString("o"))), U8); } catch { }
        }

        string BlockedSummary()
        {
            var b = blocked.Where(kv => kv.Value > DateTime.Now).ToList();
            if (b.Count == 0) return "tüm modeller kullanılabilir";
            return b.Count + " model kota/kredi bekliyor (en erken " + b.Min(kv => kv.Value).ToString("HH:mm") + ")";
        }

        static string ReadFrom(string path, long from, int max)
        {
            try
            {
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    long start = Math.Max(from, fs.Length - max); if (start < 0) start = 0; fs.Seek(start, SeekOrigin.Begin);
                    var b = new byte[fs.Length - start]; int n = fs.Read(b, 0, b.Length); return Encoding.UTF8.GetString(b, 0, n);
                }
            }
            catch { return ""; }
        }

        string RunLog(Agent a) { return ReadFrom(a.LogPath, a.StartLen, 20000); }

        static string LastLine(string path)
        {
            var lines = Ansi.Replace(ReadFrom(path, 0, 4000), "").Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(x => x.Trim()).Where(x => x.Length > 1).ToList();
            return lines.Count > 0 ? lines[lines.Count - 1] : "";
        }

        void FillModelItems(Agent a)
        {
            string keep = a.Model.Text; List<string> l;
            a.Model.Items.Clear();
            a.Model.Items.Add("auto");
            if (modelLists.TryGetValue(a.Engine.Text, out l)) a.Model.Items.AddRange(l.ToArray());
            a.Model.Items.AddRange(BestList().Where(x => x.Contains(":")).ToArray());
            a.Model.Text = keep;
        }

        void LoadModelLists()
        {
            Task.Run(() => {
                var oc = RunCmd("cmd.exe", "/c opencode models", 120);
                var agy = RunCmd("cmd.exe", "/c agy models", 60);
                var prof = RunCmd(P.Python, Q(Path.Combine(P.Tools, "studio.py")) + " profile-names", 30);
                var keyed = RunCmd(P.Python, Q(Path.Combine(P.Tools, "studio.py")) + " profile-names --keyed", 30);
                try
                {
                    BeginInvoke((Action)(() => {
                        modelLists["OpenCode"] = Lines(oc).Where(x => x.Contains("/") && !x.Contains(" ")).OrderBy(x => x.StartsWith("coarena/") ? 0 : x.StartsWith("opencode/") ? 1 : 2).ToList();
                        modelLists["Antigravity (agy)"] = Lines(agy).Where(x => !x.Contains(" ")).ToList();
                        modelLists["Gemini CLI"] = new List<string> { "gemini-3.8-flash", "gemini-3.5-flash", "gemini-pro-latest" };
                        modelLists["Qwen Code"] = new List<string> { "qwen3-coder-plus", "qwen3-coder-flash" };
                        modelLists["API gateway"] = new List<string> { "qwen/qwen3-coder:free", "deepseek/deepseek-chat-v3.1:free", "moonshotai/kimi-k3", "meta/llama-4-maverick" };
                        modelLists["Claude Code"] = new List<string> { "sonnet", "opus", "haiku" };
                        profileNames = Lines(prof).Where(x => !x.Contains(" ")).ToList();
                        keyedProfiles = Lines(keyed).Where(x => !x.Contains(" ")).ToList();
                        lblModels.Tag = "OpenCode: " + modelLists["OpenCode"].Count + " model  •  NVIDIA: " + NvidiaRanked().Count + "  •  agy: " +
                                         (modelLists["Antigravity (agy)"].Count > 0 ? modelLists["Antigravity (agy)"].Count + " model" : "bulunamadı") +
                                         "  •  anahtarlı API profili: " + keyedProfiles.Count;
                        lblModels.Text = lblModels.Tag + "  •  " + BlockedSummary();
                    }));
                }
                catch { }
            });
        }

        static List<string> Lines(string s) { return (s ?? "").Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(x => Ansi.Replace(x, "").Trim()).Where(x => x.Length > 0).ToList(); }

        static string RunCmd(string file, string args, int timeoutS)
        {
            try
            {
                var psi = new ProcessStartInfo(file, args) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true,
                                                             StandardOutputEncoding = Encoding.UTF8, WorkingDirectory = P.Kit };
                using (var p = Process.Start(psi))
                {
                    var o = p.StandardOutput.ReadToEndAsync(); p.StandardError.ReadToEndAsync();
                    if (!p.WaitForExit(timeoutS * 1000)) { try { p.Kill(); } catch { } return ""; }
                    return p.ExitCode == 0 ? o.Result : "";
                }
            }
            catch { return ""; }
        }

        // ============================================================ VIDEOS (board + frames)
        Panel BuildVideos()
        {
            var pg = NewPage();
            var head = UiX.Header("Videolar", "Her ajanın videosu, kaç karesinin render edildiği, render kuyruğu ve kilitler.");
            var bar = UiX.Row(48);
            tbNewJob = new TextBox(); Cue(tbNewJob, "Yeni konu ekle (ör. In this world, shadows can talk)");
            bar.Controls.Add(UiX.Field(tbNewJob, 440));
            var bAdd = new Btn("Ekle", BtnKind.Primary, "\uE710");
            bAdd.Click += (s, e) => {
                string t = tbNewJob.Text.Trim(); if (t.Length == 0) return;
                RunPy("studio.py", "job-add " + Q(t.Replace("\"", "'")), r => { tbNewJob.Text = ""; SlowTick(); RunProgress(); });
            };
            var bCheck = new Btn("Kontrol et", BtnKind.Secondary, "\uE9D9"); bCheck.Click += (s, e) => RunProgress();
            var bWeb = new Btn("Web paneli", BtnKind.Ghost, "\uE774"); bWeb.Click += (s, e) => { RunPyDetached("studio.py", "dashboard"); try { Process.Start("http://127.0.0.1:8765"); } catch { } };
            bar.Controls.Add(bAdd); bar.Controls.Add(bCheck); bar.Controls.Add(bWeb);
            lvJobs = UiX.List("Ajan:80", "Video:170", "Durum:170", "Kareler:120", "%:56", "Final:60", "Başlık:330", "Güncellendi:150");
            lvQueue = UiX.List("Video:170", "Durum:240", "Sıraya girdi:150");
            lvLocks = UiX.List("Kilit:150", "Sahibi:200", "Canlı:70");
            var grid = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = 2, RowCount = 2, BackColor = Th.Content };
            grid.RowStyles.Add(new RowStyle(SizeType.Percent, 62)); grid.RowStyles.Add(new RowStyle(SizeType.Percent, 38));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 60)); grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 40));
            var cJobs = CardFill(lvJobs, "Videolar ve kareler"); cJobs.Margin = new Padding(0, 0, 0, 8); grid.Controls.Add(cJobs, 0, 0); grid.SetColumnSpan(cJobs, 2);
            var cQ = CardFill(lvQueue, "Render kuyruğu (tek GPU)"); cQ.Margin = new Padding(0, 4, 6, 0); grid.Controls.Add(cQ, 0, 1);
            var cL = CardFill(lvLocks, "Kilitler (CapCut, Blender…)"); cL.Margin = new Padding(6, 4, 0, 0); grid.Controls.Add(cL, 1, 1);
            Stack(pg, grid, head, bar, UiX.Gap(4));
            return pg;
        }

        void RunProgress()
        {
            if (busyProgress) return; busyProgress = true; nextProgress = DateTime.Now.AddSeconds(30);
            RunPy("studio.py", "progress", r => {
                busyProgress = false;
                try
                {
                    var rows = json.Deserialize<ArrayList>(r) ?? new ArrayList();
                    var byAgent = new Dictionary<string, string>();
                    int inProg = 0, fin = 0;
                    var items = new List<string[]>();
                    foreach (Dictionary<string, object> x in rows.Cast<object>().OfType<Dictionary<string, object>>().Reverse())
                    {
                        int fr = Convert.ToInt32(x["frames"]), lo = Convert.ToInt32(x["frames_lo"]);
                        int tot = x["total"] == null ? 0 : Convert.ToInt32(x["total"]);
                        int shown = Math.Max(fr, lo);
                        string done = tot > 0 ? shown + " / " + tot : (shown > 0 ? shown.ToString() : "-");
                        string pct = tot > 0 ? (100 * shown / Math.Max(1, tot)) + "%" : "";
                        bool isFinal = (bool)x["final"]; string st = S(x, "state");
                        if (isFinal || st == "uploaded" || st == "upload_queued") fin++; else if (st != "failed" && st != "open") inProg++;
                        string owner = S(x, "owner");
                        items.Add(new[] { owner, S(x, "slug"), st + (S(x, "queue").Length > 0 ? " / " + S(x, "queue") : ""), done, pct, isFinal ? "evet" : "", S(x, "title"), S(x, "updated") });
                        if (owner.Length > 0 && !byAgent.ContainsKey(owner)) byAgent[owner] = S(x, "slug") + ": " + (isFinal ? "final ✓" : st + (tot > 0 ? "  " + done + " kare " + pct : ""));
                    }
                    FillRows(lvJobs, items);
                    foreach (var a in agents) { string t; a.Frames = byAgent.TryGetValue(a.Name, out t) ? t : ""; }
                    tVideos.Set(inProg.ToString(), "yapılıyor  •  " + fin + " bitti", inProg > 0 ? Th.Accent : Th.Text);
                }
                catch { }
            }, 60, () => busyProgress = false);
        }

        // ============================================================ SCHEDULE
        Panel BuildSchedule()
        {
            var pg = NewPage();
            var head = UiX.Header("Yükleme takvimi", "Biten videolar hemen yüklenir ve YouTube'da zamanlanır; PC kapalı olsa da saatinde yayınlanır.");
            var setCard = new RoundPanel { Dock = DockStyle.Top, Height = 168, Fill = Th.Card, Radius = 14, Padding = new Padding(16, 12, 16, 8) };
            var r1 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 44, WrapContents = false };
            cbMode = UiX.Combo(330); cbMode.Items.AddRange(new object[] { "Her video bir öncekinden N saat sonra", "Her gün sabit saatlerde" });
            nuGap = UiX.Num(1, 12, 1, 54);
            r1.Controls.Add(UiX.L("Mod", 9.5f, false)); r1.Controls.Add(cbMode); r1.Controls.Add(UiX.L("N =", 9.5f, false)); r1.Controls.Add(nuGap); r1.Controls.Add(UiX.L("saat"));
            var r2 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, WrapContents = false };
            tbTimes = new TextBox { Text = ReadTimes() };
            var bSave = new Btn("Saatleri kaydet", BtnKind.Secondary); bSave.Click += (s, e) => { SaveTimes(); RefreshPlan(); };
            var bBest = new Btn("Analizden en iyi saatler", BtnKind.Ghost, "\uE9D2");
            bBest.Click += (s, e) => RunPy("studio_sched.py", "times", r => { cbMode.SelectedIndex = 1; tbTimes.Text = r.Split('|')[0].Trim().Replace(" ", ""); SaveTimes(); RefreshPlan(); });
            r2.Controls.Add(UiX.L("Sabit saatler", 9.5f, false)); r2.Controls.Add(UiX.Field(tbTimes, 220)); r2.Controls.Add(bSave); r2.Controls.Add(bBest);
            var r3 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 48, WrapContents = false };
            var bUp = new Btn("Şimdi yükle", BtnKind.Primary, "\uE898"); bUp.Click += (s, e) => DoUpload();
            var bRef = new Btn("Yenile", BtnKind.Secondary, "\uE72C"); bRef.Click += (s, e) => RefreshPlan();
            lblSchedMode = UiX.L(""); lblUpload = UiX.L("");
            r3.Controls.Add(bUp); r3.Controls.Add(bRef); r3.Controls.Add(lblSchedMode); r3.Controls.Add(lblUpload);
            setCard.Controls.Add(r3); setCard.Controls.Add(r2); setCard.Controls.Add(r1);
            ReadMode();
            cbMode.SelectedIndexChanged += (s, e) => { SaveTimes(); RefreshPlan(); };
            nuGap.ValueChanged += (s, e) => { SaveTimes(); RefreshPlan(); };
            tbPlan = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical };
            var planField = UiX.Field(tbPlan, 100, 100); tbPlan.BackColor = Th.Card; planField.Fill = Th.Card; planField.Line = Color.Empty;
            lvHist = UiX.List("Yayın zamanı:140", "Başlık:520", "Bağlantı:320", "OK:50");
            var grid = new TableLayoutPanel { Dock = DockStyle.Fill, RowCount = 2, ColumnCount = 1, BackColor = Th.Content };
            grid.RowStyles.Add(new RowStyle(SizeType.Percent, 45)); grid.RowStyles.Add(new RowStyle(SizeType.Percent, 55));
            var cPlan = CardFill(planField, "Plan (kuyruktaki videolar)"); cPlan.Margin = new Padding(0, 10, 0, 6); grid.Controls.Add(cPlan, 0, 0);
            var cHist = CardFill(lvHist, "Yüklenenler"); cHist.Margin = new Padding(0, 4, 0, 0); grid.Controls.Add(cHist, 0, 1);
            Stack(pg, grid, head, setCard);
            UpdateSchedLabel();
            return pg;
        }

        void UpdateSchedLabel()
        {
            if (lblSchedMode == null || tgAutoUpload == null) return;
            lblSchedMode.Text = tgAutoUpload.Checked ? "Otomatik yükleme AÇIK (10 dakikada bir)" : "Otomatik yükleme kapalı — sol alttan aç";
            lblSchedMode.ForeColor = tgAutoUpload.Checked ? Th.Ok : Th.Warn;
        }

        string ReadTimes()
        {
            try
            {
                var d = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(P.Studio, "schedule.json"), Encoding.UTF8));
                return string.Join(",", (d["times"] as ArrayList).Cast<object>().Select(x => x.ToString()));
            }
            catch { return "14:00,18:00,22:00"; }
        }

        void ReadMode()
        {
            cbMode.SelectedIndex = 0;
            try
            {
                var d = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(P.Studio, "schedule.json"), Encoding.UTF8));
                cbMode.SelectedIndex = d.ContainsKey("mode") && d["mode"].ToString() == "slots" ? 1 : 0;
                if (d.ContainsKey("gap_hours")) nuGap.Value = Math.Max(1, Math.Min(12, Convert.ToInt32(d["gap_hours"])));
            }
            catch { }
        }

        void SaveTimes()
        {
            if (tbTimes == null || cbMode == null || nuGap == null) return;
            var t = tbTimes.Text.Split(new[] { ',', ' ', ';' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(x => x.Trim()).Where(x => Regex.IsMatch(x, @"^\d{1,2}:\d\d$")).Select(x => x.PadLeft(5, '0')).Distinct().OrderBy(x => x).ToList();
            if (t.Count == 0) t = new List<string> { "14:00", "18:00", "22:00" };
            File.WriteAllText(Path.Combine(P.Studio, "schedule.json"), json.Serialize(new Dictionary<string, object> {
                { "times", t }, { "per_day", t.Count }, { "mode", cbMode.SelectedIndex == 0 ? "gap" : "slots" }, { "gap_hours", (int)nuGap.Value } }), U8);
            tbTimes.Text = string.Join(",", t);
        }

        void RefreshPlan()
        {
            RunPy("studio_sched.py", "plan", r => {
                tbPlan.Text = TrPlan(r).Replace("\r\n", "\n").Replace("\n", "\r\n");
                var first = r.Split('\n').Skip(1).Select(x => x.Trim()).FirstOrDefault(x => x.Contains("<-"));
                if (first != null) tNext.Set(first.Split(new[] { "<-" }, StringSplitOptions.None)[0].Trim(), first.Split(new[] { "<-" }, StringSplitOptions.None)[1].Trim(), Th.Accent);
                else tNext.Set("—", "yükleme kuyruğu boş", Th.Text);
            });
            try
            {
                string f = Path.Combine(P.Kit, "upload_queue", "uploaded.json");
                var items = new List<string[]>();
                if (File.Exists(f))
                    foreach (Dictionary<string, object> x in json.Deserialize<ArrayList>(File.ReadAllText(f, Encoding.UTF8)).Cast<object>().Reverse().Take(200))
                        items.Add(new[] { S(x, "when"), S(x, "title"), S(x, "url"), S(x, "ok") == "True" ? "evet" : S(x, "ok") });
                FillRows(lvHist, items);
            }
            catch { }
        }

        static string TrPlan(string r)
        {
            r = Regex.Replace(r, @"mode: every video goes public (\S+) h after it is finished and \S+ h after the previous one",
                              "Mod: her video bittikten $1 saat sonra ve bir öncekinden $1 saat sonra yayınlanır");
            r = Regex.Replace(r, @"slot times (.*?)  \(from (.*?)\)", "Sabit saatler: $1  (kaynak: $2)");
            return r.Replace("upload queue is empty", "Yükleme kuyruğu boş — bitmiş video yok.");
        }

        void DoUpload()
        {
            if (uploadRunning) return;
            uploadRunning = true; lblUpload.Text = "yükleniyor… (" + DateTime.Now.ToString("HH:mm") + ")"; lblUpload.ForeColor = Th.Warn;
            RunPy("studio_sched.py", "tick", r => {
                uploadRunning = false;
                string t = r.Trim();
                lblUpload.Text = (t == "[]" ? "kuyruk boş" : (t.Contains("\"ok\": true") ? "zamanlandı ✓" : "plan kutusuna bak")) + " — " + DateTime.Now.ToString("HH:mm");
                lblUpload.ForeColor = t.Contains("\"ok\": false") || t.Contains("error") ? Th.Danger : Th.Muted;
                if (t != "[]") tbPlan.Text = t.Replace("\n", "\r\n");
                RefreshPlan();
            }, 3 * 3600);
        }

        // ============================================================ ANALYSIS
        Panel BuildAnalysis()
        {
            var pg = NewPage();
            var head = UiX.Header("YouTube analizi", "Rakip kanallar: izlenme, uzunluk, başlık kalıpları ve en iyi yayın saatleri. Ajanlar konu seçerken bunu okur.");
            var bar = UiX.Row(48);
            tbChannels = new TextBox { Text = C("channels", "@Gneef @RyoRants @Zeeflay @Mashles27 @RyexRBLX @BeansRobloxYT") };
            bar.Controls.Add(UiX.Field(tbChannels, 520));
            var bRun = new Btn("Analizi çalıştır", BtnKind.Primary, "\uE768");
            bRun.Click += (s, e) => {
                if (analysisRunning) return;
                cfg["channels"] = tbChannels.Text; SaveCfg();
                analysisRunning = true; lblAnalysis.Text = "çalışıyor (5-15 dk)…"; lblAnalysis.ForeColor = Th.Warn;
                RunPy("yt_analyzer.py", "analyze " + tbChannels.Text, r => { analysisRunning = false; lblAnalysis.Text = "bitti " + DateTime.Now.ToString("HH:mm"); lblAnalysis.ForeColor = Th.Ok; LoadReport(); }, 3600);
            };
            var bRel = new Btn("Raporu yenile", BtnKind.Secondary, "\uE72C"); bRel.Click += (s, e) => LoadReport();
            lblAnalysis = UiX.L("");
            bar.Controls.Add(bRun); bar.Controls.Add(bRel); bar.Controls.Add(lblAnalysis);
            var keyRow = UiX.Row(30); lblKey = UiX.L("", 9f); keyRow.Controls.Add(lblKey);
            tbReport = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, WordWrap = true };
            var f = UiX.Field(tbReport, 100, 100); f.Fill = Th.Card; f.Line = Color.Empty; tbReport.BackColor = Th.Card; tbReport.Font = Th.F(10f);
            Stack(pg, CardFill(f), head, bar, keyRow, UiX.Gap(4));
            return pg;
        }

        void LoadReport()
        {
            bool key = File.Exists(Path.Combine(P.Kit, "secrets", "youtube_api_key.txt")) || !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("ROBOX_YT_API_KEY"));
            lblKey.Text = key ? "API anahtarı kayıtlı (Data API modu)" : "API anahtarı yok → yt-dlp modu (anahtarı tek satır olarak secrets\\youtube_api_key.txt dosyasına kaydet)";
            string f = Path.Combine(P.Kit, "data", "yt_report.md");
            tbReport.Text = File.Exists(f) ? File.ReadAllText(f, Encoding.UTF8).Replace("\r\n", "\n").Replace("\n", "\r\n") : "Henüz rapor yok: Analizi çalıştır'a bas.";
        }

        // ============================================================ LOGS
        Panel BuildLogs()
        {
            var pg = NewPage();
            var head = UiX.Header("Kayıtlar", "Ajanların canlı çıktısı (2 saniyede bir yenilenir).");
            var bar = UiX.Row(48);
            for (int i = 1; i <= NAGENTS; i++) { int k = i; var b = new Btn(k.ToString("00"), BtnKind.Secondary) { Width = 46 }; b.Click += (s, e) => { logAgent = agents[k - 1]; ShowLog(); }; bar.Controls.Add(b); }
            var bOpen = new Btn("Klasörü aç", BtnKind.Ghost, "\uE838"); bOpen.Click += (s, e) => Process.Start("explorer.exe", P.Logs); bar.Controls.Add(bOpen);
            lblLogTitle = UiX.L("", 9.5f, false, FontStyle.Bold); bar.Controls.Add(lblLogTitle);
            tbLog = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Both, WordWrap = false };
            var f = UiX.Field(tbLog, 100, 100); f.Fill = Th.Card; f.Line = Color.Empty; tbLog.BackColor = Th.Card;
            Stack(pg, CardFill(f), head, bar, UiX.Gap(4));
            return pg;
        }

        void ShowLog()
        {
            if (logAgent == null) logAgent = agents[0];
            lblLogTitle.Text = "Ajan " + logAgent.N.ToString("00") + (logAgent.Running ? "  •  çalışıyor" : "");
            string t = Ansi.Replace(ReadFrom(logAgent.LogPath, 0, 60000), "").Replace("\r\n", "\n").Replace("\n", "\r\n");
            if (t.Length == 0) t = "(henüz kayıt yok)";
            if (tbLog.Text != t) { tbLog.Text = t; tbLog.SelectionStart = tbLog.TextLength; tbLog.ScrollToCaret(); }
        }

        // ============================================================ SETTINGS
        Panel BuildSettings()
        {
            var pg = NewPage();
            var head = UiX.Header("Ayarlar", "Python, izinler, Blender sınırı, PC'yi kapatma sıcaklığı ve ajan komutu.");
            var card = new RoundPanel { Dock = DockStyle.Top, Height = 262, Fill = Th.Card, Radius = 14, Padding = new Padding(16, 10, 16, 8) };
            var lim = Limits();
            var r1 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, WrapContents = false };
            tbPython = new TextBox { Text = P.Python };
            r1.Controls.Add(UiX.L("Python", 9.5f, false)); r1.Controls.Add(UiX.Field(tbPython, 520));
            var r2 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, WrapContents = false };
            cbPerm = UiX.Combo(330); cbPerm.Items.AddRange(new object[] { "acceptEdits + Bash/dosya/robox MCP izni", "bypassPermissions (hiç kontrol yok)" });
            cbPerm.SelectedIndex = C("perm", "").StartsWith("bypass") ? 1 : 0;
            nuBlender = UiX.Num(1, 6, lim.ContainsKey("max_blender") ? Convert.ToInt32(lim["max_blender"]) : 2, 54);
            nuHeat = UiX.Num(70, 100, lim.ContainsKey("shutdown_c") ? Convert.ToInt32(lim["shutdown_c"]) : 90, 60);
            r2.Controls.Add(UiX.L("Claude izinleri", 9.5f, false)); r2.Controls.Add(cbPerm);
            r2.Controls.Add(UiX.L("   Aynı anda en fazla Blender", 9.5f, false)); r2.Controls.Add(nuBlender);
            r2.Controls.Add(UiX.L("   PC'yi kapat (°C, 1 dk boyunca)", 9.5f, false)); r2.Controls.Add(nuHeat);
            var r3 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, WrapContents = false };
            tbCustom = new TextBox { Text = C("custom", "") }; Cue(tbCustom, "ör. mytool --prompt-file {PROMPT_FILE} --model {MODEL}");
            r3.Controls.Add(UiX.L("Özel komut", 9.5f, false)); r3.Controls.Add(UiX.Field(tbCustom, 560));
            var r4 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 48, WrapContents = false };
            var bSave = new Btn("Ayarları kaydet", BtnKind.Primary, "\uE74E"); bSave.Click += (s, e) => { SaveCfg(); EnsureGuard(); };
            var bReset = new Btn("Komutu sıfırla", BtnKind.Secondary); bReset.Click += (s, e) => tbPrompt.Text = DefaultPrompt.Replace("\r\n", "\n").Replace("\n", "\r\n");
            r4.Controls.Add(bSave); r4.Controls.Add(bReset);
            // NVIDIA key: typed by the owner, written straight to secrets/nvidia_api_key.txt, never shown again
            var r5 = new FlowLayoutPanel { Dock = DockStyle.Top, Height = 46, WrapContents = false };
            var tbNv = new TextBox { UseSystemPasswordChar = true }; Cue(tbNv, "nvapi-… (build.nvidia.com → Get API Key)");
            var lblNv = UiX.L(NvStatus());
            var bNv = new Btn("Kaydet ve NVIDIA modellerini getir", BtnKind.Primary, "\uE8D7");
            bNv.Click += (s, e) => {
                string k = tbNv.Text.Trim(); tbNv.Text = "";
                if (k.Length > 0)
                {
                    if (!k.StartsWith("nvapi-") || k.Length < 30) { lblNv.Text = "bu bir NVIDIA anahtarına benzemiyor (nvapi- ile başlar)"; lblNv.ForeColor = Th.Danger; return; }
                    try { Directory.CreateDirectory(Path.Combine(P.Kit, "secrets")); File.WriteAllText(Path.Combine(P.Kit, "secrets", "nvidia_api_key.txt"), k, U8); }
                    catch (Exception ex) { lblNv.Text = "kaydedilemedi: " + ex.Message; lblNv.ForeColor = Th.Danger; return; }
                }
                lblNv.Text = "NVIDIA modelleri alınıyor…"; lblNv.ForeColor = Th.Warn;
                RunPy("nvidia_models.py", "sync", r => {
                    var first = r.Trim().Split('\n')[0];
                    bool ok = first.Contains("chat models");
                    lblNv.Text = ok ? "NVIDIA hazır: " + first.Replace("models on NVIDIA,", "model,").Replace("chat models, best first:", "sohbet modeli") : first;
                    lblNv.ForeColor = ok ? Th.Ok : Th.Danger;
                    if (ok) { blocked.Keys.Where(x => x.StartsWith("nvidia/")).ToList().ForEach(x => blocked.Remove(x)); LoadModelLists(); }
                }, 120);
            };
            r5.Controls.Add(UiX.L("NVIDIA API anahtarı", 9.5f, false)); r5.Controls.Add(UiX.Field(tbNv, 300)); r5.Controls.Add(bNv); r5.Controls.Add(lblNv);
            card.Controls.Add(r4); card.Controls.Add(r5); card.Controls.Add(r3); card.Controls.Add(r2); card.Controls.Add(r1);
            tbPrompt = new TextBox { Multiline = true, ScrollBars = ScrollBars.Vertical, WordWrap = true };
            string pf = Path.Combine(P.Studio, "agent_prompt.txt");
            tbPrompt.Text = (File.Exists(pf) ? File.ReadAllText(pf, Encoding.UTF8) : DefaultPrompt).Replace("\r\n", "\n").Replace("\n", "\r\n");
            var f = UiX.Field(tbPrompt, 100, 100); f.Fill = Th.Card; f.Line = Color.Empty; tbPrompt.BackColor = Th.Card;
            Stack(pg, CardFill(f, "Ajan komutu ({AGENT} ve {TOPIC_LINE} her ajan için doldurulur)"), head, card, UiX.Gap(10));
            return pg;
        }

        string NvStatus()
        {
            bool has = File.Exists(Path.Combine(P.Kit, "secrets", "nvidia_api_key.txt"));
            int n = 0; try { n = File.ReadAllLines(Path.Combine(P.Studio, "nvidia_rank.txt")).Count(x => x.Trim().Length > 0); } catch { }
            return has ? "anahtar kayıtlı  •  " + n + " model sırada" : "anahtar yok";
        }

        List<string> NvidiaRanked()
        {
            try
            {
                if (!File.Exists(Path.Combine(P.Kit, "secrets", "nvidia_api_key.txt"))) return new List<string>();
                return File.ReadAllLines(Path.Combine(P.Studio, "nvidia_rank.txt")).Select(x => x.Trim()).Where(x => x.Length > 0).Select(x => "nvidia/" + x).ToList();
            }
            catch { return new List<string>(); }
        }

        // ============================================================ heat guard
        void EnsureGuard()
        {
            nextGuardCheck = DateTime.Now.AddSeconds(60);
            try
            {
                string pidf = Path.Combine(P.Studio, "temp_guard.pid");
                if (File.Exists(pidf))
                {
                    int pid; if (int.TryParse(File.ReadAllText(pidf).Trim(), out pid))
                        try { var p = Process.GetProcessById(pid); if (p.ProcessName.StartsWith("python", StringComparison.OrdinalIgnoreCase)) return; } catch { }
                }
                string pyw = Path.Combine(Path.GetDirectoryName(P.Python), "pythonw.exe");
                Process.Start(new ProcessStartInfo(File.Exists(pyw) ? pyw : P.Python, Q(Path.Combine(P.Tools, "temp_guard.py")) + " 90")
                              { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = P.Tools });
            }
            catch { }
        }

        void UpdateTemps()
        {
            try
            {
                var d = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Path.Combine(P.Studio, "temp_guard.json"), Encoding.UTF8));
                double cpu = d.ContainsKey("cpu") ? Convert.ToDouble(d["cpu"]) : 0, gpu = d.ContainsKey("gpu") ? Convert.ToDouble(d["gpu"]) : 0, lim = Convert.ToDouble(d["limit"]);
                double mx = Math.Max(cpu, gpu);
                Color c = mx >= lim - 5 ? Th.Danger : mx >= lim - 15 ? Th.Warn : Th.Ok;
                chTemp.Text = "CPU " + cpu.ToString("0") + "°   GPU " + gpu.ToString("0") + "°"; chTemp.Dot = c; chTemp.Fit(); chTemp.Invalidate();
                tTemp.Set(cpu.ToString("0") + "° / " + gpu.ToString("0") + "°", lim.ToString("0") + " °C'de PC kapanır", c);
            }
            catch { chTemp.Text = "Sıcaklık bekçisi başlıyor…"; }
        }

        // ============================================================ timers
        void FastTick()
        {
            bool any = agents.Any(x => x.Running || x.RestartAt != DateTime.MaxValue) || uploadRunning;
            if (any != awake) { awake = any; SetThreadExecutionState(any ? 0x80000001u : 0x80000000u); }   // keep the PC awake (screen may turn off)
            int run = 0; var act = new List<string[]>();
            foreach (var a in agents)
            {
                if (a.Running)
                {
                    run++;
                    string l = LastLine(a.LogPath);
                    long len = 0; try { len = new FileInfo(a.LogPath).Length; } catch { }
                    if (len != a.LastLen) { a.LastLen = len; a.LastGrowth = DateTime.Now; }
                    if (!a.HangKill && (DateTime.Now - a.Started).TotalMinutes < 15 && (DateTime.Now - a.LastGrowth).TotalMinutes > 10 && len - a.StartLen < 400)
                    { a.HangKill = true; try { Process.Start(new ProcessStartInfo("taskkill", "/PID " + a.Proc.Id + " /T /F") { CreateNoWindow = true, UseShellExecute = false }); } catch { } }
                    if (!a.QuotaKill && !a.HangKill && DateTime.Now >= a.NextQuotaCheck)
                    {
                        a.NextQuotaCheck = DateTime.Now.AddSeconds(10);
                        if (QuotaRx.IsMatch(Ansi.Replace(RunLog(a), "")))
                        { a.QuotaKill = true; try { Process.Start(new ProcessStartInfo("taskkill", "/PID " + a.Proc.Id + " /T /F") { CreateNoWindow = true, UseShellExecute = false }); } catch { } }
                    }
                    SetStatus(a, (DateTime.Now - a.Started).ToString(@"h\:mm\:ss") + "  [" + Short(a.RunModel) + "]  " + (a.Frames.Length > 0 ? a.Frames + "  •  " : "") + (l.Length > 0 ? l : "çalışıyor…"), Th.Ok);
                    act.Add(new[] { a.Name, a.RunModel, a.Frames, l });
                }
                else if (DateTime.Now >= a.RestartAt) StartAgent(a);
            }
            FillRows(lvActivity, act);
            if (lblModels != null && lblModels.Tag != null) { string t = lblModels.Tag + "  •  " + BlockedSummary(); if (lblModels.Text != t) lblModels.Text = t; }
            tAgents.Set(run + " / " + NAGENTS, agents.Count(x => x.Engine.Text != "Off") + " ajan açık", run > 0 ? Th.Accent : Th.Text);
            chRun.Text = run + "/" + NAGENTS + " ajan çalışıyor"; chRun.Dot = run > 0 ? Th.Ok : Th.Muted;
            if (page == 5) ShowLog();
            if (DateTime.Now >= nextUpload) { nextUpload = DateTime.Now.AddMinutes(10); DoUpload(); }
            if (DateTime.Now >= nextGuardCheck) EnsureGuard();
            if (DateTime.Now >= nextProgress) RunProgress();
            UpdateTemps();
        }

        void SlowTick()
        {
            if (busyState) return;
            busyState = true;
            RunPy("studio.py", "state-json", r => {
                busyState = false;
                try
                {
                    var d = json.Deserialize<Dictionary<string, object>>(r);
                    var q = (d["queue"] as ArrayList) ?? new ArrayList();
                    FillRows(lvQueue, q.Cast<object>().OfType<Dictionary<string, object>>().Select(x => new[] { S(x, "slug"), S(x, "state"), S(x, "queued") }).ToList());
                    FillRows(lvLocks, ((d["locks"] as ArrayList) ?? new ArrayList()).Cast<object>().OfType<Dictionary<string, object>>().Select(x => new[] { S(x, "name"), S(x, "owner"), S(x, "alive") == "True" ? "evet" : "hayır" }).ToList());
                    int waiting = q.Cast<object>().OfType<Dictionary<string, object>>().Count(x => S(x, "state").StartsWith("queued") || S(x, "state").StartsWith("rendering"));
                    var g = d["gpu"] as Dictionary<string, object>;
                    tRender.Set(waiting.ToString(), g != null && g.ContainsKey("util") ? "GPU %" + g["util"] + " kullanımda" : "GPU ?");
                    int up = 0; try { up = Directory.GetFiles(Path.Combine(P.Kit, "upload_queue"), "*.mp4").Length; } catch { }
                    tUpload.Set(up.ToString(), tgAutoUpload.Checked ? "otomatik açık" : "otomatik kapalı", up > 0 ? Th.Accent : Th.Text);
                }
                catch { }
            }, 60, () => busyState = false);
        }

        static string S(Dictionary<string, object> d, string k) { object v; return d != null && d.TryGetValue(k, out v) && v != null ? v.ToString() : ""; }

        static void FillRows(ListView lv, List<string[]> items)
        {
            if (lv == null) return;
            string sig = string.Join("|", items.Select(x => string.Join("¦", x)));
            if ((lv.Tag as string) == sig) return;
            lv.Tag = sig; lv.BeginUpdate(); lv.Items.Clear();
            foreach (var it in items) lv.Items.Add(new ListViewItem(it));
            lv.EndUpdate();
        }

        // ============================================================ python helpers
        void RunPy(string script, string args, Action<string> done, int timeoutS = 120, Action onFail = null)
        {
            string py = P.Python, tools = P.Tools;
            Task.Run(() => {
                try
                {
                    var psi = new ProcessStartInfo(py, Q(Path.Combine(tools, script)) + " " + args)
                    { WorkingDirectory = tools, UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true,
                      StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8 };
                    psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
                    using (var p = Process.Start(psi))
                    {
                        var err = p.StandardError.ReadToEndAsync();
                        string o = p.StandardOutput.ReadToEnd();
                        if (!p.WaitForExit(timeoutS * 1000)) { try { p.Kill(); } catch { } }
                        string e = err.Result;
                        string res = o.Trim().Length > 0 ? o : e;
                        if (p.ExitCode != 0 && e.Trim().Length > 0) res = o + "\n" + e;
                        BeginInvoke((Action)(() => done(res)));
                    }
                }
                catch (Exception ex) { try { BeginInvoke((Action)(() => { if (onFail != null) onFail(); else done("error: " + ex.Message); })); } catch { } }
            });
        }

        void RunPyDetached(string script, string args)
        {
            try { Process.Start(new ProcessStartInfo(P.Python, Q(Path.Combine(P.Tools, script)) + " " + args) { WorkingDirectory = P.Tools, UseShellExecute = false, CreateNoWindow = true }); }
            catch { }
        }

        void EnsureRunner() { RunPy("studio.py", "ensure-runner", r => { }); }

        void OnClosing(object s, FormClosingEventArgs e)
        {
            SaveCfg();
            int run = agents.Count(a => a.Running);
            if (run == 0) return;
            var r = MessageBox.Show(run + " ajan çalışıyor.\n\nEvet = pencereyi kapat, ajanlar çalışmaya devam etsin\n(döngü ve otomatik yükleme pencere açıkken çalışır)\n\nHayır = hepsini durdur ve kapat\n\nİptal = açık kalsın",
                                    "ROBOX IN THIS WORLD Studio", MessageBoxButtons.YesNoCancel, MessageBoxIcon.Question);
            if (r == DialogResult.Cancel) { e.Cancel = true; return; }
            if (r == DialogResult.No) foreach (var a in agents) StopAgent(a);
        }
    }

    static class Program
    {
        [STAThread]
        static void Main(string[] args)
        {
            P.Init();
            int i = Array.IndexOf(args, "--start");
            if (i >= 0 && i + 1 < args.Length) MainForm.StartArg = args[i + 1].Trim().ToLowerInvariant();
            int j = Array.IndexOf(args, "--page"); int pg;
            if (j >= 0 && j + 1 < args.Length && int.TryParse(args[j + 1], out pg)) MainForm.StartPage = pg;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }
}
