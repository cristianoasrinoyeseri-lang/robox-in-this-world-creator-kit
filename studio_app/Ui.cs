// Modern dark UI kit for ROBOX IN THIS WORLD Studio (RoALT-like look): rounded cards, lime accent, toggles, sidebar items.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace RoboxKitStudio
{
    static class Th
    {
        public static readonly Color Bg = Color.FromArgb(10, 8, 16);
        public static readonly Color Content = Color.FromArgb(17, 14, 26);
        public static readonly Color Card = Color.FromArgb(25, 21, 37);
        public static readonly Color CardHi = Color.FromArgb(35, 29, 52);
        public static readonly Color Border = Color.FromArgb(48, 40, 70);
        public static readonly Color Input = Color.FromArgb(34, 28, 50);
        public static readonly Color Text = Color.FromArgb(237, 237, 240);
        public static readonly Color Muted = Color.FromArgb(150, 140, 175);
        public static readonly Color Accent = Color.FromArgb(139, 84, 240);
        public static readonly Color AccentDim = Color.FromArgb(78, 56, 130);
        public static readonly Color Danger = Color.FromArgb(248, 113, 113);
        public static readonly Color Ok = Color.FromArgb(74, 222, 128);
        public static readonly Color Warn = Color.FromArgb(251, 191, 36);
        public static readonly Color Info = Color.FromArgb(125, 180, 255);

        static string Fam(params string[] names)
        {
            using (var fc = new InstalledFontCollection())
                foreach (var n in names)
                    foreach (var f in fc.Families) if (f.Name == n) return n;
            return "Segoe UI";
        }
        public static readonly string UiFont = Fam("Segoe UI Variable Text", "Segoe UI");
        public static readonly string DisplayFont = Fam("Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI");
        public static readonly string IconFont = Fam("Segoe Fluent Icons", "Segoe MDL2 Assets");
        public static Font F(float size, FontStyle st = FontStyle.Regular) { return new Font(UiFont, size, st); }
        public static Font D(float size) { return new Font(DisplayFont, size, FontStyle.Bold); }
        public static Font I(float size) { return new Font(IconFont, size); }
        public static readonly Font Mono = new Font("Cascadia Mono", 9f);

        public static GraphicsPath Round(RectangleF r, float rad)
        {
            var p = new GraphicsPath(); float d = rad * 2;
            if (rad <= 0) { p.AddRectangle(r); return p; }
            p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure(); return p;
        }
    }

    /// Rounded card / panel. Children should use BackColor = Fill.
    class RoundPanel : Panel
    {
        public int Radius = 14; public Color Fill = Th.Card; public Color Line = Th.Border;
        public RoundPanel()
        {
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            BackColor = Th.Content; Padding = new Padding(14);
        }
        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            using (var bg = new SolidBrush(Parent != null ? Parent.BackColor : BackColor)) e.Graphics.FillRectangle(bg, ClientRectangle);
            var r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
            using (var p = Th.Round(r, Radius))
            using (var b = new SolidBrush(Fill)) { e.Graphics.FillPath(b, p); if (Line != Color.Empty) using (var pen = new Pen(Line)) e.Graphics.DrawPath(pen, p); }
        }
        protected override void OnControlAdded(ControlEventArgs e) { base.OnControlAdded(e); if (!(e.Control is RoundPanel) && !(e.Control is Btn) && !(e.Control is Toggle)) e.Control.BackColor = Fill; }
    }

    enum BtnKind { Primary, Secondary, Danger, Ghost }

    class Btn : Control
    {
        public BtnKind Kind; public string Glyph = ""; public int Radius = 10;
        public int HoldMs;                         // > 0: hold-to-confirm (fires Held when the bar is full)
        public event EventHandler Held;
        bool hover, down; DateTime downAt; readonly Timer holdT = new Timer { Interval = 30 };
        public Btn(string text, BtnKind kind = BtnKind.Secondary, string glyph = "")
        {
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint | ControlStyles.SupportsTransparentBackColor, true);
            Text = text; Kind = kind; Glyph = glyph; Height = 34; Cursor = Cursors.Hand; Font = Th.F(9.5f, FontStyle.Bold);
            Width = TextRenderer.MeasureText(text, Font).Width + (glyph.Length > 0 ? 50 : 32);
            Margin = new Padding(4);
            holdT.Tick += (s, e) => {
                Invalidate();
                if (down && HoldMs > 0 && (DateTime.Now - downAt).TotalMilliseconds >= HoldMs) { down = false; holdT.Stop(); Invalidate(); if (Held != null) Held(this, EventArgs.Empty); }
            };
        }
        protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; down = false; holdT.Stop(); Invalidate(); base.OnMouseLeave(e); }
        protected override void OnMouseDown(MouseEventArgs e) { down = true; downAt = DateTime.Now; if (HoldMs > 0) holdT.Start(); Invalidate(); base.OnMouseDown(e); }
        protected override void OnMouseUp(MouseEventArgs e) { down = false; holdT.Stop(); Invalidate(); base.OnMouseUp(e); }
        protected override void OnClick(EventArgs e) { if (HoldMs > 0) return; if (Enabled) base.OnClick(e); }
        protected override void OnEnabledChanged(EventArgs e) { Invalidate(); base.OnEnabledChanged(e); }
        protected override void OnTextChanged(EventArgs e) { Invalidate(); base.OnTextChanged(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; g.TextRenderingHint = TextRenderingHint.ClearTypeGridFit;
            using (var bg = new SolidBrush(Parent != null ? Parent.BackColor : Th.Content)) g.FillRectangle(bg, ClientRectangle);
            Color fill, line, fg;
            switch (Kind)
            {
                case BtnKind.Primary: fill = hover ? Color.FromArgb(160, 112, 250) : Th.Accent; line = fill; fg = Color.White; break;
                case BtnKind.Danger: fill = hover ? Color.FromArgb(48, 22, 24) : Color.FromArgb(30, 16, 18); line = Th.Danger; fg = Th.Danger; break;
                case BtnKind.Ghost: fill = hover ? Th.CardHi : (Parent != null ? Parent.BackColor : Th.Content); line = Color.Empty; fg = hover ? Th.Text : Th.Muted; break;
                default: fill = hover ? Th.CardHi : Th.Card; line = Th.Border; fg = Th.Text; break;
            }
            if (!Enabled) { fg = Th.Muted; if (Kind == BtnKind.Primary) { fill = Th.AccentDim; fg = Color.FromArgb(200, 190, 230); } }
            if (down && HoldMs == 0) fill = ControlPaint.Dark(fill, 0.05f);
            var r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
            using (var p = Th.Round(r, Radius))
            {
                using (var b = new SolidBrush(fill)) g.FillPath(b, p);
                if (down && HoldMs > 0)
                {
                    float k = (float)Math.Min(1.0, (DateTime.Now - downAt).TotalMilliseconds / HoldMs);
                    g.SetClip(p); using (var hb = new SolidBrush(Color.FromArgb(90, Th.Danger))) g.FillRectangle(hb, 0, 0, Width * k, Height); g.ResetClip();
                }
                if (line != Color.Empty) using (var pen = new Pen(line)) g.DrawPath(pen, p);
            }
            var tr = ClientRectangle;
            if (Glyph.Length > 0)
            {
                var ts = TextRenderer.MeasureText(Text, Font); int total = ts.Width + 22; int x0 = (Width - total) / 2;
                using (var ifont = Th.I(10f)) TextRenderer.DrawText(g, Glyph, ifont, new Rectangle(x0, 0, 18, Height), fg, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter);
                TextRenderer.DrawText(g, Text, Font, new Rectangle(x0 + 22, 0, ts.Width + 4, Height), fg, TextFormatFlags.VerticalCenter | TextFormatFlags.Left);
            }
            else TextRenderer.DrawText(g, Text, Font, tr, fg, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter | TextFormatFlags.WordBreak);
        }
    }

    class Toggle : Control
    {
        bool on; public event EventHandler CheckedChanged;
        public bool Checked { get { return on; } set { if (on == value) return; on = value; Invalidate(); if (CheckedChanged != null) CheckedChanged(this, EventArgs.Empty); } }
        public Toggle() { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true); Size = new Size(40, 22); Cursor = Cursors.Hand; }
        protected override void OnClick(EventArgs e) { Checked = !Checked; base.OnClick(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var bg = new SolidBrush(Parent != null ? Parent.BackColor : Th.Card)) g.FillRectangle(bg, ClientRectangle);
            var r = new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f);
            using (var p = Th.Round(r, (Height - 1) / 2f))
            {
                using (var b = new SolidBrush(on ? Th.Accent : Th.Input)) g.FillPath(b, p);
                using (var pen = new Pen(on ? Th.Accent : Th.Border)) g.DrawPath(pen, p);
            }
            float d = Height - 8, x = on ? Width - d - 4 : 4;
            using (var k = new SolidBrush(on ? Color.White : Th.Muted)) g.FillEllipse(k, x, 4, d, d);
        }
    }

    class NavItem : Control
    {
        public string Glyph; bool sel, hover;
        public bool Selected { get { return sel; } set { sel = value; Invalidate(); } }
        public NavItem(string glyph, string text)
        {
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true);
            Glyph = glyph; Text = text; Height = 38; Cursor = Cursors.Hand; Font = Th.F(10f); Dock = DockStyle.Top;
        }
        protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias;
            g.Clear(Th.Bg);
            if (sel || hover)
                using (var p = Th.Round(new RectangleF(8.5f, 2.5f, Width - 17, Height - 5), 9))
                using (var b = new SolidBrush(sel ? Th.Card : Color.FromArgb(20, 16, 30))) { g.FillPath(b, p); if (sel) using (var pen = new Pen(Th.Border)) g.DrawPath(pen, p); }
            var fg = sel ? Th.Text : (hover ? Th.Text : Th.Muted);
            using (var f = Th.I(11f)) TextRenderer.DrawText(g, Glyph, f, new Rectangle(18, 0, 22, Height), sel ? Th.Accent : fg, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter);
            using (var f = Th.F(10f, sel ? FontStyle.Bold : FontStyle.Regular)) TextRenderer.DrawText(g, Text, f, new Rectangle(48, 0, Width - 52, Height), fg, TextFormatFlags.VerticalCenter | TextFormatFlags.Left);
        }
    }

    /// Small round status dot + text (chips like RoALT's "Genel bakış").
    class Chip : Control
    {
        public Color Dot = Color.Empty; public bool Outline = true; public Color Ink = Th.Text;
        public Chip(string text) { SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.UserPaint, true); Text = text; Height = 30; Font = Th.F(9f, FontStyle.Bold); Margin = new Padding(4); Fit(); }
        public void Fit() { Width = TextRenderer.MeasureText(Text, Font).Width + (Dot != Color.Empty ? 50 : 30); }
        protected override void OnTextChanged(EventArgs e) { Fit(); Invalidate(); base.OnTextChanged(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var bg = new SolidBrush(Parent != null ? Parent.BackColor : Th.Content)) g.FillRectangle(bg, ClientRectangle);
            using (var p = Th.Round(new RectangleF(0.5f, 0.5f, Width - 1.5f, Height - 1.5f), (Height - 1) / 2f))
            {
                using (var b = new SolidBrush(Th.Card)) g.FillPath(b, p);
                using (var pen = new Pen(Outline ? Th.Accent : Th.Border)) g.DrawPath(pen, p);
            }
            int x = 13;
            if (Dot != Color.Empty) { using (var b = new SolidBrush(Dot)) g.FillEllipse(b, 13, Height / 2 - 4, 8, 8); x = 27; }
            TextRenderer.DrawText(g, Text, Font, new Rectangle(x, 0, Width - x - 8, Height), Ink, TextFormatFlags.VerticalCenter | TextFormatFlags.Left);
        }
    }

    /// Big number tile for the overview.
    class StatTile : RoundPanel
    {
        public string Title = "", Value = "-", Sub = ""; public Color ValueColor = Th.Text;
        public StatTile(string title) { Title = title; Height = 104; Width = 200; Margin = new Padding(6); }
        public void Set(string v, string sub = null, Color? c = null) { Value = v; if (sub != null) Sub = sub; if (c.HasValue) ValueColor = c.Value; Invalidate(); }
        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e); var g = e.Graphics;
            using (var f = Th.F(9f)) TextRenderer.DrawText(g, Title, f, new Rectangle(16, 14, Width - 24, 20), Th.Muted, TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
            using (var f = Th.D(20f)) TextRenderer.DrawText(g, Value, f, new Rectangle(14, 34, Width - 20, 38), ValueColor, TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
            using (var f = Th.F(8.5f)) TextRenderer.DrawText(g, Sub, f, new Rectangle(16, 74, Width - 24, 20), Th.Muted, TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
        }
    }

    /// Numbered step card (RoALT home style).
    class StepCard : RoundPanel
    {
        public string Num, Head, Body;
        public StepCard(string num, string head, string body) { Num = num; Head = head; Body = body; Height = 150; Margin = new Padding(6); }
        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e); var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var b = new SolidBrush(Th.Input)) g.FillEllipse(b, 18, 16, 28, 28);
            using (var f = Th.F(9f, FontStyle.Bold)) TextRenderer.DrawText(g, Num, f, new Rectangle(18, 16, 28, 28), Th.Text, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
            using (var f = Th.F(11f, FontStyle.Bold)) TextRenderer.DrawText(g, Head, f, new Rectangle(18, 54, Width - 30, 24), Th.Text, TextFormatFlags.Left);
            using (var f = Th.F(9f)) TextRenderer.DrawText(g, Body, f, new Rectangle(18, 80, Width - 32, Height - 86), Th.Muted, TextFormatFlags.Left | TextFormatFlags.WordBreak);
        }
    }

    static class UiX
    {
        static Image logo;
        public static Image Logo
        {
            get
            {
                if (logo == null)
                    try { using (var st = typeof(UiX).Assembly.GetManifestResourceStream("RoboxKitStudio.logo.png")) if (st != null) logo = Image.FromStream(st); } catch { }
                return logo;
            }
        }
        public static Icon AppIcon()
        {
            try { using (var st = typeof(UiX).Assembly.GetManifestResourceStream("RoboxKitStudio.app.ico")) if (st != null) return new Icon(st); } catch { }
            return null;
        }

        [DllImport("user32.dll")] public static extern bool ReleaseCapture();
        [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, int msg, IntPtr w, IntPtr l);
        [DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(IntPtr h, int attr, ref int v, int size);
        [DllImport("uxtheme.dll", CharSet = CharSet.Unicode)] public static extern int SetWindowTheme(IntPtr h, string app, string id);

        /// Dark scrollbars / list views (Windows 10 1809+).
        public static void DarkAll(Control root)
        {
            foreach (Control c in root.Controls)
            {
                if ((c is TextBox && ((TextBox)c).Multiline) || (c is ScrollableControl && ((ScrollableControl)c).AutoScroll) || c is ComboBox)
                    try { SetWindowTheme(c.Handle, "DarkMode_Explorer", null); } catch { }
                DarkAll(c);
            }
        }

        public static Label L(string t, float size = 9.5f, bool muted = true, FontStyle st = FontStyle.Regular)
        {
            return new Label { Text = t, AutoSize = true, Font = Th.F(size, st), ForeColor = muted ? Th.Muted : Th.Text, Margin = new Padding(4, 10, 4, 4), BackColor = Color.Transparent };
        }

        /// Text box inside a rounded field.
        public static RoundPanel Field(TextBox tb, int width, int height = 34)
        {
            tb.BorderStyle = BorderStyle.None; tb.BackColor = Th.Input; tb.ForeColor = Th.Text; tb.Font = tb.Multiline ? Th.Mono : Th.F(10f);
            var rp = new RoundPanel { Width = width, Height = height, Radius = 9, Fill = Th.Input, Line = Th.Border, Padding = tb.Multiline ? new Padding(10, 8, 4, 6) : new Padding(10, (height - 18) / 2, 8, 0), Margin = new Padding(4) };
            tb.Dock = DockStyle.Fill; rp.Controls.Add(tb); return rp;
        }

        public static ComboBox Combo(int width, bool editable = false)
        {
            return new ComboBox { DropDownStyle = editable ? ComboBoxStyle.DropDown : ComboBoxStyle.DropDownList, Width = width, FlatStyle = FlatStyle.Flat,
                                  BackColor = Th.Input, ForeColor = Th.Text, Font = Th.F(10f), Margin = new Padding(4, 6, 4, 4), MaxDropDownItems = 24 };
        }

        public static NumericUpDown Num(int min, int max, int val, int width = 64)
        {
            return new NumericUpDown { Minimum = min, Maximum = max, Value = Math.Max(min, Math.Min(max, val)), Width = width, BorderStyle = BorderStyle.None,
                                       BackColor = Th.Input, ForeColor = Th.Text, Font = Th.F(10.5f), Margin = new Padding(4, 8, 4, 4) };
        }

        /// Dark owner-drawn list view.
        public static ListView List(params string[] cols)
        {
            var lv = new ListView { View = View.Details, FullRowSelect = true, Dock = DockStyle.Fill, BorderStyle = BorderStyle.None, OwnerDraw = true,
                                    BackColor = Th.Card, ForeColor = Th.Text, Font = Th.F(9.5f), HeaderStyle = ColumnHeaderStyle.Nonclickable };
            foreach (var c in cols) { var p = c.Split(':'); lv.Columns.Add(p[0], p.Length > 1 ? int.Parse(p[1]) : 120); }
            lv.DrawColumnHeader += (s, e) => {
                using (var b = new SolidBrush(Th.Card)) e.Graphics.FillRectangle(b, e.Bounds);
                using (var f = Th.F(8.5f, FontStyle.Bold)) TextRenderer.DrawText(e.Graphics, e.Header.Text.ToUpper(new System.Globalization.CultureInfo("tr-TR")), f, new Rectangle(e.Bounds.X + 6, e.Bounds.Y, e.Bounds.Width - 8, e.Bounds.Height), Th.Muted, TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
                using (var pen = new Pen(Th.Border)) e.Graphics.DrawLine(pen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
            };
            lv.DrawItem += (s, e) => { };
            lv.Resize += (s, e) => {
                if (lv.Columns.Count == 0) return; int used = 0;
                for (int i = 0; i < lv.Columns.Count - 1; i++) used += lv.Columns[i].Width;
                lv.Columns[lv.Columns.Count - 1].Width = -2;   // fill the rest
            };
            lv.DrawSubItem += (s, e) => {
                bool sel = e.Item.Selected;
                using (var b = new SolidBrush(sel ? Th.CardHi : Th.Card)) e.Graphics.FillRectangle(b, e.Bounds);
                Color fg = Th.Text;
                string t = e.SubItem.Text;
                if (e.ColumnIndex > 0 || lv.Columns.Count == 1)
                {
                    string low = t.ToLowerInvariant();
                    if (low.StartsWith("failed") || low.Contains("hata")) fg = Th.Danger;
                    else if (low.StartsWith("uploaded") || low.StartsWith("final") || low == "evet" || low == "true") fg = Th.Ok;
                    else if (low.StartsWith("render") || low.StartsWith("voice") || low.StartsWith("anim")) fg = Th.Warn;
                }
                TextRenderer.DrawText(e.Graphics, t, lv.Font, new Rectangle(e.Bounds.X + 6, e.Bounds.Y, e.Bounds.Width - 8, e.Bounds.Height), fg, TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
                using (var pen = new Pen(Color.FromArgb(36, 30, 52))) e.Graphics.DrawLine(pen, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
            };
            return lv;
        }

        /// Page header: big title + muted subtitle.
        public static Panel Header(string title, string sub)
        {
            var p = new Panel { Dock = DockStyle.Top, Height = 74, BackColor = Th.Content };
            var t = new Label { Text = title, Font = Th.D(19f), ForeColor = Th.Text, AutoSize = true, Location = new Point(6, 6), BackColor = Th.Content };
            var s = new Label { Text = sub, Font = Th.F(9.5f), ForeColor = Th.Muted, AutoSize = true, Location = new Point(8, 46), BackColor = Th.Content };
            p.Controls.Add(t); p.Controls.Add(s); return p;
        }

        public static FlowLayoutPanel Row(int height = 46)
        {
            return new FlowLayoutPanel { Dock = DockStyle.Top, Height = height, BackColor = Th.Content, WrapContents = false, Padding = new Padding(0, 0, 0, 4) };
        }

        public static Panel Gap(int h) { return new Panel { Dock = DockStyle.Top, Height = h, BackColor = Th.Content }; }
    }
}
