#!/usr/bin/env node
import { execFileSync, spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(CURRENT_DIR, '..');
const MEDIA_DIR = path.join(ROOT_DIR, 'wiki', 'media');
const MANIFEST_PATH = path.join(MEDIA_DIR, 'walkthroughs_manifest.json');

function loadPlaywright() {
  const candidates = [
    process.env.PLAYWRIGHT_PATH,
    path.join(ROOT_DIR, 'node_modules', 'playwright'),
    path.join(ROOT_DIR, 'package.json'),
    path.resolve(ROOT_DIR, '..', 'LatentTap', 'frontend', 'package.json'),
  ].filter(Boolean);

  for (const cand of candidates) {
    if (!fs.existsSync(cand)) continue;
    try {
      const req = createRequire(cand.endsWith('.json') ? cand : path.join(cand, 'package.json'));
      const pw = req('playwright');
      if (pw && pw.chromium) return pw;
    } catch {
      // Try next candidate
    }
  }
  const reqHere = createRequire(import.meta.url);
  return reqHere('playwright');
}

const { chromium } = loadPlaywright();

const CHROMIUM_PATH = process.env.CHROMIUM_PATH || '/usr/bin/chromium';
const VIEWPORT = { width: 1440, height: 900 };
const PORT = Number(process.env.KLENS_WIKI_PORT || 8779);
const BASE_URL = `http://127.0.0.1:${PORT}`;

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function resolveKlensBin() {
  const venvBin = path.join(ROOT_DIR, '.venv', 'bin', 'klens');
  if (fs.existsSync(venvBin)) return { cmd: venvBin, prefixArgs: [] };
  const venvPy = path.join(ROOT_DIR, '.venv', 'bin', 'python');
  if (fs.existsSync(venvPy)) return { cmd: venvPy, prefixArgs: ['-m', 'klens.cli'] };
  return { cmd: 'klens', prefixArgs: [] };
}

function startKlensServer(port) {
  const { cmd, prefixArgs } = resolveKlensBin();
  const env = {
    ...process.env,
    PYTHONPATH: path.join(ROOT_DIR, 'src'),
    NO_PROXY: '127.0.0.1,localhost',
    no_proxy: '127.0.0.1,localhost',
    OMP_NUM_THREADS: process.env.OMP_NUM_THREADS || '4',
    MKL_NUM_THREADS: process.env.MKL_NUM_THREADS || '4',
    HF_HUB_OFFLINE: process.env.HF_HUB_OFFLINE || '1',
  };
  for (const k of ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']) {
    delete env[k];
  }
  const proc = spawn(
    cmd,
    [...prefixArgs, 'serve', '--host', '127.0.0.1', '--port', String(port), '--corpus-dir', 'samples'],
    { cwd: ROOT_DIR, env, stdio: ['ignore', 'pipe', 'pipe'] }
  );
  proc.stderr.on('data', chunk => {
    const line = chunk.toString().trim();
    if (line && !line.includes('GET /api/') && !line.includes('POST /api/')) {
      console.error(`[klens:${port}] ${line}`);
    }
  });
  return proc;
}

async function waitForServer(url, timeoutMs = 60_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.ok) return await res.json();
    } catch {
      // Retry until ready
    }
    await sleep(300);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function convertWebmToMp4(webmPath, mp4Path) {
  execFileSync(
    'ffmpeg',
    [
      '-y',
      '-i',
      webmPath,
      '-c:v',
      'libx264',
      '-preset',
      'fast',
      '-crf',
      '22',
      '-pix_fmt',
      'yuv420p',
      '-movflags',
      '+faststart',
      mp4Path,
    ],
    { stdio: 'pipe' }
  );
}

function makeZoomFromFullScreenshot(fullPngPath, zoomPngPath, box, pad = 12) {
  const x = Math.max(0, Math.floor(box.x - pad));
  const y = Math.max(0, Math.floor(box.y - pad));
  const x2 = Math.min(VIEWPORT.width, Math.ceil(box.x + box.width + pad));
  const y2 = Math.min(VIEWPORT.height, Math.ceil(box.y + box.height + pad));
  const w = x2 - x;
  const h = y2 - y;
  if (w <= 8 || h <= 8) return false;
  execFileSync(
    'ffmpeg',
    [
      '-y',
      '-i',
      fullPngPath,
      '-vf',
      `crop=${w}:${h}:${x}:${y},scale=iw*2:ih*2:flags=lanczos`,
      zoomPngPath,
    ],
    { stdio: 'pipe' }
  );
  return true;
}

async function waitForPaint(page, frames = 4) {
  await page.evaluate(
    count =>
      new Promise(resolve => {
        let i = 0;
        const tick = () => {
          i += 1;
          if (i >= count) resolve();
          else requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      }),
    frames
  );
}

async function waitForIframeReady(page, selector = 'iframe.stage-iframe', timeoutMs = 25_000) {
  await page.locator(selector).first().waitFor({ state: 'visible', timeout: timeoutMs });
  const frameEl = await page.locator(selector).first().elementHandle();
  const frame = await frameEl?.contentFrame();
  if (frame) {
    await frame.waitForLoadState('domcontentloaded', { timeout: timeoutMs }).catch(() => undefined);
    await frame.waitForLoadState('networkidle', { timeout: 8_000 }).catch(() => undefined);
  }
  await waitForPaint(page, 8);
  await sleep(900);
}

async function waitForLensSvg(page, hostSelector = '#inspect-lens-svg-host', timeoutMs = 60_000) {
  await page.locator(`${hostSelector} svg`).first().waitFor({ state: 'visible', timeout: timeoutMs });
  await waitForPaint(page, 6);
  await sleep(450);
}

async function openCorpusTrace(page, tracePath, surface = 'journey') {
  const btn = page.locator(`#panel-corpus [data-open-surface="${surface}"][data-transcript-path="${tracePath}"]`).first();
  await btn.scrollIntoViewIfNeeded();
  const [resp] = await Promise.all([
    page.waitForResponse(
      r => r.url().includes('/api/v1/analyses') && r.request().method() === 'POST' && r.status() === 200,
      { timeout: 120_000 }
    ),
    btn.click(),
  ]);
  return await resp.json();
}

async function openReadyWorkbench(context) {
  const page = await context.newPage();
  const runtimeErrors = [];
  page.on('pageerror', err => runtimeErrors.push(`pageerror: ${err.message}`));
  page.on('console', msg => {
    if (msg.type() === 'error') runtimeErrors.push(`console.error: ${msg.text()} (${msg.location()?.url || ''})`);
  });
  page.on('response', res => {
    if (res.status() >= 400) {
      runtimeErrors.push(`http ${res.status()}: ${res.url()}`);
    }
  });
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.locator('#tab-corpus').waitFor({ state: 'visible', timeout: 20_000 });
  await waitForPaint(page, 5);
  await sleep(450);
  return { page, runtimeErrors };
}

async function captureStep(page, outDir, stepIndex, label, zoomTargets = []) {
  await waitForPaint(page, 5);
  await sleep(500);
  const fullName = `step-${String(stepIndex).padStart(2, '0')}.png`;
  const fullPath = path.join(outDir, fullName);
  await page.screenshot({ path: fullPath });

  const zooms = [];
  for (const z of zoomTargets) {
    const zoomName = `zoom-${String(stepIndex).padStart(2, '0')}-${z.slug}.png`;
    const zoomPath = path.join(outDir, zoomName);
    let box = z.clip ?? null;
    if (!box && z.locator) {
      box = await z.locator.boundingBox().catch(() => null);
    }
    if (box && box.width > 8 && box.height > 8) {
      const clipped = {
        x: Math.max(0, box.x),
        y: Math.max(0, box.y),
        width: Math.min(box.width, VIEWPORT.width - Math.max(0, box.x)),
        height: Math.min(box.height, VIEWPORT.height - Math.max(0, box.y)),
      };
      if (clipped.width > 12 && clipped.height > 12) {
        if (makeZoomFromFullScreenshot(fullPath, zoomPath, clipped, z.pad ?? 10)) {
          zooms.push({
            file: zoomName,
            title: z.title,
            caption: z.caption,
          });
        }
      }
    }
  }
  return {
    step: stepIndex,
    label,
    screenshot: fullName,
    zooms,
  };
}

async function runRecordedWalkthrough(browser, slug, runnerFn) {
  const outDir = path.join(MEDIA_DIR, slug);
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });

  const tmpVideoDir = path.join(outDir, '_raw_video');
  fs.mkdirSync(tmpVideoDir, { recursive: true });

  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: 1,
    recordVideo: { dir: tmpVideoDir, size: VIEWPORT },
  });

  const { page, runtimeErrors } = await openReadyWorkbench(context);
  const video = page.video();
  let result;
  try {
    result = await runnerFn(page, outDir);
    await sleep(650);
  } finally {
    await page.close();
    await context.close();
  }

  const webmPath = await video.path();
  const mp4Name = 'walkthrough.mp4';
  const mp4Path = path.join(outDir, mp4Name);
  convertWebmToMp4(webmPath, mp4Path);
  fs.rmSync(tmpVideoDir, { recursive: true, force: true });

  if (runtimeErrors.length > 0) {
    throw new Error(`Walkthrough ${slug} logged browser errors:\n  - ${runtimeErrors.join('\n  - ')}`);
  }

  const stat = fs.statSync(mp4Path);
  console.log(
    `[OK] ${slug}: ${result.steps.length} steps, ${result.steps.reduce((a, s) => a + s.zooms.length, 0)} zooms, ${(stat.size / 1024).toFixed(0)} KB MP4`
  );
  return {
    slug,
    video: mp4Name,
    videoBytes: stat.size,
    title: result.title,
    runtime: result.runtime,
    measurements: result.measurements,
    steps: result.steps,
  };
}

