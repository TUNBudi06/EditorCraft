// Captures menikahsalafi.com for the trailer: every section after its scroll-in animation, the real logo,
// the computed brand colours/fonts, and a hero video. Skips member profiles (real people) and the news toast.
import { chromium } from "playwright";
import fs from "node:fs";
const OUT = "shots"; fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
const p = await ctx.newPage();
await p.goto("https://menikahsalafi.com", { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(1500);
// close the "Kabar terbaru" toast if present
for (const btn of await p.$$("button[aria-label*='lose' i], button:has-text('×')")) { try { await btn.click({ timeout: 500 }); } catch {} }
// slow scroll to trigger every reveal
const H = await p.evaluate(() => document.body.scrollHeight);
for (let y = 0; y < H; y += 300) { await p.evaluate((y) => scrollTo(0, y), y); await p.waitForTimeout(250); }
await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(800);
const info = await p.evaluate(() => {
  const cs = (el) => getComputedStyle(el);
  const h1 = document.querySelector("h1");
  const logo = document.querySelector("header img");
  return {
    body: { bg: cs(document.body).backgroundColor, font: cs(document.body).fontFamily, color: cs(document.body).color },
    h1: h1 && { font: cs(h1).fontFamily, weight: cs(h1).fontWeight, color: cs(h1).color, spans: [...h1.querySelectorAll("span")].map(s => [s.innerText, cs(s).color]) },
    cta: (() => { const a = [...document.querySelectorAll("a,button")].find(e => /Mulai Ta'aruf/i.test(e.innerText)); return a && { bg: cs(a).backgroundColor, color: cs(a).color, radius: cs(a).borderRadius }; })(),
    logo: logo && { src: logo.currentSrc || logo.src, w: logo.naturalWidth, h: logo.naturalHeight },
    darkSection: (() => { const s = document.querySelector("#how-it-works"); return s && cs(s).backgroundColor; })(),
  };
});
fs.writeFileSync(`${OUT}/brand.json`, JSON.stringify(info, null, 1)); console.log(JSON.stringify(info, null, 1));
const sections = await p.$$("section");
const names = ["hero", "why", "members", "steps", "cta"];
for (let i = 0; i < sections.length && i < names.length; i++) {
  if (names[i] === "members") continue;                       // real people: never in the trailer
  await sections[i].scrollIntoViewIfNeeded(); await p.waitForTimeout(1600);
  await sections[i].screenshot({ path: `${OUT}/${names[i]}.png` });
  console.log("shot", names[i]);
}
// header + logo badge
await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(600);
await (await p.$("header")).screenshot({ path: `${OUT}/header.png` });
if (info.logo?.src) { const r = await p.request.get(info.logo.src); fs.writeFileSync(`${OUT}/logo${info.logo.src.match(/\.\w+(?=$|\?)/)?.[0] || ".png"}`, await r.body()); console.log("logo saved"); }
await b.close();
