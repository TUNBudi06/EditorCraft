// Per-element captures (each card/step/button on its own), the site's font files, and live hero video.
// Member profiles (real people) are never captured.
import { chromium } from "playwright";
import fs from "node:fs";
const OUT = "shots/parts";
fs.mkdirSync(OUT, { recursive: true });
fs.mkdirSync("fonts", { recursive: true });
fs.mkdirSync("video", { recursive: true });
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, recordVideo: { dir: "video", size: { width: 1440, height: 900 } } });
const p = await ctx.newPage();
const fontUrls = new Set();
p.on("response", (r) => { if (/\.(woff2?|ttf|otf)(\?|$)/.test(r.url())) fontUrls.add(r.url()); });
await p.goto("https://menikahsalafi.com", { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(9000); // the quote carousel turns a couple of times (video)
for (const btn of await p.$$("button[aria-label*='lose' i]")) { try { await btn.click({ timeout: 500 }); } catch {} }
const H = await p.evaluate(() => document.body.scrollHeight);
for (let y = 0; y < H; y += 40) { await p.evaluate((y) => scrollTo(0, y), y); await p.waitForTimeout(30); }
await p.evaluate(() => scrollTo(0, 0));
await p.waitForTimeout(800);

async function save(name, el) {
  if (!el) { console.log("missing", name); return; }
  await el.scrollIntoViewIfNeeded();
  await p.waitForTimeout(1300);
  await el.screenshot({ path: OUT + "/" + name + ".png", omitBackground: true });
  console.log("part", name);
}
async function button(name, label) {
  const h = await p.evaluateHandle((src) => [...document.querySelectorAll("a,button")].find((e) => new RegExp(src, "i").test(e.innerText)), label);
  await save(name, h.asElement());
}
// the smallest element holding the text that looks like a card (border, shadow or background)
async function card(name, text) {
  const h = await p.evaluateHandle((t) => {
    const c = [...document.querySelectorAll("div,article,li,blockquote,figure")].filter((e) => e.innerText && e.innerText.includes(t));
    c.sort((a, b) => a.innerText.length - b.innerText.length);
    const looks = (e) => { const s = getComputedStyle(e); return (s.borderStyle !== "none" && parseFloat(s.borderWidth) > 0) || s.boxShadow !== "none" || (s.backgroundColor !== "rgba(0, 0, 0, 0)" && s.backgroundColor !== "transparent"); };
    return c.find(looks) || c[0];
  }, text);
  await save(name, h.asElement());
}

await save("hero-h1", await p.$("section h1"));
await button("hero-cta", "Mulai Ta'aruf");
await button("cta-daftar", "Daftar sekarang");
await card("quote", "Dia menciptakan untukmu");
await card("hero-features", "Step-nya Jelas");
await card("why-privasi", "Data dan chat dibatasi");
await card("why-syari", "Admin hadir sebagai perantara");
await card("why-tersaring", "Screening ringan");
const steps = ["Isi biodata seperlunya", "Tarik minat ke profil", "Admin bantu jaga komunikasi", "Tatap muka dengan pendamping", "Langkah final yang lebih"];
for (let i = 0; i < steps.length; i++) await card("step-" + (i + 1), steps[i]);
await card("cta-card", "Mulai aja dulu");

for (const u of fontUrls) {
  const r = await p.request.get(u);
  fs.writeFileSync("fonts/" + decodeURIComponent(u.split("/").pop().split("?")[0]), await r.body());
}
console.log("fonts:", [...fontUrls].map((u) => u.split("/").pop()));
await ctx.close();
await b.close();
