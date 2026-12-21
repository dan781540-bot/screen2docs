/**
 * Records a real browser session of the demo app (scripts/demo-app) using
 * CDP screencast and writes timestamped JPEG frames to an output directory.
 *
 * Usage: NODE_PATH=<node_modules> node record_demo.js <out_dir>
 * (demo app must be served on 127.0.0.1:8911)
 */
const path = require("path");
const fs = require("fs");
const chromium = require("@sparticuz/chromium").default;
const puppeteer = require("puppeteer-core");

const OUT = process.argv[2] || "/tmp/demo_frames";
const WIDTH = 1280;
const HEIGHT = 720;

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  for (const f of fs.readdirSync(OUT)) fs.unlinkSync(path.join(OUT, f));

  const execPath = await chromium.executablePath();
  const browser = await puppeteer.launch({
    executablePath: execPath,
    args: [...chromium.args, "--no-sandbox", "--force-device-scale-factor=1"],
    headless: "shell",
    defaultViewport: { width: WIDTH, height: HEIGHT },
  });

  const page = await browser.newPage();
  await page.setViewport({ width: WIDTH, height: HEIGHT });
  await page.goto("http://127.0.0.1:8911/index.html", { waitUntil: "networkidle0" });

  // ---- screencast --------------------------------------------------------
  const client = await page.createCDPSession();
  let frameIdx = 0;
  let t0 = null;
  client.on("Page.screencastFrame", async (f) => {
    try {
      await client.send("Page.screencastFrameAck", { sessionId: f.sessionId });
    } catch (e) { /* browser closed */ }
    if (t0 === null) t0 = f.metadata.timestamp;
    const ts = f.metadata.timestamp - t0;
    const name = `f_${String(frameIdx).padStart(4, "0")}_${ts.toFixed(2)}.jpg`;
    fs.writeFileSync(path.join(OUT, name), Buffer.from(f.data, "base64"));
    frameIdx++;
  });
  await client.send("Page.startScreencast", {
    format: "jpeg", quality: 80, maxWidth: WIDTH, maxHeight: HEIGHT,
  });

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const move = async (x, y, steps = 22) => { await page.mouse.move(x, y, { steps }); await sleep(130); };
  const click = async (x, y) => { await page.mouse.click(x, y); await sleep(420); };
  const type = async (selector, text) => {
    await page.focus(selector);
    for (const ch of text) { await page.keyboard.type(ch); await sleep(65 + Math.random() * 85); }
    await sleep(300);
  };

  // ---- scripted user scenario (real mouse + keyboard events) -------------
  // 0. Dashboard settles
  await sleep(1400);
  await move(700, 400);
  await move(770, 470, 14);
  await sleep(650);

  // 1. Click "New Project"
  await move(1150, 130, 30);
  await sleep(420);
  await click(1150, 130);
  await sleep(950); // modal animation

  // 2. Type the project name
  await move(640, 330, 18);
  await sleep(280);
  await type("#inp-name", "Website Redesign");

  // 3. Open the team select and pick "Engineering"
  await move(640, 415, 12);
  await sleep(240);
  await click(640, 415);
  await sleep(420);
  await move(640, 470, 6);
  await click(640, 470);
  await sleep(480);

  // 4. Click "Create project"
  await move(845, 555, 24);
  await sleep(480);
  await click(845, 555);

  // 5. Success screen + toast settles
  await sleep(1700);
  await move(700, 480, 16);
  await sleep(950);
  await sleep(850); // final hold

  // ---- stop -------------------------------------------------------------
  await client.send("Page.stopScreencast").catch(() => {});
  await sleep(250);
  await browser.close();
  console.log(`Recorded ${frameIdx} frames -> ${OUT}`);
}

main().catch((e) => { console.error(e); process.exit(1); });