// =========================================================================
// Walkthrough 01: Workbench Corpus Atlas, CLI Configuration & Reference Demo
// =========================================================================
async function wt01WorkbenchConfigAndDemo(page, outDir) {
  const steps = [];

  await page.locator('.filter-btn[data-domain="Political"]').click();
  await page.locator('#corpus-search-input').fill('1992');
  await sleep(300);
  await page.locator('#wb-cli-config-plate details.wb-details > summary').click();
  await sleep(350);

  const countMeta = (await page.locator('#corpus-count-meta').textContent())?.trim() || '';
  const cliPreview = (await page.locator('#atlas-cli-preview').textContent())?.trim() || '';
  const cfgPill = (await page.locator('#wb-cfg-pill').textContent())?.trim() || '';

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Filter the Act 0 Corpus Atlas, expand CLI-First Advanced Flags, and verify live CLI parity',
      [
        {
          slug: 'cli-config-plate',
          locator: page.locator('#wb-cli-config-plate'),
          title: 'CLI-First Run Configuration & Live Command Preview',
          caption: `Shared Workbench configuration (${cfgPill}) syncing live to copyable CLI: ${cliPreview}`,
        },
        {
          slug: 'filtered-corpus-card',
          locator: page.locator('.corpus-card:not([hidden])').first(),
          title: 'Filtered Political Corpus Card (1992 Bush–Clinton–Perot)',
          caption: `Domain filter ("Political") + search ("1992") narrows corpus (${countMeta}) with 1-click Open 3D Journey, Open Folio, Pin A, and Pin B.`,
        },
      ]
    )
  );

  // Close config plate cleanly and run the 6-agent reference demo
  await page.locator('#btn-toggle-cfg').click();
  await sleep(250);
  const [demoResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/demo') && r.status() === 200, { timeout: 60_000 }),
    page.locator('#btn-run-demo').click(),
  ]);
  const demoJson = await demoResp.json();
  await waitForIframeReady(page);
  await sleep(600);

  const trayText = (await page.locator('#wb-run-tray-list').textContent())?.trim().replace(/\s+/g, ' ') || '';
  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Click ▶ Run Demo to verify environment, launch 3D Journey inline, and populate Session Run Tray',
      [
        {
          slug: 'session-run-tray',
          locator: page.locator('#wb-run-tray'),
          title: 'Persistent Session Run Tray Telemetry Chip',
          caption: `Live 6-agent reference demo chip (${trayText}) with 1-click Pin A / Pin B and Compare A ↔ B.`,
        },
        {
          slug: 'demo-3d-stage',
          clip: { x: 40, y: 210, width: 1360, height: 640 },
          title: '3D Journey Map — 6-Agent Reference Consensus Debate',
          caption: `Embedded 3D Journey potential wells rendered at Archival Cotton Daylight for ${demoJson.title}.`,
        },
      ]
    )
  );

  // Switch to Dusk Folio theme and expand Instrumentation & Visual Justification
  await page.locator('#atlas-theme-btn').click();
  await waitForIframeReady(page);
  await page.locator('#inspect-rationale-summary').click();
  await sleep(450);

  const rationaleSummary = (await page.locator('#inspect-rationale-summary').textContent())?.trim() || '';
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Toggle Dusk Folio theme and open the Instrumentation & Visual Justification drawer',
      [
        {
          slug: 'dusk-justification-drawer',
          locator: page.locator('#inspect-rationale-box'),
          title: 'Dusk Folio · Instrumentation & Visual Justification Drawer',
          caption: `${rationaleSummary} — exposes Mathematical Invariant, Why This Representation, Visual Channels, Blind Spots, Author Check, and clickable paper jumps.`,
        },
      ]
    )
  );

  const m = demoJson.metrics || {};
  return {
    title: 'Act 0 Corpus Atlas, CLI-First Run Configuration, Dusk Theme & 6-Agent Demo',
    runtime: 'klens ui (hybrid/minilm · adaptive)',
    measurements: {
      corpus_filter_result: countMeta,
      config_pill: cfgPill,
      demo_title: demoJson.title || 'Reference Demo',
      demo_lambda_2: m.lambda_2,
      demo_t_cert: m.t_cert,
      demo_k_star: m.k_star,
      demo_encoder: m.encoder_mode || 'hybrid',
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 02: 3D Journey, 2D Folio Broadsheet, Observatory & Exports
// =========================================================================
async function wt02JourneyFolioAndExports(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const tracePath = 'samples/debate_bush_clinton_perot_1992_full.json';
  await page.locator('#corpus-search-input').fill('1992');
  await sleep(250);

  const runJson = await openCorpusTrace(page, tracePath, 'journey');
  await waitForIframeReady(page);
  await sleep(900);

  const m = runJson.metrics || {};
  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Open 1992 Bush–Clinton–Perot (Full Verbatim) inline on the 3D Journey Map',
      [
        {
          slug: 'journey-toolbar-tray',
          locator: page.locator('#panel-inspect .stage-toolbar'),
          title: 'Inspect Stage Surface Switcher & Run Telemetry',
          caption: `Active run: ${runJson.title} (|λ₂|=${Number(m.lambda_2).toFixed(3)}, T_cert=${m.t_cert}r, K*=${Number(m.k_star).toFixed(2)}).`,
        },
        {
          slug: 'journey-3d-wells',
          clip: { x: 40, y: 240, width: 1360, height: 610 },
          title: '3D Journey Boltzmann Topological Potential Wells',
          caption: 'Causal Procrustes-locked 3D potential relief with plasmodial bridge/oppose veins and interactive timeline playback.',
        },
      ]
    )
  );

  // Switch to 2D Folio
  await page.locator('[data-inspect-surface="folio"]').click();
  await waitForIframeReady(page);
  await sleep(700);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Switch inline to 2D Folio Broadsheet & Round Tomograph for quote-grounded auditing',
      [
        {
          slug: 'folio-broadsheet-top',
          clip: { x: 40, y: 235, width: 1360, height: 620 },
          title: '2D Folio Archival Cotton Broadsheet & Orrery',
          caption: 'Pairs Voice Glyphs, Orrery, and quote-grounded Round Tomograph directly with verbatim 1992 debate utterances.',
        },
      ]
    )
  );

  // Switch to Legacy Observatory and open Exports popover
  await page.locator('[data-inspect-surface="workbench"]').click();
  await waitForIframeReady(page);
  await page.locator('[popovertarget="wb-exports-popover"]').click();
  await sleep(400);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect Furnas 3D+2D Observatory and open the Exports popover (HTML, SVG/PNG/PDF, CSV, Z.npz, MP4)',
      [
        {
          slug: 'exports-popover',
          locator: page.locator('#wb-exports-popover'),
          title: 'Top-Layer Exports Popover (Zero-CDN HTML, 27 Plates, Bundles & MP4)',
          caption: 'Exposes 1-click downloads for standalone Journey/Folio/Observatory HTML, Conformal CSV, .klens.json, .Z.npz, SVG/PNG/PDF plates, and MP4.',
        },
      ]
    )
  );

  return {
    title: '3D Journey Potential Wells, 2D Folio Broadsheet, Furnas Observatory & Artifact Exports',
    runtime: 'hybrid/minilm · samples/debate_bush_clinton_perot_1992_full.json',
    measurements: {
      transcript: tracePath,
      speakers: runJson.speakers_count,
      rounds: runJson.rounds_count,
      lambda_2: m.lambda_2,
      t_cert: m.t_cert,
      k_star: m.k_star,
      spread_final: m.spread_final,
      regime: m.regime,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 03: Geometric Triad, Phantom Center & Procedural Chair Split
// =========================================================================
async function wt03TriadAndProceduralChairs(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  // Step 1: Targeted adversary negotiation -> Lens Plate: triad
  const advPath = 'samples/real_llm_negotiation_targeted_adv.json';
  const advJson = await openCorpusTrace(page, advPath, 'journey');
  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('triad');
  await waitForLensSvg(page);
  await page.locator('#inspect-rationale-summary').click();
  await sleep(350);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Inspect Lens Plate (27) → triad on Targeted-Adversary Negotiation (Substantive Orthogonal ✦)',
      [
        {
          slug: 'triad-justification',
          locator: page.locator('#inspect-rationale-box'),
          title: 'Triad Mathematical Invariant & Credit Boundary Drawer',
          caption: 'Separates 0° Aligned, 90° Substantive Orthogonal (✦) vs. Procedural Chair (✧), 180° Contrarian (▲), and Radial Outlier (◆).',
        },
        {
          slug: 'triad-adv-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Triad Polar Astrolabe — Environmental League Saboteur Isolated',
          caption: 'Unsupervised MAD-Z & local multi-cluster residual cleanly isolate adversarial Environmental League without Phantom-Center distortion.',
        },
      ]
    )
  );

  // Step 2: Collapse rationale and switch to leverage lens
  await page.locator('#inspect-rationale-summary').click();
  await sleep(200);
  await page.locator('#inspect-lens-select').selectOption('leverage');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Switch to leverage lens to inspect LOO Keystone Quadrants (Δ|λ₂| × ΔK*) and framing transfer L_ij',
      [
        {
          slug: 'leverage-quadrant-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Spectral Leverage & LOO Keystone Quadrant Plate',
          caption: 'Distinguishes Principled Holdouts and Keystone Stabilizers from Redundant Echoes alongside directed lexical lead-lag L_ij.',
        },
      ]
    )
  );

  // Step 3: FDA Aducanumab AdCom -> triad showing Procedural Chair (✧) vs substantive contrarians
  await page.locator('#tab-corpus').click();
  await sleep(250);
  const fdaPath = 'samples/fda_aducanumab_adcom.json';
  const fdaJson = await openCorpusTrace(page, fdaPath, 'journey');
  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('triad');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Contrast with FDA Aducanumab AdCom on triad: Procedural Chair (✧) vs. Substantive Contrarian (▲)',
      [
        {
          slug: 'triad-fda-chair-split',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'FDA AdCom Triad — Procedural Chair Split via procedural_score',
          caption: 'Separates neutral Acting DFO Dr. LaToya Bonner (Procedural Chair ✧) from substantive clinical dissenters on 17-speaker panel.',
        },
      ]
    )
  );

  return {
    title: 'Geometric Triad Disagreement Spectrum, Procedural Chair Split & Spectral Leverage',
    runtime: 'hybrid/minilm · Targeted-Adversary LLM Negotiation + FDA Aducanumab AdCom',
    measurements: {
      adv_lambda_2: advJson.metrics?.lambda_2,
      adv_k_star: advJson.metrics?.k_star,
      adv_t_cert: advJson.metrics?.t_cert,
      fda_speakers: fdaJson.speakers_count,
      fda_lambda_2: fdaJson.metrics?.lambda_2,
      fda_k_star: fdaJson.metrics?.k_star,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 04: Conformal Koopman Certificates, Multi-Mode Spectrum & Rigor
// =========================================================================
async function wt04ConformalSpectrumAndRigor(page, outDir) {
  const steps = [];

  // Configure Split CP calibration_dir = samples (using fast tfidf across all 31 corpus traces)
  await page.locator('#cfg-encoder').selectOption('tfidf');
  await page.locator('#wb-cli-config-plate details.wb-details > summary').click();
  await page.locator('#cfg-calibration-dir').fill('samples');
  await sleep(300);
  const splitCli = (await page.locator('#atlas-cli-preview').textContent())?.trim() || '';
  const pillSplit = (await page.locator('#wb-cfg-pill').textContent())?.trim() || '';

  const tracePath = 'samples/debate_bush_clinton_perot_1992_full.json';
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const runJson = await openCorpusTrace(page, tracePath, 'journey');

  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('conformal');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Enable Split CP (--calibration-dir samples) and audit Conformal Koopman Certificates (conformal)',
      [
        {
          slug: 'conformal-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Conformal Koopman Plate — Theorem 1, Corollary 1 & §IV-4 κ(W) Sweep',
          caption: `Split CP calibrated (${pillSplit}): simultaneous deadline curve T_CK(ε) (T_CK=${runJson.metrics?.t_ck ?? 'uncertified'}), q_{1-δ}, and RFF width conditioning guard.`,
        },
      ]
    )
  );

  await page.locator('#inspect-lens-select').selectOption('spectrum');
  await waitForLensSvg(page);
  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Inspect Multi-Mode Spectral Waterfall (spectrum): |λ₂..λ₅|, Period Radar & Henrici Non-Normality',
      [
        {
          slug: 'spectrum-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Multi-Mode Spectrum & Non-Normal Transient Overshoot',
          caption: 'Tracks secondary modes |λ₃..λ₅|, oscillatory complex periods, and exact operator norm ‖K_sub^k‖₂ vs. dashed |λ₂|^k.',
        },
      ]
    )
  );

  await page.locator('#inspect-lens-select').selectOption('rigor');
  await waitForLensSvg(page);
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect Spectral Rigor (rigor): Causal 1-Step Walk-Forward Skill & Exact d-Dim Alignment Shift',
      [
        {
          slug: 'rigor-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Spectral Rigor — Walk-Forward OOS Skill & Full-D ΔS_ij',
          caption: 'Pairs causal walk-forward prediction error vs. persistence (WF Fit Conf) with zero-PCA-distortion pairwise shifts ΔS_ij.',
        },
      ]
    )
  );

  return {
    title: 'Split Conformal Koopman Certification (2610.28285), Multi-Mode Spectrum & Walk-Forward Rigor',
    runtime: 'tfidf + Split CP (--calibration-dir samples, 31 calibration traces)',
    measurements: {
      config_pill: pillSplit,
      cli_preview: splitCli,
      lambda_2: runJson.metrics?.lambda_2,
      t_cert: runJson.metrics?.t_cert,
      t_ck: runJson.metrics?.t_ck,
      k_star: runJson.metrics?.k_star,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 05: Deliberation Integrity, Belief Engine NLI, Channels & Geometry
// =========================================================================
async function wt05IntegrityChannelsAndGeometry(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const tracePath = 'samples/real_llm_debate_bitcoin.json';
  const runJson = await openCorpusTrace(page, tracePath, 'journey');

  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('integrity');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Audit Evidence Saturation, Hao 4-Way Flips & Belief Engine (u, a) under Hybrid NLI (integrity)',
      [
        {
          slug: 'integrity-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Deliberation Integrity — DISSENT ECP, 4-Way Move Taxonomy & NLI Belief Engine',
          caption: 'Displays NLI Stance Source badge, Evidence Collapse Point (ECP), 37% self-flip baseline guard, and low-R² ghost markers.',
        },
      ]
    )
  );

  await page.locator('#inspect-lens-select').selectOption('channels');
  await waitForLensSvg(page);
  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Inspect Effective Reasoning Channels K*(t) & Causal NNLS Perspective Survival (channels)',
      [
        {
          slug: 'channels-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'K-Channels — Effective Diversity K*, Utilization K*/N & Perspective Survival',
          caption: `Tracks non-redundant channel count K*=${Number(runJson.metrics?.k_star).toFixed(2)} and which perspectives survive into final consensus.`,
        },
      ]
    )
  );

  await page.locator('#inspect-lens-select').selectOption('geometry');
  await waitForLensSvg(page);
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect 15 Layer-2 Geometric Primitives, Adaptive Null Z-Scores & Room Topology (geometry)',
      [
        {
          slug: 'geometry-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Extended Layer-2 Geometry — 15 Primitives, Null Z & Room Topology',
          caption: 'Shows speech-gated Anchor, Orbiter, Bridge (hatched n/a when undefined), Reframer Grassmannian angle, and room Polytope/Shear/Limit Cycle.',
        },
      ]
    )
  );

  return {
    title: 'Deliberation Integrity (DISSENT + Belief Engine NLI), Effective Channels K* & 15-Primitive Geometry',
    runtime: 'hybrid/minilm (ONNX MiniLM + DeBERTa-v3-xsmall NLI) · samples/real_llm_debate_bitcoin.json',
    measurements: {
      transcript: tracePath,
      lambda_2: runJson.metrics?.lambda_2,
      t_cert: runJson.metrics?.t_cert,
      k_star: runJson.metrics?.k_star,
      false_consensus_risk: runJson.metrics?.false_consensus_risk,
      regime: runJson.metrics?.regime,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 06: Counterfactual Steering Simulator (Z.npz) & Config Re-Run
// =========================================================================
async function wt06CounterfactualSteeringAndRerun(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const tracePath = 'samples/debate_bush_clinton_perot_1992.json';
  const baseJson = await openCorpusTrace(page, tracePath, 'journey');
  await waitForIframeReady(page);

  // Expand Counterfactual Steering Simulator
  await page.locator('#panel-inspect details.wb-details-box:has(#btn-run-shortcut) > summary').click();
  await sleep(300);
  await page.locator('#shortcut-alpha-slider').evaluate(el => {
    el.value = '0.50';
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await page.locator('#shortcut-round-slider').evaluate(el => {
    el.value = '2';
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  const [simResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/shortcut') && r.status() === 200, { timeout: 60_000 }),
    page.locator('#btn-run-shortcut').click(),
  ]);
  const simJson = await simResp.json();
  await sleep(450);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Run live Counterfactual Steering Simulator (α = 0.50, onset R2) on read-only Z.npz',
      [
        {
          slug: 'shortcut-simulator-result',
          locator: page.locator('#panel-inspect details.wb-details-box:has(#btn-run-shortcut)'),
          title: 'Live Counterfactual Steering Diff on Read-Only Z.npz',
          caption: `Computed in ${Number(simJson.elapsed_ms).toFixed(1)} ms: |λ₂| ${Number(simJson.base_lambda_2).toFixed(3)} → ${Number(simJson.short_lambda_2).toFixed(3)}, T_cert ${simJson.base_t_cert}r → ${simJson.short_t_cert}r, Terminal Norm −${Number(simJson.terminal_reduction_pct).toFixed(1)}%.`,
        },
      ]
    )
  );

  // Re-run with TF-IDF config and verify auto-pinning A/B in Session Run Tray
  await page.locator('#btn-toggle-cfg').click();
  await page.locator('#cfg-encoder').selectOption('tfidf');
  await page.locator('#cfg-threshold').selectOption('fixed');
  await sleep(250);
  const [rerunResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/rerun') && r.status() === 200, { timeout: 60_000 }),
    page.locator('#btn-inspect-rerun').click(),
  ]);
  const rerunJson = await rerunResp.json();
  await page.locator('#btn-toggle-cfg').click();
  await waitForIframeReady(page);
  await sleep(400);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Click Re-Run w/ Config (tfidf + fixed) to clone run and auto-pin Run A vs. Run B in Session Tray',
      [
        {
          slug: 'rerun-pinned-tray',
          locator: page.locator('#wb-run-tray'),
          title: 'Session Run Tray After Re-Run w/ Config (Auto-Pinned A & B)',
          caption: `Previous hybrid/minilm run pinned as A (|λ₂|=${Number(baseJson.metrics?.lambda_2).toFixed(3)}), new tfidf/fixed run pinned as B (|λ₂|=${Number(rerunJson.metrics?.lambda_2).toFixed(3)}).`,
        },
      ]
    )
  );

  // Close shortcut drawer and inspect narrative lens plate
  await page.locator('#panel-inspect details.wb-details-box:has(#btn-run-shortcut) > summary').click();
  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('narrative');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect Deliberation Narrative & NNLS Conic Synthesis Plate (narrative)',
      [
        {
          slug: 'narrative-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Deliberation Narrative — Framing Anchors, Co-opted Conceders & NNLS Conic sin(θ)',
          caption: 'Quantifies asymmetric framing pull and catalyst bridge turns alongside NNLS conclusion weights and sin(θ) non-overlap.',
        },
      ]
    )
  );

  return {
    title: 'Counterfactual Steering Simulator (Read-Only Z.npz), Re-Run w/ Config & Narrative Synthesis',
    runtime: 'hybrid/minilm → tfidf/fixed · samples/debate_bush_clinton_perot_1992.json',
    measurements: {
      blend_alpha: simJson.blend_alpha,
      shortcut_round: simJson.shortcut_round,
      base_lambda_2: simJson.base_lambda_2,
      steered_lambda_2: simJson.short_lambda_2,
      base_t_cert: simJson.base_t_cert,
      steered_t_cert: simJson.short_t_cert,
      terminal_reduction_pct: simJson.terminal_reduction_pct,
      shortcut_elapsed_ms: simJson.elapsed_ms,
      rerun_tfidf_lambda_2: rerunJson.metrics?.lambda_2,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 07: Comparative A/B Workbench, Synced Visual Diff & Session Matrix
// =========================================================================
async function wt07ComparativeAbAndMatrix(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await page.locator('#tab-compare').click();
  await sleep(300);

  // Switch encoder to tfidf first for crisp, fast comparative demos? Actually hybrid/minilm is fast (~1s warm) and richer!
  await page.locator('#compare-trace-a').selectOption('samples/debate_bush_clinton_perot_1992.json');
  await page.locator('#compare-trace-b').selectOption('samples/debate_kennedy_nixon_1960.json');
  await page.locator('#compare-label-a').fill('1992 Bush-Clinton-Perot');
  await page.locator('#compare-label-b').fill('1960 Kennedy-Nixon');

  const [cmpResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/compare') && r.status() === 200, { timeout: 90_000 }),
    page.locator('#btn-run-compare').click(),
  ]);
  const cmpJson = await cmpResp.json();
  await page.locator('#cmp-svg-a svg').first().waitFor({ state: 'visible', timeout: 25_000 });
  await page.locator('#cmp-svg-b svg').first().waitFor({ state: 'visible', timeout: 25_000 });
  await page.locator('[data-overlay-metric="lambda_2"]').click();
  await sleep(400);

  // Scroll compare result box into clear view
  await page.locator('#compare-result-box').scrollIntoViewIfNeeded();
  await sleep(350);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Compare Two Corpus Traces (1992 vs. 1960) with Delta KPIs, Epistemic Guards & Aligned |λ₂(t)| Overlay',
      [
        {
          slug: 'compare-kpi-verdict',
          locator: page.locator('#compare-result-box .cmp-kpi-grid'),
          title: 'Comparative Delta KPI Strip (K*_delta, |λ₂|, T_cert, T_CK, RMS Spread, FCR)',
          caption: `Verdict: ${cmpJson.comparison?.verdict || '—'} · ΔK*_delta=${Number(cmpJson.comparison?.delta_k_delta_terminal ?? 0).toFixed(3)}, Δ|λ₂|=${Number(cmpJson.metric_deltas?.delta?.lambda_2 ?? 0).toFixed(3)}.`,
        },
        {
          slug: 'compare-overlay-svg',
          locator: page.locator('#compare-overlay-host'),
          title: 'Aligned Trajectory Overlay SVG — |λ₂(t)| (Run A vs. Run B)',
          caption: 'Overlays round-by-round spectral stability across both deliberations with synchronized vertical round cursor.',
        },
      ]
    )
  );

  // Step 2: Synced Visual Diff with lens justification expanded and scrubbed to Round 3
  await page.locator('#compare-visual-diff-section').scrollIntoViewIfNeeded();
  await page.locator('#cmp-lens-select').selectOption('paths');
  await page.locator('#cmp-svg-a svg').first().waitFor({ state: 'visible', timeout: 20_000 });
  await page.locator('#btn-cmp-prev').click();
  await page.locator('#cmp-svg-a svg').first().waitFor({ state: 'visible', timeout: 20_000 });
  await page.locator('#cmp-lens-rationale-host details summary').click();
  await sleep(450);

  const roundLbl = (await page.locator('#cmp-round-label').textContent())?.trim() || '';
  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Scrub Synced 27-Lens Visual Diff (paths) in lockstep with Side-by-Side Lens Justification drawer',
      [
        {
          slug: 'synced-visual-diff',
          locator: page.locator('#compare-visual-diff-section'),
          title: `Synced Dual-Run SVG Visual Diff (${roundLbl} · paths)`,
          caption: 'Advances Run A and Run B plates synchronously with inline mathematical justification and 1-click Dual 3D Journey / Dual 2D Folio toggle.',
        },
      ]
    )
  );

  // Step 3: Run Same Trace · Two Configs (hybrid/minilm vs tfidf) and inspect sorted Multi-Run Session Matrix
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.locator('#compare-mode').selectOption('same_trace');
  await page.locator('#compare-same-trace').selectOption('samples/debate_bush_clinton_perot_1992.json');
  await page.locator('#compare-label-a').fill('');
  await page.locator('#compare-label-b').fill('');
  const [sweepResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/compare') && r.status() === 200, { timeout: 90_000 }),
    page.locator('#btn-run-compare').click(),
  ]);
  const sweepJson = await sweepResp.json();
  await page.locator('#cmp-svg-a svg').first().waitFor({ state: 'visible', timeout: 25_000 });

  await page.locator('#wb-matrix-tbody').scrollIntoViewIfNeeded();
  await page.locator('[data-matrix-sort="lambda_2"]').click();
  await sleep(400);

  const matrixRowsCount = await page.locator('#wb-matrix-tbody tr').count();
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Run Same Trace · Two Configs sweep (hybrid/minilm vs. tfidf) and sort the Multi-Run Session Matrix',
      [
        {
          slug: 'multi-run-matrix',
          locator: page.locator('#panel-compare .wb-table-wrap').last(),
          title: `Sortable Multi-Run Session Matrix (${matrixRowsCount} runs, sorted by |λ₂|)`,
          caption: 'Aggregates every analyzed and compared run in the session with sort controls, Pin A/B buttons, and 1-click Matrix CSV export.',
        },
      ]
    )
  );

  return {
    title: 'Comparative A/B Workbench, Same-Trace Config Sweeps, Synced 27-Lens Diff & Session Matrix',
    runtime: 'hybrid/minilm + tfidf · 1992 vs. 1960 & Same-Trace Config Sweep',
    measurements: {
      ab_verdict: cmpJson.comparison?.verdict,
      ab_delta_k_delta: cmpJson.comparison?.delta_k_delta_terminal,
      ab_delta_lambda_2: cmpJson.metric_deltas?.delta?.lambda_2,
      synced_round_label: roundLbl,
      config_sweep_verdict: sweepJson.comparison?.verdict,
      matrix_rows: matrixRowsCount,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 08: Multi-Backbone Calibration (C4 Plate) & Epistemic Bedrock (C1-C5)
// =========================================================================
async function wt08CalibrationAndEpistemicBedrock(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await page.locator('#tab-calibrate').click();
  await sleep(250);

  // Select minilm + bge-base (uncheck tfidf) with max_traces=3 for fast offline cross-backbone calibration
  await page.locator('input[data-cal-bb][value="tfidf"]').uncheck();
  await page.locator('input[data-cal-bb][value="minilm"]').check();
  await page.locator('input[data-cal-bb][value="bge-base"]').check();
  await page.locator('#cal-max-traces').fill('3');
  await page.locator('#panel-calibrate details.wb-details > summary').click();
  await sleep(200);

  const [calResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/calibrate') && r.status() === 200, { timeout: 120_000 }),
    page.locator('#btn-run-calibrate').click(),
  ]);
  const calJson = await calResp.json();
  await page.locator('#cal-c4-plate-host svg').first().waitFor({ state: 'visible', timeout: 25_000 });
  await page.locator('#calibrate-result-box').scrollIntoViewIfNeeded();
  await sleep(450);

  const rep = calJson.report || {};
  const crossKeys = Object.keys(rep.cross_backbone_dense || {});
  const crossSummary = crossKeys.length ? rep.cross_backbone_dense[crossKeys[0]] : {};

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Run Multi-Backbone Calibration (minilm + bge-base) and inspect inline Plate C4',
      [
        {
          slug: 'calibration-summary-tables',
          locator: page.locator('#calibrate-result-box .telemetry-strip'),
          title: 'Multi-Backbone Calibration Telemetry & Cross-Backbone Agreement',
          caption: `Loaded ${rep.inventory?.loaded ?? 0} traces in ${rep.elapsed_s ?? 0}s (int8 cached ONNX); ${crossKeys[0] || 'pair'} pass=${crossSummary.pass_count_13 ?? '—'}/13, ρ=${crossSummary.mean_rho_13 ?? '—'}, T1=${crossSummary.tier1_dense_pass_4 ?? '—'}/4.`,
        },
        {
          slug: 'calibration-c4-plate',
          locator: page.locator('#cal-c4-plate-host'),
          title: 'Plate C4 · Encoder Trade-Offs & Calibration Diagnostics (Inline SVG)',
          caption: 'Pairs cross-backbone invariance tiers with adaptive vs. fixed calibration posture and exportable C4 SVG / JSON report.',
        },
      ]
    )
  );

  // Step 2: Inspect C1 applicability & C2 placebos on SCOTUS Bruen
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.locator('#tab-corpus').click();
  await openCorpusTrace(page, 'samples/scotus_bruen_oral_argument.json', 'journey');
  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('applicability');
  await waitForLensSvg(page);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Inspect Epistemic Bedrock Plate C1 (applicability) enforcing 3-way hatched n/a conservation',
      [
        {
          slug: 'bedrock-c1-applicability',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Plate C1 · Stability Tiers & 3-Way Applicability Conservation',
          caption: 'Enforces computed_active + not_applicable + sparse_zero == M so structurally undefined descriptors render hatched n/a instead of 0.00.',
        },
      ]
    )
  );

  // Step 3: Inspect C2 placebos (LOTO origin-stratified rows & Cohesion/Directionality plane)
  await page.locator('#inspect-lens-select').selectOption('placebos');
  await waitForLensSvg(page);
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect Epistemic Bedrock Plate C2 (placebos): Origin-Stratified Echoes & Two-Axis Phase Plane',
      [
        {
          slug: 'bedrock-c2-placebos',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Plate C2 · LOTO Causal Echo & Placebo Phase Plane',
          caption: 'Exposes Simpson’s Paradox in pooled lag-echoes and separates reversible topic Cohesion from directional peer uptake.',
        },
      ]
    )
  );

  return {
    title: 'Multi-Backbone Calibration (minilm + bge-base), Inline Plate C4 & Epistemic Bedrock (C1–C2)',
    runtime: 'klens calibrate (minilm, bge-base · cached ONNX) + SCOTUS Bruen Bedrock Plates',
    measurements: {
      traces_loaded: rep.inventory?.loaded,
      calibration_elapsed_s: rep.elapsed_s,
      cross_pair: crossKeys[0] || 'minilm_vs_bge-base',
      cross_pass_13: crossSummary.pass_count_13,
      cross_mean_rho_13: crossSummary.mean_rho_13,
      cross_tier1_4: crossSummary.tier1_dense_pass_4,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 09: 14-Paper Author Validation Receipts & Monographs
// =========================================================================
async function wt09ReplicationsAndMonographs(page, outDir) {
  const steps = [];
  await page.locator('#cfg-encoder').selectOption('tfidf');
  await page.locator('#btn-toggle-cfg').click();
  await page.locator('#tab-replicate').click();
  await sleep(350);

  // Step 1: Validate single paper receipt (2610.28285 Dey & Marchetti)
  const card2610 = page.locator('article[data-paper-id="2610.28285"]');
  await card2610.scrollIntoViewIfNeeded();
  const [singleResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/replicate/2610.28285') && r.status() === 200, { timeout: 90_000 }),
    page.locator('[data-replicate-paper="2610.28285"]').click(),
  ]);
  const rec2610 = await singleResp.json();
  await page.locator('[id="receipt-2610.28285"] .receipt-audit').waitFor({ state: 'visible', timeout: 20_000 });
  await page.locator('[id="receipt-2610.28285"]').scrollIntoViewIfNeeded();
  await sleep(400);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Validate Receipt for Dey & Marchetti (2610.28285) — SHA-256 provenance, Observed vs. Expected & Guards',
      [
        {
          slug: 'receipt-2610-audit',
          locator: page.locator('[id="receipt-2610.28285"]'),
          title: 'Live Author Validation Receipt (2610.28285 · Dey & Marchetti)',
          caption: `${rec2610.passed ? 'PASS' : 'FAIL'} (${(rec2610.checks || []).filter(c => c.passed).length}/${(rec2610.checks || []).length} checks) · SHA-256 ${String(rec2610.dataset_sha256 || '').slice(0, 19)}… · live Epistemic Guards & downloadable .replication.json.`,
        },
      ]
    )
  );

  // Step 2: Replicate All (14) for full deterministic 14/14 check
  await page.evaluate(() => window.scrollTo(0, 0));
  await sleep(200);

  const [allResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/replicate/all') && r.status() === 200, { timeout: 120_000 }),
    page.locator('#btn-replicate-all').click(),
  ]);
  const allJson = await allResp.json();
  await page.locator('#replicate-all-status .receipt-inline').waitFor({ state: 'visible', timeout: 20_000 });
  await sleep(450);

  const results = Array.isArray(allJson.results)
    ? allJson.results
    : Object.values(allJson.papers || {});
  const passedCount = Number.isFinite(Number(allJson.passed_count))
    ? Number(allJson.passed_count)
    : results.filter(r => r && r.passed).length;
  const totalPapers = Number.isFinite(Number(allJson.total_papers))
    ? Number(allJson.total_papers)
    : results.length;

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Run Replicate All (14) to verify the complete 14-paper suite & download manifest JSON',
      [
        {
          slug: 'replicate-all-banner',
          locator: page.locator('#replicate-all-status'),
          title: `14-Paper Replication Suite Summary (${passedCount}/${totalPapers} Passed)`,
          caption: 'Executes all 14 primary paper evaluators against canonical datasets, hydrates all 14 receipt cards inline, and unlocks Download Manifest JSON.',
        },
        {
          slug: 'lineage-rail',
          locator: page.locator('.lineage-rail'),
          title: '4 Classical Foundational Lineages Rail',
          caption: 'Anchors all 14 contemporary papers in Koopman/EDMD/RFF, Sociophysics, Representational Congruence, and Furnas Fisheye Views.',
        },
      ]
    )
  );

  // Step 3: Jump straight from receipt to Evidence Ledger Plate (replication_evidence) with rationale open
  await page.locator('[id="receipt-2610.28285"] [data-receipt-lens="replication_evidence"]').click();
  await waitForLensSvg(page);
  await sleep(450);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Click Evidence Ledger Plate from the passing receipt to inspect Plate R1 & Credit Boundary inline',
      [
        {
          slug: 'replication-evidence-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Plate R1 · Replication Evidence & Credit Boundary Ledger',
          caption: 'Separates Source Paper Scope from KLens Original Extensions alongside PASS / PARTIAL / FAIL empirical cohort verdicts.',
        },
      ]
    )
  );

  return {
    title: 'Author Validation Receipts (2610.28285), Full 14-Paper Suite & Plate R1 Evidence Ledger',
    runtime: '05 · Replicate & Lineage · 14 Primary Papers + 4 Classical Lineages',
    measurements: {
      paper_2610_passed: rec2610.passed,
      paper_2610_checks: `${(rec2610.checks || []).filter(c => c.passed).length}/${(rec2610.checks || []).length}`,
      paper_2610_sha256: String(rec2610.dataset_sha256 || '').slice(0, 19),
      suite_passed: `${passedCount}/${totalPapers}`,
      total_papers: totalPapers,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 10: 4-Track Narrative Diarizer & Live <60ms WebSocket Stream
// =========================================================================
async function wt10DiarizerAndLiveStream(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  // Step 1: 4-Track Book/Narrative Diarizer in 01 · Corpus & Ingest
  await page.locator('#panel-corpus > .wb-panel-body > details.wb-details-box > summary').click();
  await sleep(250);
  const rawNarrative = [
    'The observatory dome hummed as rain hammered the copper roof.',
    '"We must calibrate the conformal prefactor before certifying any deadline," said Elena.',
    '"A fixed cutoff works fine on small transcripts," Marcus replied, tapping the ledger.',
    '"No, silent carry-forward ghosts distort raw velocity if we ignore spoken masks," Sofia interjected.',
    'A sudden power surge dimmed the console screens across the chamber.',
    '"That surge just proved why causal streaming must stay strictly forward-only," Elena insisted.',
    '"Fine, let us lock Procrustes sign alignment and audit the null floor," Marcus conceded.',
    '"Agreed—split conformal bounds plus speech-gated anchors give us an honest verdict," Sofia concluded.',
  ].join('\n');

  await page.locator('#atlas-upload-title').fill('Observatory Calibration Council');
  await page.locator('#atlas-upload-text').fill(rawNarrative);
  const [ingestResp] = await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/ingest') && r.status() === 200, { timeout: 60_000 }),
    page.locator('#btn-upload-diarize').click(),
  ]);
  const ingestJson = await ingestResp.json();
  await sleep(400);

  const uploadStatusText = (await page.locator('#atlas-upload-status').textContent())?.trim() || '';
  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Diarize raw narrative prose into a 4-track KLens JSON transcript via klens ingest',
      [
        {
          slug: 'diarizer-output',
          locator: page.locator('#panel-corpus > .wb-panel-body > details.wb-details-box'),
          title: '4-Track Narrative Diarizer Output (rules backend)',
          caption: `${uploadStatusText} — separates setting, character, event, and narrator tracks cleanly with Download JSON & Inspect 3D Journey.`,
        },
      ]
    )
  );

  // Step 2: Live WebSocket StreamDelta Console (06 · Live Stream) — diverse turns across tracks
  await page.locator('#tab-stream').click();
  await sleep(250);
  await page.locator('#stream-title').fill('Live Causal Council Stream');
  await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/streams') && r.request().method() === 'POST' && r.ok(), { timeout: 30_000 }),
    page.locator('#btn-start-stream').click(),
  ]);
  await page.waitForFunction(() => {
    const el = document.getElementById('ws-console-status');
    return el && el.textContent && el.textContent.includes('Connected to');
  }, { timeout: 10_000 });

  const initialTurns = [
    { speaker: 'Narrator', track: 'setting_anchor', text: 'Council chamber convened around energy grid transition targets.' },
    { speaker: 'Alice', track: 'character', text: 'Solar storage paired with grid-forming inverters stabilizes evening peak demand.' },
    { speaker: 'Bob', track: 'character', text: 'Nuclear baseload guarantees dispatchable winter resilience without battery mining constraints.' },
    { speaker: 'Carol', track: 'character', text: 'Regional transmission interconnects cut curtailment costs across both wind and hydro basins.' },
    { speaker: 'GridAlert', track: 'event_shock', text: 'Breaking telemetry: regional heatwave spikes reserve margin requirements by 18 percent.' },
    { speaker: 'Alice', track: 'character', text: 'Demand-response tariffs and distributed microgrids shave emergency peak loads within minutes.' },
  ];

  for (const t of initialTurns) {
    await page.locator('#stream-speaker').fill(t.speaker);
    await page.locator('#stream-track').selectOption(t.track);
    await page.locator('#stream-text').fill(t.text);
    await page.locator('#btn-push-turn').click();
    await sleep(180);
  }
  await page.locator('#ws-telemetry-strip .telemetry-pill').first().waitFor({ state: 'visible', timeout: 10_000 });
  await sleep(400);

  const pillsStep2 = await page.locator('#ws-telemetry-strip .telemetry-pill').allTextContents();
  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Connect live WebSocket StreamDelta console and stream multi-track turns at <60ms latency',
      [
        {
          slug: 'ws-live-telemetry',
          locator: page.locator('#panel-stream .console-panel').nth(1),
          title: 'Live StreamDelta Telemetry Strip & Multi-Track Turn Feed',
          caption: `Real-time causal pills (${pillsStep2.join(' · ')}) across character, setting_anchor, and event_shock tracks.`,
        },
      ]
    )
  );

  // Step 3: Push echoing low-novelty turns to trigger live proactive DISSENT Intervention Card
  const echoTurns = [
    { speaker: 'Bob', track: 'character', text: 'Solar storage paired with grid-forming inverters stabilizes evening peak demand.' },
    { speaker: 'Carol', track: 'character', text: 'Solar storage paired with grid-forming inverters stabilizes evening peak demand.' },
    { speaker: 'Alice', track: 'character', text: 'Solar storage paired with grid-forming inverters stabilizes evening peak demand.' },
  ];
  for (const t of echoTurns) {
    await page.locator('#stream-speaker').fill(t.speaker);
    await page.locator('#stream-track').selectOption(t.track);
    await page.locator('#stream-text').fill(t.text);
    await page.locator('#btn-push-turn').click();
    await sleep(220);
  }
  await page.locator('#ws-intervention-list .intervention-card').first().waitFor({ state: 'visible', timeout: 10_000 });
  await sleep(400);

  const pillsStep3 = await page.locator('#ws-telemetry-strip .telemetry-pill').allTextContents();
  const cardTexts = await page.locator('#ws-intervention-list .intervention-card').allTextContents();
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Stream echoing turns to trigger live proactive DISSENT Evidence Saturation Intervention Card',
      [
        {
          slug: 'ws-dissent-intervention',
          locator: page.locator('#panel-stream .console-panel').nth(1),
          title: 'Proactive DISSENT Intervention Card (2612.03780) Fired Live Over WebSocket',
          caption: `${pillsStep3.join(' · ')} — live intervention surfaced immediately upon rolling novelty collapse.`,
        },
      ]
    )
  );

  return {
    title: '4-Track Narrative Diarizer (klens ingest) & Live <60ms WebSocket StreamDelta Console',
    runtime: 'POST /api/v1/ingest + WS /api/v1/streams/{id}',
    measurements: {
      diarized_turns: ingestJson.turn_count,
      diarized_speakers: (ingestJson.speakers || []).length,
      diarizer_backend: ingestJson.backend,
      ws_telemetry_step2: pillsStep2.join(' | '),
      ws_telemetry_step3: pillsStep3.join(' | '),
      intervention_cards_fired: cardTexts.length,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 11: Interactive 3D Journey Playback + Basins, Flow & 3D Manifold Lenses
// =========================================================================
async function wt11BasinsFlowAnd3DManifoldLenses(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const tracePath = 'samples/debate_bush_clinton_perot_1992_full.json';
  const runJson = await openCorpusTrace(page, tracePath, 'journey');
  await waitForIframeReady(page);
  await sleep(600);

  // Scroll outer page so the full 3D Journey iframe (including bottom playback bar) is inside viewport
  await page.locator('#inspect-stage-host').scrollIntoViewIfNeeded();
  await page.evaluate(() => window.scrollBy(0, 140));
  await sleep(300);

  // Interact directly inside the embedded 3D Journey iframe: open Scale panel, toggle Linear -> Log, play rounds
  const jFrame = page.frameLocator('#inspect-stage-host iframe.stage-iframe');
  await jFrame.locator('#journey-scale-btn').click();
  await sleep(350);
  await jFrame.locator('[data-jscale="linear"]').click();
  await sleep(500);
  await jFrame.locator('[data-jscale="log"]').click();
  await sleep(350);
  await jFrame.locator('#journey-play-btn').dispatchEvent('click');
  await sleep(1600);
  await jFrame.locator('#journey-play-btn').dispatchEvent('click');
  await sleep(400);

  const scaleLabel = (await jFrame.locator('#journey-scale-btn').textContent())?.trim() || 'Scale: Log';
  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Animate 3D Journey playback and inspect Boltzmann vs. Linear potential well scaling live',
      [
        {
          slug: 'journey-scale-playback',
          locator: page.locator('#inspect-stage-host'),
          title: 'Interactive 3D Journey — Live Playback & Boltzmann Scaling Panel',
          caption: `${scaleLabel} active with causal playback stepping across 10 rounds of the 1992 Bush–Clinton–Perot debate.`,
        },
      ]
    )
  );

  // Step 2: Switch to Lens Plate (27) and inspect basins & flow
  await page.locator('[data-inspect-surface="lens"]').click();
  await page.locator('#inspect-lens-select').selectOption('basins');
  await waitForLensSvg(page);
  await sleep(450);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Inspect Koopman Phase-Portrait & Basin Streamlines (basins) and Alluvial Faction Flow (flow)',
      [
        {
          slug: 'basins-phase-portrait',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Koopman Dynamical Phase-Portrait & Basin Streamlines (basins)',
          caption: 'Vector streamlines, attractor basins, and saddle boundaries learned from the EDMD Koopman operator.',
        },
      ]
    )
  );

  // Live cycle through flow, footprints, fields, envelopes, ribbons in video
  for (const style of ['flow', 'footprints', 'fields', 'envelopes', 'ribbons']) {
    await page.locator('#inspect-lens-select').selectOption(style);
    await waitForLensSvg(page);
    await sleep(650);
  }
  await page.locator('#inspect-lens-select').selectOption('flow');
  await waitForLensSvg(page);
  await sleep(400);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Cycle through Alluvial Faction-Flow (flow), Footprints, 3D Concept Fields, Envelopes & Ribbons',
      [
        {
          slug: 'flow-alluvial-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Alluvial Faction-Flow & Wedge Terms (flow)',
          caption: 'Tracks Hungarian-matched coalition streams, speaker migrations across rounds, and distinguishing wedge vocabulary.',
        },
      ]
    )
  );

  return {
    title: 'Interactive 3D Journey Playback + Dynamical Basins, Alluvial Flow & 3D Manifold Lenses',
    runtime: 'hybrid/minilm · 3D Journey + Lens Plate (basins, flow, footprints, fields, envelopes, ribbons)',
    measurements: {
      transcript: tracePath,
      scale_control: scaleLabel,
      lenses_recorded: 'basins, flow, footprints, fields, envelopes, ribbons',
      lambda_2: runJson.metrics?.lambda_2,
      k_star: runJson.metrics?.k_star,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 12: 2D Folio Quote Tomograph + Telemetry, Diagnostic, C3 Congruence & C5 Provenance
// =========================================================================
async function wt12TelemetryCongruenceAndProvenance(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  const tracePath = 'samples/debate_bush_clinton_perot_1992_full.json';
  const runJson = await openCorpusTrace(page, tracePath, 'folio');
  await waitForIframeReady(page);
  await sleep(600);

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Inspect full 2D Folio Broadsheet, Orrery constellation and Round Tomograph quote grounding',
      [
        {
          slug: 'folio-broadsheet-live',
          locator: page.locator('#inspect-stage-host'),
          title: '2D Folio Broadsheet — Orrery, Voice Glyphs & Round Tomograph',
          caption: 'Pairs unoccluded 2D positional Orrery with synchronized round-by-round quote grounding and spectral telemetry.',
        },
      ]
    )
  );

  await page.locator('[data-inspect-surface="lens"]').click();
  for (const style of ['evolution', 'telemetry', 'diagnostic']) {
    await page.locator('#inspect-lens-select').selectOption(style);
    await waitForLensSvg(page);
    await sleep(650);
  }

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Cycle operational telemetry plates: evolution, spectral telemetry unit-disk & diagnostic synthesis',
      [
        {
          slug: 'diagnostic-operational-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Operational Diagnostic & Semantic Synthesis Plate (diagnostic)',
          caption: 'Consolidates consensus regime verdict, semantic synthesis summary, and key dynamical inflection markers.',
        },
      ]
    )
  );

  await page.locator('#inspect-lens-select').selectOption('congruence');
  await waitForLensSvg(page);
  await sleep(750);
  await page.locator('#inspect-lens-select').selectOption('provenance');
  await waitForLensSvg(page);
  await sleep(500);

  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Inspect Epistemic Bedrock Plates C3 (congruence) and C5 (provenance · 14-Paper Canon)',
      [
        {
          slug: 'provenance-c5-plate',
          locator: page.locator('#inspect-lens-svg-host'),
          title: 'Plate C5 · Research Provenance & 14-Paper Canon Bedrock (provenance)',
          caption: 'Audits bundle schema provenance, applicable papers from the 14-paper canon, and deterministic credit boundaries.',
        },
      ]
    )
  );

  return {
    title: '2D Folio Quote Tomograph + Operational Telemetry, Diagnostic, Plate C3 & Plate C5',
    runtime: 'hybrid/minilm · 2D Folio + Lens Plate (evolution, telemetry, diagnostic, congruence, provenance)',
    measurements: {
      transcript: tracePath,
      lenses_recorded: 'evolution, telemetry, diagnostic, congruence (C3), provenance (C5)',
      lambda_2: runJson.metrics?.lambda_2,
      t_cert: runJson.metrics?.t_cert,
      k_star: runJson.metrics?.k_star,
    },
    steps,
  };
}

