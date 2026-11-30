#!/usr/bin/env python3
"""Tarayıcı motorları için ortak kare yakalayıcı.
  python3 ortak/yakala.py <sayfa> <cikis_klasoru> [genislik] [yukseklik]
<sayfa> paket köküne göre yol (ör. ornek/ucan-makine/sahneler/01-paperjs/sayfa.html).
Sayfa ortak/surucu.js'i kur()/kare(f) ile çağırır; kareler cikis/0000.png ... olarak yazılır.
Zaman kare numarasından gelir; Math.random yok, iki koşu aynı kareyi verir."""
import http.server, os, sys, subprocess, threading, shutil, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_WIN_CHROME = [os.path.join(p, "Google", "Chrome", "Application", "chrome.exe")
               for p in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")) if p]
_VARSAYILAN_CHROME = {"win32": next((p for p in _WIN_CHROME if os.path.isfile(p)), r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                      "linux": shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser") or "google-chrome"}.get(sys.platform, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHROME = os.environ.get("CHROME", _VARSAYILAN_CHROME)   # Windows portu (FC Youtube Editör, 30.11.2026)
ANGLE = {"win32": "d3d11", "darwin": "metal"}.get(sys.platform, "default")
sayfa, cikis = sys.argv[1], os.path.abspath(sys.argv[2])
W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1920, 1080)
import re
if os.path.isdir(cikis):   # yalnız daha önce bu betiğin yazdığı kare klasörü silinir; başka dosya varsa dokunma
    yabanci = [f for f in os.listdir(cikis) if not re.fullmatch(r"\d{4}\.png", f)]
    if yabanci: sys.exit(f"{cikis} içinde kare dışı dosyalar var ({', '.join(yabanci[:3])}...). Boş ya da yeni bir klasör ver.")
    shutil.rmtree(cikis)
os.makedirs(cikis)
import time
bitti = threading.Event(); durum = {"hata": None, "son": time.time(), "kare": 0}
class I(http.server.SimpleHTTPRequestHandler):
    def handle(s):
        try: super().handle()
        except (ConnectionResetError, BrokenPipeError): pass   # Chrome closing a keep-alive socket at exit
    protocol_version = "HTTP/1.1"   # Windows: keep-alive; yeni bağlantı fırtınası "Failed to fetch" veriyordu
    def __init__(s, *a, **k): super().__init__(*a, directory=KOK, **k)
    def log_message(s, *a): pass
    def end_headers(s): s.send_header("Cache-Control", "no-store"); super().end_headers()
    def do_POST(s):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(s.path); q = parse_qs(u.query); veri = s.rfile.read(int(s.headers.get("Content-Length", 0)))
        durum["son"] = time.time()
        if u.path == "/kare": durum["kare"] += 1; open(os.path.join(cikis, f"{int(q['i'][0]):04d}.png"), "wb").write(veri)
        elif u.path == "/log": print("[sayfa]", veri.decode("utf-8", "replace"), flush=True)
        elif u.path == "/bitti":
            m = veri.decode(); print("[sayfa] bitti:", m, flush=True)
            if m.startswith("hata"): durum["hata"] = m
            bitti.set()
        s.send_response(200); s.send_header("Content-Length", "0"); s.end_headers()
http.server.ThreadingHTTPServer.allow_reuse_address = True
http.server.ThreadingHTTPServer.request_queue_size = 128   # Windows: kısa kuyruk bağlantıyı reddediyordu
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), I); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
prof = tempfile.mkdtemp(prefix="vm-yakala-")
from urllib.parse import quote
sayfa_url = quote(sayfa.replace("\\", "/"), safe="/:?&=%+")
p = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={prof}", "--no-first-run", f"--use-angle={ANGLE}", "--enable-gpu",
                      "--ignore-gpu-blocklist", "--js-flags=--expose-gc", f"--window-size={W},{H}", f"http://127.0.0.1:{port}/{sayfa_url}"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    ok = False
    while not ok:   # 60 sn hiç ses gelmezse sayfa yüklenmemiştir (çoğu zaman JS sözdizimi hatası)
        ok = bitti.wait(timeout=2)
        if not ok and time.time() - durum["son"] > 60:
            print(f"ZAMAN AŞIMI: 60 sn sayfadan ses yok ({durum['kare']} kare geldi). Sözdizimini sına: node --check <js>"); break
finally:
    p.terminate(); p.wait(); shutil.rmtree(prof, ignore_errors=True); srv.shutdown()   # başsız Chrome öksüz kalmasın
if not ok: sys.exit(2)
if durum["hata"]: sys.exit(1)
