// Beyond The Eye: kurulum ve başlatıcı tek programda.
// Kurulum klasörünün dışından açılırsa kurar; içinden (masaüstü simgesi) açılırsa güncelleme denetler ve oyunu başlatır.
// Derleme: derle.sh (Windows'un kendi csc.exe'si, C# 5). Seçenekler: /kaldir
// Yalnız deneme için: /kok=KLASOR (başka yere kurar, kayıt defterine ve masaüstüne dokunmaz) /kaynak=http://127.0.0.1:PORT /oto
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Beyond The Eye")]
[assembly: AssemblyProduct("Beyond The Eye")]
[assembly: AssemblyDescription("Beyond The Eye kurulum ve başlatıcı")]
[assembly: AssemblyCompany("Boğaçhan ÇAVDAR")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

static class P
{
    public const int BASLATICI = 1;   // program değişince artır: kurulu olanlar kendini yeniler
    public const string DEPO = "https://github.com/bogacavdar/BeyondTheEye/releases/";
    const string REG = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\BeyondTheEye";
    public static string Kok, Kaynak = DEPO + "latest/download/";
    public static bool Deneme, Oto, Tr;

    public static string Ben { get { return Assembly.GetExecutingAssembly().Location; } }
    public static string KuruluExe { get { return Path.Combine(Kok, "BeyondTheEye.exe"); } }
    public static string T(string tr, string en) { return Tr ? tr : en; }

    [STAThread]
    static int Main(string[] args)
    {
        Tr = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "tr";
        Kok = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "BeyondTheEye");
        bool kaldir = false;
        foreach (string a in args)
        {
            if (a == "/kaldir") kaldir = true;
            else if (a == "/oto") Oto = true;
            else if (a.StartsWith("/kok=")) { Kok = Path.GetFullPath(a.Substring(5)); Deneme = true; }
            else if (a.StartsWith("/kaynak=http://127.0.0.1:")) Kaynak = a.Substring(8).TrimEnd('/') + "/";
        }
        ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;   // TLS 1.2
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        bool ilk;
        using (Mutex m = new Mutex(true, "BeyondTheEye_Baslatici_" + Kok.ToLowerInvariant().GetHashCode().ToString("x"), out ilk))
        {
            if (!ilk) return 0;       // simgeye iki kez basıldı
            if (kaldir) return Kaldir();
            bool kurulu = string.Equals(Path.GetFullPath(Ben), Path.GetFullPath(KuruluExe), StringComparison.OrdinalIgnoreCase);
            Pencere p = new Pencere(!kurulu);
            Application.Run(p);
            if (p.Baslat) return Oyna(p.Yeni);
            return p.Hata ? 1 : 0;
        }
    }

    public static void Log(string s)
    {
        try
        {
            string f = Path.Combine(Kok, "baslatici.log");
            if (File.Exists(f) && new FileInfo(f).Length > 200000) File.Delete(f);
            File.AppendAllText(f, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss ") + s + "\r\n", Encoding.UTF8);
        }
        catch { }
    }

    // ---- oyunu başlat; yeni sürüm açılır açılmaz çökerse öncekine dön
    static int Oyna(Surum yeni)
    {
        Durum d = Durum.Oku();
        bool taze = d.Denendi != d.Simdiki;
        string exe = d.Exe(d.Simdiki);
        if (exe == null) { Log("oyun dosyası yok"); return 2; }
        Process o = Ac(exe);
        Log("açıldı " + d.Simdiki);
        if (yeni != null) KendiniYenile(yeni);
        if (o == null) return 3;
        if (taze)
        {
            if (o.WaitForExit(12000) && o.ExitCode != 0)
            {
                Log("sürüm " + d.Simdiki + " açılışta kapandı, kod " + o.ExitCode);
                string eski = d.Onceki == "" ? null : d.Exe(d.Onceki);
                if (eski != null)
                {
                    d.Kotu = d.Simdiki; d.Simdiki = d.Onceki; d.Onceki = ""; d.Denendi = d.Simdiki; d.Yaz();
                    Ac(eski);
                    Log("önceki sürüm açıldı " + d.Simdiki);
                }
                return 0;
            }
            d.Denendi = d.Simdiki; d.Yaz();
        }
        Temizle(d);
        return 0;
    }

    static Process Ac(string exe)
    {
        try
        {
            ProcessStartInfo i = new ProcessStartInfo(exe);
            i.WorkingDirectory = Path.GetDirectoryName(exe);
            i.UseShellExecute = false;
            return Process.Start(i);
        }
        catch (Exception e) { Log("açılamadı: " + e.Message); MessageBox.Show(T("Oyun açılamadı: ", "Could not start the game: ") + e.Message, "Beyond The Eye"); return null; }
    }

    static void Temizle(Durum d)
    {
        try
        {
            foreach (string k in Directory.GetDirectories(Path.Combine(Kok, "surumler")))
            {
                string ad = Path.GetFileName(k);
                if (ad != d.Simdiki && ad != d.Onceki) try { Directory.Delete(k, true); } catch { }
            }
            string ind = Path.Combine(Kok, "indirilen");
            if (Directory.Exists(ind)) Directory.Delete(ind, true);
            if (File.Exists(KuruluExe + ".eski")) File.Delete(KuruluExe + ".eski");
        }
        catch { }
    }

    static void KendiniYenile(Surum y)
    {
        if (y.Baslatici <= BASLATICI || y.BaslaticiAdres == "") return;
        try
        {
            string n = KuruluExe + ".yeni";
            Indirici.Al(y.BaslaticiAdres, n, y.BaslaticiSha, 0, null, null);
            if (File.Exists(KuruluExe + ".eski")) File.Delete(KuruluExe + ".eski");
            File.Move(KuruluExe, KuruluExe + ".eski");
            try { File.Move(n, KuruluExe); }
            catch { File.Move(KuruluExe + ".eski", KuruluExe); throw; }
            Log("başlatıcı yenilendi " + y.Baslatici);
        }
        catch (Exception e) { Log("başlatıcı yenilenemedi: " + e.Message); }
    }

    // ---- kurulum
    public static void KendiniKoy()
    {
        Directory.CreateDirectory(Kok);
        if (!string.Equals(Path.GetFullPath(Ben), Path.GetFullPath(KuruluExe), StringComparison.OrdinalIgnoreCase))
            File.Copy(Ben, KuruluExe, true);
    }

    static string[] Kisayollar()
    {
        if (Deneme) return new string[] { Path.Combine(Kok, "masaustu-deneme.lnk") };
        return new string[] {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Beyond The Eye.lnk"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Beyond The Eye.lnk") };
    }

    public static void KisayolVeKayit(string surum)
    {
        foreach (string k in Kisayollar())
        {
            IShellLinkW l = (IShellLinkW)new ShellLink();
            l.SetPath(KuruluExe); l.SetWorkingDirectory(Kok); l.SetIconLocation(KuruluExe, 0); l.SetDescription("Beyond The Eye");
            ((IPersistFile)l).Save(k, true);
        }
        KayitYaz(surum);
    }

    public static void KayitYaz(string surum)
    {
        if (Deneme) return;
        try
        {
            using (RegistryKey r = Registry.CurrentUser.CreateSubKey(REG))
            {
                r.SetValue("DisplayName", "Beyond The Eye"); r.SetValue("DisplayVersion", surum); r.SetValue("Publisher", "Boğaçhan ÇAVDAR");
                r.SetValue("DisplayIcon", KuruluExe); r.SetValue("InstallLocation", Kok); r.SetValue("UninstallString", "\"" + KuruluExe + "\" /kaldir");
                r.SetValue("NoModify", 1); r.SetValue("NoRepair", 1); r.SetValue("EstimatedSize", 360000);
            }
        }
        catch (Exception e) { Log("kayıt: " + e.Message); }
    }

    static int Kaldir()
    {
        if (!Oto && MessageBox.Show(T("Beyond The Eye kaldırılsın mı? Oyun kaydın silinmez.", "Remove Beyond The Eye? Your saved game is kept."), "Beyond The Eye", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) return 0;
        // yalnız bu programın koyduğu dosyalar silinir; klasör ancak boş kalırsa gider
        string s = Path.Combine(Kok, "surumler");
        try { if (Directory.Exists(s)) Directory.Delete(s, true); }
        catch { MessageBox.Show(T("Oyun açık görünüyor. Oyunu kapatıp yeniden dene.", "The game seems to be running. Close it and try again."), "Beyond The Eye"); return 1; }
        try { string i = Path.Combine(Kok, "indirilen"); if (Directory.Exists(i)) Directory.Delete(i, true); } catch { }
        foreach (string f in new string[] { "durum.txt", "durum.txt.yeni", "baslatici.log", "BeyondTheEye.exe.eski", "BeyondTheEye.exe.yeni" })
            try { File.Delete(Path.Combine(Kok, f)); } catch { }
        foreach (string k in Kisayollar()) try { File.Delete(k); } catch { }
        if (!Deneme) try { Registry.CurrentUser.DeleteSubKey(REG, false); } catch { }
        if (!Oto) MessageBox.Show(T("Beyond The Eye kaldırıldı.", "Beyond The Eye was removed."), "Beyond The Eye");
        ProcessStartInfo c = new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & del \"" + KuruluExe + "\" & rmdir \"" + Kok + "\"");
        c.CreateNoWindow = true; c.UseShellExecute = false; c.WorkingDirectory = Path.GetTempPath();
        Process.Start(c);
        return 0;
    }
}