// =========================================================================
// Walkthrough 13: Live Archival Monographs (Origin + 2610.28285) & Dual 3D/2D Compare
// =========================================================================
async function wt13MonographsAndDualSurfaceCompare(page, outDir) {
  const steps = [];
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);

  // Step 1: Open full-viewport KLens Origin & Research Evolution Monograph live
  await page.goto(`${BASE_URL}/api/v1/monograph/origin?encoder=tfidf&backbone=minilm`, {
    waitUntil: 'domcontentloaded',
    timeout: 60_000,
  });
  await page.waitForSelector('svg', { timeout: 30_000 });
  await sleep(700);
  const originTitle = (await page.locator('h1').first().textContent())?.trim() || 'KLens Origin Monograph';
  const originSvgs = await page.locator('svg').count();

  steps.push(
    await captureStep(
      page,
      outDir,
      1,
      'Inspect live Surface B Archival Origin Monograph (/api/v1/monograph/origin)',
      [
        {
          slug: 'origin-monograph-header',
          locator: page.locator('header, .monograph-hero, main').first(),
          title: 'KLens Origin & Research Evolution Monograph — Live Surface B Document',
          caption: `${originTitle} rendered live with ${originSvgs} embedded archival SVG figures.`,
        },
      ]
    )
  );

  // Scroll down inside the Origin Monograph to show live multi-beat plates in video
  await page.evaluate(() => window.scrollBy(0, 750));
  await sleep(700);
  await page.evaluate(() => window.scrollBy(0, 750));
  await sleep(700);

  // Step 2: Return to Workbench, open Paper Monograph (2610.28285) with --with-receipt inline
  await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 30_000 });
  await page.waitForSelector('#tab-replicate', { timeout: 20_000 });
  await page.locator('#btn-toggle-cfg').click();
  await sleep(200);
  await page.locator('#tab-replicate').click();
  await sleep(250);
  await page.locator('#panel-replicate details.wb-details-box > summary').click();
  await sleep(200);
  await page.locator('#rep-with-receipt').check();
  await sleep(200);

  const card2610 = page.locator('article[data-paper-id="2610.28285"]');
  await card2610.scrollIntoViewIfNeeded();
  await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/analyses') && r.request().method() === 'POST' && r.ok(), { timeout: 60_000 }),
    card2610.locator('[data-paper-monograph="2610.28285"]').click(),
  ]);
  await waitForIframeReady(page);
  await sleep(900);

  steps.push(
    await captureStep(
      page,
      outDir,
      2,
      'Open Paper Monograph for 2610.28285 with --with-receipt checked inside 02 · Inspect & Playback',
      [
        {
          slug: 'paper-2610-monograph-inline',
          locator: page.locator('#inspect-stage-host'),
          title: 'Paper Monograph (2610.28285) with Embedded Live SHA-256 Receipt',
          caption: 'Weaves live computed conformal plates, Theorem 1 / Corollary 1 scope, and verified receipt inside Surface B.',
        },
      ]
    )
  );

  // Step 3: Tab 03 Compare -> Dual 3D Journey & Dual 2D Folio live side-by-side diff
  await page.locator('#tab-compare').click();
  await sleep(250);
  await page.locator('#compare-trace-a').selectOption('samples/debate_bush_clinton_perot_1992.json');
  await page.locator('#compare-trace-b').selectOption('samples/debate_kennedy_nixon_1960.json');
  await page.locator('#compare-label-a').fill('1992 Bush-Clinton-Perot');
  await page.locator('#compare-label-b').fill('1960 Kennedy-Nixon');
  await Promise.all([
    page.waitForResponse(r => r.url().includes('/api/v1/compare') && r.ok(), { timeout: 60_000 }),
    page.locator('#btn-run-compare').click(),
  ]);
  await page.locator('#compare-visual-diff-section').waitFor({ state: 'visible', timeout: 15_000 });
  await page.locator('#compare-visual-diff-section').scrollIntoViewIfNeeded();
  await sleep(300);

  await page.locator('[data-cmp-view="journey"]').click();
  await sleep(1600);
  await page.locator('[data-cmp-view="folio"]').click();
  await sleep(1200);
  await page.locator('[data-cmp-view="journey"]').click();
  await sleep(1200);

  const dualIframes = await page.locator('#compare-dual-host iframe').count();
  steps.push(
    await captureStep(
      page,
      outDir,
      3,
      'Switch 03 · Compare Synced Visual Diff to live Dual 3D Journey & Dual 2D Folio surfaces',
      [
        {
          slug: 'dual-3d-journey-compare',
          locator: page.locator('#compare-visual-diff-section'),
          title: 'Dual 3D Journey Side-by-Side WebGL Diff (1992 vs. 1960)',
          caption: `${dualIframes} synchronized interactive 3D Journey WebGL viewports comparing multi-party 1992 vs. bilateral 1960 basins.`,
        },
      ]
    )
  );

  return {
    title: 'Live Archival Monographs (Origin + 2610.28285 Receipt) & Dual 3D/2D Surface Compare',
    runtime: 'Surface B Monographs (/api/v1/monograph/origin, --with-receipt) + Dual 3D Journey / 2D Folio Compare',
    measurements: {
      origin_title: originTitle,
      origin_embedded_svgs: originSvgs,
      paper_monograph: '2610.28285 (--with-receipt)',
      dual_surface_iframes: dualIframes,
    },
    steps,
  };
}

