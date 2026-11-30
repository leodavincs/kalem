// node ses/render.mjs <paket köküne göre olaylar.json> <cikis.wav>
import http from "http"; import fs from "fs"; import path from "path"; import puppeteer from "puppeteer-core";
const KOK = path.resolve(import.meta.dirname, "..");
const CHROME = process.env.CHROME ||
  (process.platform === "win32" ? [process.env.ProgramFiles, process.env["ProgramFiles(x86)"], process.env.LOCALAPPDATA].filter(Boolean).map((p) => path.join(p, "Google/Chrome/Application/chrome.exe")).find(fs.existsSync)
    : process.platform === "darwin" ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : undefined) ||
  ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium"].find(fs.existsSync);
if (!CHROME) throw new Error("Google Chrome bulunamadı; CHROME değişkeniyle çalıştırılabilir dosya yolunu ver");
const mime = { ".json": "application/json", ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript" };
const srv = http.createServer((q, r) => { const p = path.resolve(KOK, "." + decodeURIComponent(q.url.split("?")[0])); if (!p.startsWith(KOK + path.sep)) { r.writeHead(404); r.end(); return; } fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { "content-type": mime[path.extname(p)] || "application/octet-stream" }); r.end(d); } }); }).listen(0, "127.0.0.1");   // yalnız bu bilgisayar; ağdaki başkası bağlanamaz
await new Promise((ok) => (srv.listening ? ok() : srv.once("listening", ok)));   // adres verilince dinleme gecikmeli başlar
const port = srv.address().port;
const br = await puppeteer.launch({ executablePath: CHROME, headless: "new", args: ["--autoplay-policy=no-user-gesture-required"] });
try {
  const pg = await br.newPage(); pg.on("pageerror", (e) => console.log("[hata]", e.message));
  const u = new URL("/ses/ses.html", `http://127.0.0.1:${port}`); u.searchParams.set("o", "/" + process.argv[2].replaceAll("\\", "/"));
  await pg.goto(u.href); await pg.waitForFunction("window.hazir", { timeout: 20000 });
  const [L, R] = await pg.evaluate(() => window.render());
  const f = (b) => new Float32Array(new Uint8Array(Buffer.from(b, "base64")).buffer);
  const l = f(L), rr = f(R), n = l.length, out = Buffer.alloc(44 + n * 4);
  out.write("RIFF", 0); out.writeUInt32LE(36 + n * 4, 4); out.write("WAVEfmt ", 8); out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20); out.writeUInt16LE(2, 22);
  out.writeUInt32LE(44100, 24); out.writeUInt32LE(44100 * 4, 28); out.writeUInt16LE(4, 32); out.writeUInt16LE(16, 34); out.write("data", 36); out.writeUInt32LE(n * 4, 40);
  const c = (x) => Math.max(-32768, Math.min(32767, Math.round(x * 32767)));
  for (let i = 0; i < n; i++) { out.writeInt16LE(c(l[i]), 44 + i * 4); out.writeInt16LE(c(rr[i]), 46 + i * 4); }
  fs.writeFileSync(process.argv[3], out); console.log("ses", (n / 44100).toFixed(2), "sn");
} finally { await br.close(); srv.close(); }   // başsız Chrome öksüz kalmasın