// Kurulu sürümün kaydı (durum.txt)
class Durum
{
    public string Simdiki = "", Onceki = "", Kotu = "", Denendi = "";
    static string Dosya { get { return Path.Combine(P.Kok, "durum.txt"); } }

    public static Durum Oku()
    {
        Durum d = new Durum();
        Dictionary<string, string> s = Ayristir(File.Exists(Dosya) ? File.ReadAllText(Dosya) : "");
        d.Simdiki = Al(s, "simdiki"); d.Onceki = Al(s, "onceki"); d.Kotu = Al(s, "kotu"); d.Denendi = Al(s, "denendi");
        if (d.Exe(d.Simdiki) == null)
        {
            // kayıt bozuk ya da dosya silinmiş: diskteki en yeni sağlam sürüme bak
            d.Simdiki = "";
            string k = Path.Combine(P.Kok, "surumler");
            if (Directory.Exists(k))
                foreach (string a in Directory.GetDirectories(k))
                {
                    string ad = Path.GetFileName(a);
                    if (ad != d.Kotu && d.Exe(ad) != null && Surum.Yeni(ad, d.Simdiki)) d.Simdiki = ad;
                }
        }
        return d;
    }

    public void Yaz()
    {
        string y = Dosya + ".yeni";
        File.WriteAllText(y, "simdiki=" + Simdiki + "\r\nonceki=" + Onceki + "\r\nkotu=" + Kotu + "\r\ndenendi=" + Denendi + "\r\n");
        if (File.Exists(Dosya)) File.Replace(y, Dosya, null); else File.Move(y, Dosya);
    }