const WALKTHROUGHS = [
  ['01-workbench-corpus-config-and-demo', wt01WorkbenchConfigAndDemo],
  ['02-3d-journey-and-2d-folio-surfaces', wt02JourneyFolioAndExports],
  ['03-triad-dissent-and-procedural-chairs', wt03TriadAndProceduralChairs],
  ['04-conformal-certification-and-spectral-rigor', wt04ConformalSpectrumAndRigor],
  ['05-integrity-belief-engine-and-nli-stance', wt05IntegrityChannelsAndGeometry],
  ['06-counterfactual-steering-and-rerun', wt06CounterfactualSteeringAndRerun],
  ['07-comparative-ab-and-multi-run-matrix', wt07ComparativeAbAndMatrix],
  ['08-calibration-and-epistemic-bedrock', wt08CalibrationAndEpistemicBedrock],
  ['09-14-paper-replications-and-monographs', wt09ReplicationsAndMonographs],
  ['10-diarizer-and-live-websocket-stream', wt10DiarizerAndLiveStream],
  ['11-dynamical-basins-flow-and-3d-manifold-lenses', wt11BasinsFlowAnd3DManifoldLenses],
  ['12-spectral-telemetry-congruence-and-provenance-lenses', wt12TelemetryCongruenceAndProvenance],
  ['13-archival-monographs-and-dual-surface-compare', wt13MonographsAndDualSurfaceCompare],
];

