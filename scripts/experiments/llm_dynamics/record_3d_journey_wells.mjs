#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(CURRENT_DIR, '..', '..', '..');
const OUT_DIR = path.join(ROOT_DIR, 'out', 'experiments', 'llm_dynamics');
const DEST_ROOT = path.join(OUT_DIR, 'basins_wells');

function loadPlaywright() {
  const candidates = [
    process.env.PLAYWRIGHT_PATH,
    path.join(ROOT_DIR, 'node_modules', 'playwright'),
    path.resolve(ROOT_DIR, '..', 'LatentTap', 'frontend', 'package.json'),
  ].filter(Boolean);
  for (const cand of candidates) {
    if (!fs.existsSync(cand)) continue;
    try {
      const req = createRequire(cand.endsWith('.json') ? cand : path.join(cand, 'package.json'));
      const pw = req('playwright');
      if (pw && pw.chromium) return pw;
    } catch {}
  }
  throw new Error('Playwright not found');
}

const { chromium } = loadPlaywright();
const CHROMIUM_PATH = process.env.CHROMIUM_PATH || '/usr/bin/chromium';
const VIEWPORT = { width: 1280, height: 720 };
const sleep = ms => new Promise(r => setTimeout(r, ms));

const TARGETS = [
  ['frontier_3x_opus', 'frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 12],
  ['frontier_3x_grok47', 'frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 12],
  ['frontier_3x_dspro', 'frontier__frontier__3x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 12],
  ['frontier_mix3', 'frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 12],
  ['fast_3x_grok43', 'phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 15],
  ['fast_3x_gemini', 'phase1__fast__3x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 15],
  ['fast_5x_gemini', 'phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 15],
  ['fast_8x_claude', 'phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1', 15],
  ['fast_mix3_space', 'phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1', 15],
];

async function recordRun(browser, shortName, runId, rounds) {
  const htmlPath = path.join(OUT_DIR, 'walkthroughs', runId, `${runId}_journey.html`);
  if (!fs.existsSync(htmlPath)) {
    console.error(`Missing journey HTML: ${htmlPath}`);
    return null;
  }
  const runDir = path.join(DEST_ROOT, shortName);
  const res = await recordSingleHtml(browser, htmlPath, runDir, shortName, rounds);
  const sz = fs.statSync(res.mp4Path).size;
  console.log(`[3D Journey] ${shortName} -> ${res.mp4Path} (${sz} bytes)`);
  return { shortName, runId, ...res, sizeBytes: sz };
}

function buildSideBySide(leftMp4, rightMp4, outMp4) {
  if (!fs.existsSync(leftMp4) || !fs.existsSync(rightMp4)) return null;
  execFileSync('ffmpeg', [
    '-y', '-hide_banner', '-loglevel', 'error',
    '-i', leftMp4,
    '-i', rightMp4,
    '-filter_complex',
    '[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#FBF9F5[l];' +
    '[1:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#FBF9F5[r];' +
    '[l][r]hstack=inputs=2[v]',
    '-map', '[v]',
    '-c:v', 'libx264',
    '-preset', 'fast',
    '-crf', '21',
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart',
    outMp4,
  ]);
  const sz = fs.statSync(outMp4).size;
  console.log(`[3D Compare Reel] ${path.basename(outMp4)} (${sz} bytes)`);
  return { outMp4, sizeBytes: sz };
}

async function recordSingleHtml(browser, htmlPath, runDir, shortName, rounds) {
  if (!fs.existsSync(htmlPath)) {
    throw new Error(`Missing journey HTML: ${htmlPath}`);
  }
  fs.mkdirSync(runDir, { recursive: true });
  const tmpVidDir = path.join(runDir, '_tmp_vid');
  fs.mkdirSync(tmpVidDir, { recursive: true });

  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: 1,
    recordVideo: { dir: tmpVidDir, size: VIEWPORT },
  });
  const page = await context.newPage();
  await page.goto(`file://${htmlPath}`, { waitUntil: 'load', timeout: 30000 });
  await page.waitForSelector('#journey-scrubber', { timeout: 20000 });
  await sleep(1200);

  const wellsBtn = page.locator('[data-jterrain="wells"]');
  if (await wellsBtn.count()) await wellsBtn.click().catch(() => {});

  await page.evaluate(() => {
    const s = document.querySelector('#journey-depth-slider');
    if (s) {
      s.value = '1.35';
      s.dispatchEvent(new Event('input', { bubbles: true }));
    }
  });
  await sleep(400);

  const daylightPng = path.join(runDir, `${shortName}_journey_daylight.png`);
  await page.screenshot({ path: daylightPng });
  const zoomPng = path.join(runDir, `${shortName}_journey_zoom_wells.png`);
  execFileSync('ffmpeg', [
    '-y', '-hide_banner', '-loglevel', 'error',
    '-i', daylightPng,
    '-vf', 'crop=760:440:260:120,scale=1520:880:flags=lanczos',
    zoomPng,
  ]);

  const themeBtn = page.locator('#journey-theme-btn');
  if (await themeBtn.count()) {
    await themeBtn.click();
    await sleep(500);
    await page.screenshot({ path: path.join(runDir, `${shortName}_journey_dusk.png`) });
    await themeBtn.click();
    await sleep(400);
  }

  const maxVal = Math.max(1, rounds - 1);
  const steps = rounds * 6;
  for (let i = 0; i <= steps; i += 1) {
    const v = ((i / steps) * maxVal).toFixed(2);
    await page.evaluate(val => {
      const sc = document.querySelector('#journey-scrubber');
      if (sc) {
        sc.value = String(val);
        sc.dispatchEvent(new Event('input', { bubbles: true }));
      }
    }, v);
    await sleep(110);
  }
  await sleep(1400);

  const video = page.video();
  await context.close();
  const webmPath = await video.path();
  const mp4Path = path.join(runDir, `${shortName}_journey_wells.mp4`);

  execFileSync('ffmpeg', [
    '-y', '-hide_banner', '-loglevel', 'error',
    '-ss', '2.6',
    '-i', webmPath,
    '-c:v', 'libx264',
    '-preset', 'fast',
    '-crf', '21',
    '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart',
    mp4Path,
  ]);
  fs.rmSync(tmpVidDir, { recursive: true, force: true });
  return { daylightPng, zoomPng, duskPng: path.join(runDir, `${shortName}_journey_dusk.png`), mp4Path };
}

async function main() {
  const args = process.argv.slice(2);
  const browser = await chromium.launch({
    executablePath: CHROMIUM_PATH,
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-webgl',
      '--ignore-gpu-blocklist',
    ],
  });

  if (args[0] === '--single' && args.length >= 5) {
    try {
      const res = await recordSingleHtml(browser, args[1], args[2], args[3], Number(args[4]) || 12);
      console.log(JSON.stringify(res));
    } finally {
      await browser.close();
    }
    return;
  }

  fs.mkdirSync(DEST_ROOT, { recursive: true });
  const results = {};
  try {
    for (const [shortName, runId, rounds] of TARGETS) {
      results[shortName] = await recordRun(browser, shortName, runId, rounds);
    }
  } finally {
    await browser.close();
  }

  const cmpDir = path.join(OUT_DIR, 'comparisons');
  fs.mkdirSync(cmpDir, { recursive: true });
  const reels = [
    buildSideBySide(
      results.fast_3x_gemini?.mp4Path,
      results.fast_5x_gemini?.mp4Path,
      path.join(cmpDir, 'journey_compare_3x_vs_5x_gemini.mp4')
    ),
    buildSideBySide(
      results.fast_3x_grok43?.mp4Path,
      results.frontier_3x_grok47?.mp4Path,
      path.join(cmpDir, 'journey_compare_grok43_vs_grok47.mp4')
    ),
    buildSideBySide(
      results.frontier_3x_opus?.mp4Path,
      results.frontier_mix3?.mp4Path,
      path.join(cmpDir, 'journey_compare_opus_vs_mix3_frontier.mp4')
    ),
  ].filter(Boolean);

  fs.writeFileSync(
    path.join(DEST_ROOT, 'journey_manifest.json'),
    JSON.stringify({ runs: results, reels }, null, 2)
  );
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