    public string Exe(string surum)
    {
        Version v;
        if (!Version.TryParse(surum, out v)) return null;
        string k = Path.Combine(P.Kok, "surumler", surum);
        if (!Directory.Exists(k)) return null;
        string[] e = Directory.GetFiles(k, "*.exe");
        return e.Length > 0 ? e[0] : null;
    }

    public static Dictionary<string, string> Ayristir(string t)
    {
        Dictionary<string, string> s = new Dictionary<string, string>();
        foreach (string l in t.Split('\n'))
        {
            int i = l.IndexOf('=');
            if (i > 0) s[l.Substring(0, i).Trim().TrimStart('\uFEFF')] = l.Substring(i + 1).Trim();
        }
        return s;
    }
    public static string Al(Dictionary<string, string> s, string a) { string v; return s.TryGetValue(a, out v) ? v : ""; }
}

// Yayındaki sürümün bilgisi (GitHub'daki surum.txt)
class Surum
{
    public string No, Adres, Sha, BaslaticiAdres, BaslaticiSha;
    public long Boyut;
    public int Baslatici;

    public static bool Yeni(string a, string b)
    {
        Version x, y;
        if (!Version.TryParse(a, out x)) return false;
        return !Version.TryParse(b, out y) || x > y;
    }

    public static Surum Getir()
    {
        HttpWebRequest r = Indirici.Istek(P.Kaynak + "surum.txt");
        r.Timeout = 6000; r.ReadWriteTimeout = 6000;
        string t;
        using (WebResponse c = r.GetResponse())
        using (StreamReader o = new StreamReader(c.GetResponseStream(), Encoding.UTF8))
        {
            char[] b = new char[8192]; int n = o.ReadBlock(b, 0, b.Length); t = new string(b, 0, n);
        }
        Dictionary<string, string> s = Durum.Ayristir(t);
        Surum y = new Surum();
        y.No = Durum.Al(s, "surum"); y.Adres = Durum.Al(s, "adres"); y.Sha = Durum.Al(s, "sha256").ToLowerInvariant();
        y.BaslaticiAdres = Durum.Al(s, "baslatici_adres"); y.BaslaticiSha = Durum.Al(s, "baslatici_sha256").ToLowerInvariant();
        long.TryParse(Durum.Al(s, "boyut"), out y.Boyut); int.TryParse(Durum.Al(s, "baslatici"), out y.Baslatici);
        Version v;
        if (!Version.TryParse(y.No, out v) || y.Sha.Length != 64 || !Guvenli(y.Adres)) throw new InvalidDataException("surum.txt");
        if (!Guvenli(y.BaslaticiAdres) || y.BaslaticiSha.Length != 64) y.Baslatici = 0;
        return y;
    }