async function main() {
  const onlyIdx = process.argv.indexOf('--only');
  const onlyPrefix = onlyIdx >= 0 ? process.argv[onlyIdx + 1] : null;
  const fromIdx = process.argv.indexOf('--from');
  const fromPrefix = fromIdx >= 0 ? process.argv[fromIdx + 1] : null;
  let selected = WALKTHROUGHS;
  if (onlyPrefix) {
    const prefixes = onlyPrefix.split(',').map(s => s.trim()).filter(Boolean);
    selected = WALKTHROUGHS.filter(([slug]) => prefixes.some(p => slug.startsWith(p) || slug.includes(p)));
  } else if (fromPrefix) {
    const startAt = WALKTHROUGHS.findIndex(([slug]) => slug.startsWith(fromPrefix) || slug.includes(fromPrefix));
    selected = startAt >= 0 ? WALKTHROUGHS.slice(startAt) : [];
  }

  if (!selected.length) {
    throw new Error(`No walkthrough matched --only ${onlyPrefix}`);
  }

  fs.mkdirSync(MEDIA_DIR, { recursive: true });
  const serverProc = startKlensServer(PORT);
  let browser = null;

  try {
    const health = await waitForServer(`${BASE_URL}/api/v1/health`);
    console.log(`[server] KLens v${health.version} ready at ${BASE_URL} (${health.styles_count} styles, ${health.papers_count} papers)`);

    browser = await chromium.launch({
      executablePath: CHROMIUM_PATH,
      args: [
        '--no-sandbox',
        '--disable-gpu-sandbox',
        '--use-gl=angle',
        '--use-angle=swiftshader',
        '--enable-unsafe-swiftshader',
      ],
    });

    const bySlug = new Map();
    if (fs.existsSync(MANIFEST_PATH)) {
      try {
        const prev = JSON.parse(fs.readFileSync(MANIFEST_PATH, 'utf8'));
        for (const item of prev.walkthroughs || []) bySlug.set(item.slug, item);
      } catch {
        // Ignore corrupt previous manifest
      }
    }

    const writeManifest = () => {
      const ordered = WALKTHROUGHS.map(([slug]) => bySlug.get(slug)).filter(Boolean);
      const manifest = {
        generatedAt: new Date().toISOString(),
        viewport: VIEWPORT,
        klensVersion: health.version,
        stylesCount: health.styles_count,
        papersCount: health.papers_count,
        walkthroughs: ordered,
      };
      fs.writeFileSync(MANIFEST_PATH, JSON.stringify(manifest, null, 2) + '\n', 'utf8');
      return ordered.length;
    };

    for (const [slug, fn] of selected) {
      console.log(`\n>>> Recording ${slug} ...`);
      const entry = await runRecordedWalkthrough(browser, slug, fn);
      bySlug.set(entry.slug, entry);
      writeManifest();
    }

    const totalSaved = writeManifest();
    console.log(`\nWrote manifest: ${MANIFEST_PATH} (${totalSaved} walkthroughs)`);
  } finally {
    if (browser) await browser.close().catch(() => undefined);
    serverProc.kill('SIGTERM');
    await new Promise(resolve => serverProc.once('exit', resolve));
  }
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