    // dosyalar yalnız oyunun kendi sayfasından gelir
    static bool Guvenli(string a) { return a.StartsWith(P.DEPO) || (P.Kaynak.StartsWith("http://127.0.0.1:") && a.StartsWith(P.Kaynak)); }
}

static class Indirici
{
    public static HttpWebRequest Istek(string adres)
    {
        HttpWebRequest r = (HttpWebRequest)WebRequest.Create(adres);
        r.UserAgent = "BeyondTheEye-Baslatici"; r.AllowAutoRedirect = true;
        r.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        return r;
    }

    // Yarım kalan indirme kaldığı yerden sürer; özet tutmazsa dosya atılır
    public static void Al(string adres, string hedef, string sha, long boyut, Action<long, long> ilerle, Func<bool> dur)
    {
        string yarim = hedef + ".yarim";
        Exception son = null;
        for (int deneme = 0; deneme < 4; deneme++)
        {
            if (deneme > 0) Thread.Sleep(1500 * deneme);
            try
            {
                long var_ = File.Exists(yarim) ? new FileInfo(yarim).Length : 0;
                if (boyut > 0 && var_ > boyut) { File.Delete(yarim); var_ = 0; }
                if (boyut <= 0 || var_ < boyut)
                {
                    HttpWebRequest r = Istek(adres);
                    r.Timeout = 20000; r.ReadWriteTimeout = 20000;
                    if (var_ > 0) r.AddRange(var_);
                    using (HttpWebResponse c = (HttpWebResponse)r.GetResponse())
                    {
                        bool devam = c.StatusCode == HttpStatusCode.PartialContent;
                        if (!devam) var_ = 0;
                        long top = boyut > 0 ? boyut : var_ + c.ContentLength;
                        using (Stream g = c.GetResponseStream())
                        using (FileStream f = new FileStream(yarim, devam ? FileMode.Append : FileMode.Create, FileAccess.Write))
                        {
                            byte[] b = new byte[131072]; int n;
                            while ((n = g.Read(b, 0, b.Length)) > 0)
                            {
                                f.Write(b, 0, n); var_ += n;
                                if (ilerle != null) ilerle(var_, top);
                                if (dur != null && dur()) throw new OperationCanceledException();
                            }
                        }
                    }
                }
                if (Ozet(yarim) != sha) { bool eksik = boyut > 0 && new FileInfo(yarim).Length < boyut; if (!eksik) File.Delete(yarim); throw new InvalidDataException(P.T("İndirilen dosya eksik ya da bozuk", "The download is incomplete or damaged")); }
                if (File.Exists(hedef)) File.Delete(hedef);
                File.Move(yarim, hedef);
                return;
            }
            catch (OperationCanceledException) { throw; }
            catch (Exception e) { son = e; P.Log("indirme " + (deneme + 1) + ": " + e.Message); }
        }
        throw son;
    }

    static string Ozet(string f)
    {
        using (SHA256 h = SHA256.Create())
        using (FileStream s = File.OpenRead(f))
            return BitConverter.ToString(h.ComputeHash(s)).Replace("-", "").ToLowerInvariant();
    }
}

class Pencere : Form
{
    public bool Baslat, Hata;
    public Surum Yeni;
    readonly bool kur;
    readonly float o;
    readonly Button ana, atla;
    readonly System.Windows.Forms.Timer gec = new System.Windows.Forms.Timer();
    readonly Image arka;
    readonly Font buyuk, orta, kucuk;
    string durum = "", alt = "";
    double oran = -1;
    volatile bool dur;
    bool calisiyor, bitti, gorunur;
    static readonly Color ALTIN = Color.FromArgb(236, 205, 138), ACIK = Color.FromArgb(226, 228, 242), SOLUK = Color.FromArgb(158, 164, 196);

    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, IntPtr l);

    public Pencere(bool kurulum)
    {
        kur = kurulum;
        using (Graphics g = Graphics.FromHwnd(IntPtr.Zero)) o = g.DpiX / 96f;
        arka = Image.FromStream(Assembly.GetExecutingAssembly().GetManifestResourceStream("arka.jpg"));
        buyuk = new Font("Georgia", 25f); orta = new Font("Segoe UI", 11.5f); kucuk = new Font("Segoe UI", 9f);
        Text = "Beyond The Eye"; FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.CenterScreen;
        AutoScaleMode = AutoScaleMode.None; ClientSize = new Size(B(760), B(430)); DoubleBuffered = true; BackColor = Color.FromArgb(9, 10, 26);
        try { Icon = Icon.ExtractAssociatedIcon(P.Ben); } catch { }
        ana = Dugme(P.T("Kur", "Install"), 40, 338, 170, 46, true); ana.Click += AnaTik;
        atla = Dugme(P.T("Vazgeç", "Cancel"), 222, 338, 120, 46, false); atla.Click += AtlaTik;
        MouseDown += delegate(object s, MouseEventArgs e) { if (e.Button == MouseButtons.Left) { ReleaseCapture(); SendMessage(Handle, 0xA1, (IntPtr)2, IntPtr.Zero); } };
        if (kur)
        {
            gorunur = true;
            durum = P.T("Oyun bilgisayarına kurulacak ve masaüstüne simgesi gelecek.", "The game will be installed with a desktop icon.");
            alt = P.T("Yaklaşık 285 MB iner. Sonraki sürümler kendiliğinden gelir.", "About 285 MB to download. Updates arrive by themselves.");
            AcceptButton = ana;
        }
        else
        {
            Opacity = 0; ShowInTaskbar = false;     // denetim kısa sürerse pencere hiç görünmez
            durum = P.T("Güncelleme denetleniyor…", "Checking for updates…");
            ana.Visible = false; atla.Visible = false;
            gec.Interval = 1200; gec.Tick += delegate { gec.Stop(); if (!bitti) Goster(); };
        }
        Shown += delegate { if (!kur) { gec.Start(); Calis(); } else if (P.Oto) AnaTik(null, null); };
        FormClosing += delegate { dur = true; };
    }

    int B(float v) { return (int)Math.Round(v * o); }

    Button Dugme(string t, int x, int y, int w, int h, bool dolu)
    {
        Button b = new Button();
        b.Text = t; b.SetBounds(B(x), B(y), B(w), B(h)); b.FlatStyle = FlatStyle.Flat; b.Font = orta; b.Cursor = Cursors.Hand;
        b.BackColor = dolu ? ALTIN : Color.FromArgb(22, 24, 52); b.ForeColor = dolu ? Color.FromArgb(20, 20, 44) : ACIK;
        b.FlatAppearance.BorderSize = dolu ? 0 : 1; b.FlatAppearance.BorderColor = Color.FromArgb(84, 90, 140);
        b.FlatAppearance.MouseOverBackColor = dolu ? Color.FromArgb(250, 224, 166) : Color.FromArgb(36, 39, 78);
        Controls.Add(b);
        return b;
    }

    void Goster()
    {
        gorunur = true; Opacity = 1; ShowInTaskbar = true; Activate();
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        Graphics g = e.Graphics;
        g.InterpolationMode = InterpolationMode.HighQualityBicubic; g.DrawImage(arka, ClientRectangle);
        TextFormatFlags f = TextFormatFlags.WordBreak | TextFormatFlags.NoPadding;
        TextRenderer.DrawText(g, "BEYOND\r\nTHE EYE", buyuk, new Rectangle(B(38), B(46), B(300), B(110)), ALTIN, f);
        TextRenderer.DrawText(g, durum, orta, new Rectangle(B(40), B(170), B(300), B(74)), ACIK, f);
        TextRenderer.DrawText(g, alt, kucuk, new Rectangle(B(40), B(oran >= 0 ? 286 : 250), B(300), B(44)), SOLUK, f);
        if (oran >= 0)
        {
            using (SolidBrush z = new SolidBrush(Color.FromArgb(44, 48, 88))) g.FillRectangle(z, B(40), B(266), B(300), B(6));
            using (SolidBrush d = new SolidBrush(ALTIN)) g.FillRectangle(d, B(40), B(266), (int)(B(300) * Math.Min(1, oran)), B(6));
        }
        using (Pen k = new Pen(Color.FromArgb(70, 76, 124))) g.DrawRectangle(k, 0, 0, Width - 1, Height - 1);
    }

    void De(string d, string a, double or)
    {
        if (IsDisposed || dur && !bitti) return;
        try { BeginInvoke((Action)delegate { durum = d; alt = a; oran = or; Invalidate(); }); } catch (InvalidOperationException) { }
    }

    void AnaTik(object s, EventArgs e)
    {
        if (calisiyor) return;
        if (bitti) { Baslat = true; Close(); return; }
        Hata = false; ana.Visible = false; atla.SetBounds(B(40), B(338), B(170), B(46));
        durum = P.T("Hazırlanıyor…", "Preparing…"); alt = ""; Invalidate();
        Calis();
    }

    void AtlaTik(object s, EventArgs e)
    {
        dur = true;
        if (!kur) Baslat = true;     // güncellemeyi sonraya bırak, eldeki sürümü aç
        Close();
    }

    void Calis()
    {
        calisiyor = true;
        Thread t = new Thread(Is); t.IsBackground = true; t.SetApartmentState(ApartmentState.STA); t.Start();
    }

    void Is()
    {
        string hata = null;
        Durum d = null;
        try
        {
            if (kur) P.KendiniKoy();
            d = Durum.Oku();
            Yeni = Surum.Getir();
            bool gerek = Surum.Yeni(Yeni.No, d.Simdiki) && (Yeni.No != d.Kotu || d.Simdiki == "");
            P.Log("yayında " + Yeni.No + ", kurulu " + (d.Simdiki == "" ? "yok" : d.Simdiki));
            if (gerek) Guncelle(d, Yeni);
        }
        catch (OperationCanceledException) { return; }
        catch (Exception e) { hata = e.Message; P.Log("hata: " + e.Message); }
        if (d == null || d.Simdiki == "" ) { if (hata == null) hata = "?"; }
        else if (!kur) hata = null;  // internet yok ya da indirme olmadı: eldeki sürümle devam
        if (hata == null && kur)
            try { P.KisayolVeKayit(d.Simdiki); } catch (Exception e) { hata = e.Message; P.Log("kısayol: " + e.Message); }
        if (dur || IsDisposed) return;
        try { BeginInvoke((Action)delegate { Bitir(hata, d); }); } catch (InvalidOperationException) { }
    }

    void Guncelle(Durum d, Surum y)
    {
        string no = y.No;
        string bas = d.Simdiki == "" ? P.T("Oyun indiriliyor (" + no + ")", "Downloading the game (" + no + ")") : P.T("Yeni sürüm geliyor: " + no, "New version: " + no);
        bool eldeVar = d.Simdiki != "";
        BeginInvoke((Action)delegate
        {
            gec.Stop(); if (!gorunur) Goster();
            atla.Text = kur ? P.T("Vazgeç", "Cancel") : P.T("Şimdilik geç", "Skip for now");
            atla.SetBounds(B(40), B(338), B(170), B(46)); atla.Visible = kur || eldeVar;
        });
        De(bas, "", 0);
        DriveInfo di = new DriveInfo(Path.GetPathRoot(P.Kok));
        if (di.AvailableFreeSpace < y.Boyut + 600L * 1024 * 1024) throw new IOException(P.T("Diskte yer yok: yaklaşık 900 MB gerekli.", "Not enough disk space: about 900 MB needed."));
        string ind = Path.Combine(P.Kok, "indirilen"); Directory.CreateDirectory(ind);
        string zip = Path.Combine(ind, no + "-" + y.Sha.Substring(0, 12) + ".zip");
        int son = 0;
        Indirici.Al(y.Adres, zip, y.Sha, y.Boyut, delegate(long a, long b)
        {
            int t = Environment.TickCount;
            if (a < b && t - son < 120) return;
            son = t; De(bas, (a >> 20) + " / " + (b >> 20) + " MB", b > 0 ? 0.92 * a / b : 0);
        }, delegate { return dur; });
        De(P.T("Kuruluyor…", "Installing…"), "", 0.94);
        string hedef = Path.Combine(P.Kok, "surumler", no), gecici = hedef + ".kuruluyor";
        if (Directory.Exists(gecici)) Directory.Delete(gecici, true);
        Directory.CreateDirectory(gecici);
        string taban = Path.GetFullPath(gecici) + Path.DirectorySeparatorChar;
        using (ZipArchive z = ZipFile.OpenRead(zip))
            foreach (ZipArchiveEntry g in z.Entries)
            {
                string yol = Path.GetFullPath(Path.Combine(gecici, g.FullName));
                if (!yol.StartsWith(taban, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("zip");
                if (g.FullName.EndsWith("/")) { Directory.CreateDirectory(yol); continue; }
                Directory.CreateDirectory(Path.GetDirectoryName(yol)); g.ExtractToFile(yol, true);
            }
        if (Directory.GetFiles(gecici, "*.exe").Length == 0) throw new InvalidDataException(P.T("Pakette oyun yok", "No game in the package"));
        if (dur) throw new OperationCanceledException();
        if (Directory.Exists(hedef)) Directory.Delete(hedef, true);
        Directory.Move(gecici, hedef);
        d.Onceki = d.Simdiki; d.Simdiki = no; d.Kotu = ""; d.Yaz();
        try { File.Delete(zip); } catch { }
        P.KayitYaz(no); P.Log("kuruldu " + no);
        De(P.T("Hazır", "Ready"), "", 1);
    }

    void Bitir(string hata, Durum d)
    {
        calisiyor = false; gec.Stop();
        if (hata != null)
        {
            Hata = true;
            if (P.Oto) { Close(); return; }
            durum = P.T("Olmadı. İnternet bağlantını denetleyip yeniden dene.", "That did not work. Check your connection and try again."); alt = hata; oran = -1;
            ana.Text = P.T("Yeniden dene", "Try again"); ana.Visible = true; atla.Text = P.T("Kapat", "Close"); atla.Visible = true;
            atla.SetBounds(B(222), B(338), B(120), B(46));
            if (!kur) { atla.Click -= AtlaTik; atla.Click += delegate { Close(); }; }
            if (!gorunur) Goster();
            Invalidate(); return;
        }
        bitti = true;
        if (!kur) { Baslat = true; Close(); return; }
        if (P.Oto) { Close(); return; }
        durum = P.T("Kuruldu. Artık masaüstündeki simgeden açabilirsin.", "Installed. You can start it from the desktop icon.");
        alt = P.T("Sürüm ", "Version ") + d.Simdiki; oran = -1;
        ana.Text = P.T("Oyna", "Play"); ana.Visible = true; atla.Text = P.T("Kapat", "Close"); atla.Visible = true;
        atla.SetBounds(B(222), B(338), B(120), B(46));
        Invalidate();
    }
}

[ComImport, Guid("00021401-0000-0000-C000-000000000046")] class ShellLink { }
[ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
interface IShellLinkW
{
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int c, IntPtr d, int x);
    void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder n, int c);
    void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string n);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder d, int c);
    void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string d);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder a, int c);
    void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string a);
    void GetHotkey(out short k); void SetHotkey(short k);
    void GetShowCmd(out int c); void SetShowCmd(int c);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder i, int c, out int n);
    void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string i, int n);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string p, int r);
    void Resolve(IntPtr h, int f); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string f);
}
