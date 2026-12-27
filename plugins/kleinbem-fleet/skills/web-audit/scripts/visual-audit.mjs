#!/usr/bin/env node
// Zero-dependency headless Chromium visual & WCAG AA accessibility auditor
// using Chrome DevTools Protocol (CDP) over Node's built-in WebSocket/fetch.
//
// Checks rendered DOM across routes and dark/light themes for:
//   - WCAG 2.1 AA contrast ratios (4.5:1 normal, 3.0:1 large text) with
//     alpha-composited ancestor background blending
//   - Heading hierarchy skips (e.g. h2 -> h4), missing/duplicate <h1>
//   - Missing <title> or <html lang>
//   - Horizontal overflow (scrollWidth > innerWidth)
//   - Pinned <dialog open> modals (left/top stuck at 0,0)
//   - Orphaned form inputs and nameless buttons/links
//   - Console errors and uncaught runtime exceptions
//
// Usage:
//   visual-audit.mjs --url <http://127.0.0.1:PORT> [--routes /,/about]
//                    [--themes dark,light] [--viewport 1440x900]
//                    [--wait 500] [--out <screenshot-dir>] [--json]
//   visual-audit.mjs --self-test
//
// Exit codes:
//   0  No accessibility or rendering issues found
//   1  One or more issues found
//   2  Usage or browser launch error

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';

function usage() {
  console.log(`Usage: visual-audit.mjs --url <http://127.0.0.1:PORT> [options]

Options:
  --url <url>          Base URL to audit (required unless --self-test)
  --routes <list>      Comma-separated route paths (default: /)
  --themes <list>      Comma-separated themes: dark,light (default: dark,light)
  --viewport <WxH>     Viewport size (default: 1440x900)
  --wait <ms>          Settle delay after navigation/theme switch (default: 500)
  --out <dir>          Save PNG screenshots to <dir>
  --chrome <path>      Explicit Chromium binary path (or CHROME_BIN env)
  --json               Output full JSON report
  --self-test          Run built-in color/contrast/CLI self-tests and exit
  -h, --help           Show this help`);
}

export function parseColor(str) {
  if (!str || typeof str !== 'string') return null;
  const m = str.match(/rgba?\(([^)]+)\)/);
  if (!m) return null;
  const parts = m[1].replace('/', ' ').trim().split(/[\s,]+/).map(Number);
  if (parts.length < 3 || parts.some(Number.isNaN)) return null;
  return { r: parts[0], g: parts[1], b: parts[2], a: parts[3] ?? 1 };
}

export function blendColor(fg, bg) {
  const a = fg.a;
  return {
    r: Math.round(fg.r * a + bg.r * (1 - a)),
    g: Math.round(fg.g * a + bg.g * (1 - a)),
    b: Math.round(fg.b * a + bg.b * (1 - a)),
    a: 1,
  };
}

export function relativeLuminance(c) {
  const [r, g, b] = [c.r, c.g, c.b].map((v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(c1, c2) {
  const l1 = relativeLuminance(c1);
  const l2 = relativeLuminance(c2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

export function parseArgs(argv) {
  const opts = {
    url: '',
    routes: ['/'],
    themes: ['dark', 'light'],
    width: 1440,
    height: 900,
    waitMs: 500,
    outDir: '',
    chromeBin: process.env.CHROME_BIN || '',
    json: false,
    selfTest: false,
    help: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${arg}`);
      i += 1;
      return argv[i];
    };
    if (arg === '--url') {
      opts.url = next().replace(/\/+$/, '');
    } else if (arg === '--routes') {
      opts.routes = next()
        .split(',')
        .map((r) => r.trim())
        .filter(Boolean)
        .map((r) => (r.startsWith('/') ? r : `/${r}`));
    } else if (arg === '--themes') {
      opts.themes = next()
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean);
      for (const t of opts.themes) {
        if (t !== 'dark' && t !== 'light') {
          throw new Error(`Invalid theme ${t} (expected dark or light)`);
        }
      }
    } else if (arg === '--viewport') {
      const vp = next();
      const m = vp.match(/^(\d+)x(\d+)$/);
      if (!m) throw new Error(`Invalid --viewport ${vp} (expected WxH)`);
      opts.width = Number(m[1]);
      opts.height = Number(m[2]);
    } else if (arg === '--wait') {
      const val = Number(next());
      if (!Number.isInteger(val) || val < 0) {
        throw new Error(`Invalid --wait value`);
      }
      opts.waitMs = val;
    } else if (arg === '--out') {
      opts.outDir = next();
    } else if (arg === '--chrome') {
      opts.chromeBin = next();
    } else if (arg === '--json') {
      opts.json = true;
    } else if (arg === '--self-test') {
      opts.selfTest = true;
    } else if (arg === '-h' || arg === '--help') {
      opts.help = true;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return opts;
}

function runSelfTest() {
  const black = parseColor('rgb(0, 0, 0)');
  const white = parseColor('rgb(255, 255, 255)');
  if (!black || !white) throw new Error('parseColor failed on rgb');
  const bw = contrastRatio(black, white);
  if (Math.abs(bw - 21) > 0.01) throw new Error(`Expected 21:1, got ${bw}`);

  const semi = parseColor('rgba(0, 0, 0, 0.5)');
  const blended = blendColor(semi, white);
  if (blended.r !== 128 || blended.g !== 128 || blended.b !== 128) {
    throw new Error(`Unexpected alpha blend: ${JSON.stringify(blended)}`);
  }
  const slash = parseColor('rgb(10 20 30 / 0.5)');
  if (!slash || slash.r !== 10 || slash.a !== 0.5) {
    throw new Error(`CSS Color 4 syntax failed: ${JSON.stringify(slash)}`);
  }

  const parsed = parseArgs([
    '--url',
    'http://127.0.0.1:4173/',
    '--routes',
    '/,about',
    '--themes',
    'light',
    '--viewport',
    '1280x720',
  ]);
  if (
    parsed.url !== 'http://127.0.0.1:4173' ||
    parsed.routes.join(',') !== '/,/about' ||
    parsed.width !== 1280 ||
    parsed.height !== 720
  ) {
    throw new Error(`Unexpected parsed args: ${JSON.stringify(parsed)}`);
  }
  console.log('visual-audit self-test: OK');
}

function findChromium(explicit) {
  if (explicit) {
    if (fs.existsSync(explicit)) return explicit;
    throw new Error(`Chromium binary not found at ${explicit}`);
  }
  const candidates = [
    '/run/current-system/sw/bin/chromium',
    'chromium',
    'chromium-browser',
    'google-chrome-stable',
    'google-chrome',
  ];
  for (const bin of candidates) {
    if (bin.startsWith('/')) {
      if (fs.existsSync(bin)) return bin;
      continue;
    }
    const probe = spawnSync('which', [bin], { encoding: 'utf8' });
    if (probe.status === 0 && probe.stdout.trim()) return probe.stdout.trim();
  }
  throw new Error('No Chromium/Chrome binary found (set --chrome or CHROME_BIN)');
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.events = [];
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve);
      this.ws.addEventListener('error', reject);
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      } else if (msg.method) {
        this.events.push(msg);
      }
    });
  }
  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() {
    this.ws.close();
  }
}

const AUDIT_EXPRESSION = `(() => {
  function parseColor(str) {
    const m = str && str.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const parts = m[1].replace('/', ' ').trim().split(/[\\s,]+/).map(Number);
    if (parts.length < 3 || parts.some(Number.isNaN)) return null;
    return { r: parts[0], g: parts[1], b: parts[2], a: parts[3] ?? 1 };
  }
  function blend(fg, bg) {
    const a = fg.a;
    return {
      r: Math.round(fg.r * a + bg.r * (1 - a)),
      g: Math.round(fg.g * a + bg.g * (1 - a)),
      b: Math.round(fg.b * a + bg.b * (1 - a)),
      a: 1,
    };
  }
  function lum(c) {
    const [r, g, b] = [c.r, c.g, c.b].map(v => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  function ratio(c1, c2) {
    const l1 = lum(c1), l2 = lum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }
  function effectiveBg(el) {
    const stack = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const c = parseColor(getComputedStyle(cur).backgroundColor);
      if (c && c.a > 0) stack.unshift(c);
      cur = cur.parentElement;
    }
    const defaultBg = getComputedStyle(document.documentElement).colorScheme.includes('dark')
      ? { r: 18, g: 18, b: 18, a: 1 }
      : { r: 255, g: 255, b: 255, a: 1 };
    let acc = defaultBg;
    for (const c of stack) acc = blend(c, acc);
    return acc;
  }
  function isVisible(el) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0;
  }
  function sel(el) {
    const cls = typeof el.className === 'string'
      ? el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2).join('.')
      : '';
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (cls ? '.' + cls : '');
  }

  const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')]
    .filter(isVisible)
    .map(h => ({ tag: h.tagName, level: Number(h.tagName[1]), text: h.textContent.trim().slice(0, 50) }));
  const headingSkips = [];
  for (let i = 1; i < headings.length; i++) {
    if (headings[i].level > headings[i - 1].level + 1) {
      headingSkips.push({ from: headings[i - 1], to: headings[i] });
    }
  }
  const h1Count = headings.filter(h => h.level === 1).length;

  const orphanedInputs = [...document.querySelectorAll('input,textarea,select')]
    .filter(isVisible)
    .filter(el => {
      if (el.type === 'hidden') return false;
      const hasLabel = (el.labels && el.labels.length > 0)
        || el.getAttribute('aria-label')
        || el.getAttribute('aria-labelledby')
        || el.closest('label');
      return !hasLabel;
    })
    .map(el => ({ sel: sel(el), type: el.type || el.tagName }));

  const namelessControls = [...document.querySelectorAll('button,a,[role="button"]')]
    .filter(isVisible)
    .filter(el => {
      const txt = (el.textContent || '').trim();
      const aria = (el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
      return !txt && !aria;
    })
    .map(el => sel(el));

  const pinnedDialogs = [...document.querySelectorAll('dialog[open]')]
    .filter(isVisible)
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.left <= 2 && r.top <= 2 && r.width < window.innerWidth * 0.9;
    })
    .map(el => sel(el));

  const lowContrast = [];
  const seen = new Set();
  for (const el of document.querySelectorAll('*')) {
    if (!isVisible(el)) continue;
    const directText = [...el.childNodes]
      .filter(n => n.nodeType === 3)
      .map(n => n.textContent.trim())
      .join('');
    if (!directText) continue;
    const cs = getComputedStyle(el);
    const fgRaw = parseColor(cs.color);
    if (!fgRaw) continue;
    const bg = effectiveBg(el);
    const fg = fgRaw.a < 1 ? blend(fgRaw, bg) : fgRaw;
    const cr = ratio(fg, bg);
    const fs = parseFloat(cs.fontSize);
    const fw = parseInt(cs.fontWeight, 10) || 400;
    const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const min = isLarge ? 3.0 : 4.5;
    if (cr < min) {
      const key = sel(el) + '|' + directText.slice(0, 20);
      if (!seen.has(key)) {
        seen.add(key);
        lowContrast.push({
          sel: sel(el),
          text: directText.slice(0, 40),
          ratio: Number(cr.toFixed(2)),
          min,
          fg: cs.color,
          bg: 'rgb(' + bg.r + ',' + bg.g + ',' + bg.b + ')',
        });
      }
    }
  }

  return {
    doc: {
      lang: document.documentElement.lang,
      title: document.title,
      h1Count,
      overflowX: document.documentElement.scrollWidth > window.innerWidth,
    },
    headingSkips,
    orphanedInputs,
    namelessControls,
    pinnedDialogs,
    lowContrast,
  };
})()`;

function routeSlug(route) {
  return route === '/' ? 'index' : route.replace(/^\/+/, '').replace(/[^A-Za-z0-9_-]+/g, '_');
}

function countFindings(entry) {
  const issues = [];
  if (!entry.doc.title) issues.push('missing <title>');
  if (!entry.doc.lang) issues.push('missing <html lang>');
  if (entry.doc.h1Count === 0) issues.push('missing <h1>');
  if (entry.doc.h1Count > 1) issues.push(`multiple <h1> (${entry.doc.h1Count})`);
  if (entry.doc.overflowX) issues.push('horizontal overflow');
  if (entry.headingSkips.length) issues.push(`${entry.headingSkips.length} heading skip(s)`);
  if (entry.orphanedInputs.length) issues.push(`${entry.orphanedInputs.length} orphaned input(s)`);
  if (entry.namelessControls.length) issues.push(`${entry.namelessControls.length} nameless control(s)`);
  if (entry.pinnedDialogs.length) issues.push(`${entry.pinnedDialogs.length} pinned dialog(s)`);
  if (entry.lowContrast.length) issues.push(`${entry.lowContrast.length} low-contrast text node(s)`);
  if (entry.consoleErrors.length) issues.push(`${entry.consoleErrors.length} console/runtime error(s)`);
  return issues;
}

async function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (err) {
    console.error(err.message);
    process.exit(2);
  }
  if (opts.help) {
    usage();
    process.exit(0);
  }
  if (opts.selfTest) {
    runSelfTest();
    process.exit(0);
  }
  if (!opts.url) {
    console.error('Missing required --url <http://127.0.0.1:PORT>');
    process.exit(2);
  }

  let chromeBin;
  try {
    chromeBin = findChromium(opts.chromeBin);
  } catch (err) {
    console.error(err.message);
    process.exit(2);
  }

  if (opts.outDir) {
    fs.mkdirSync(opts.outDir, { recursive: true });
  }

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'visual-audit-'));
  const chrome = spawn(
    chromeBin,
    [
      '--headless=new',
      '--remote-debugging-port=0',
      '--no-sandbox',
      '--disable-gpu',
      `--user-data-dir=${userDataDir}`,
      `--window-size=${opts.width},${opts.height}`,
      'about:blank',
    ],
    { stdio: ['ignore', 'pipe', 'pipe'] },
  );

  let cdp = null;
  try {
    const wsUrl = await new Promise((resolve, reject) => {
      let stderr = '';
      const timer = setTimeout(() => reject(new Error(`Chromium startup timeout: ${stderr}`)), 15000);
      chrome.stderr.on('data', (chunk) => {
        stderr += chunk.toString();
        const match = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
        if (match) {
          clearTimeout(timer);
          resolve(match[1]);
        }
      });
      chrome.on('exit', (code) => {
        clearTimeout(timer);
        reject(new Error(`Chromium exited early (${code}): ${stderr}`));
      });
    });

    const browserPort = new URL(wsUrl).port;
    const targets = await fetch(`http://127.0.0.1:${browserPort}/json`).then((r) => r.json());
    const pageTarget = targets.find((t) => t.type === 'page');
    if (!pageTarget) throw new Error('No page target found in Chromium');
    cdp = new CDP(pageTarget.webSocketDebuggerUrl);

    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Log.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: opts.width,
      height: opts.height,
      deviceScaleFactor: 1,
      mobile: false,
    });

    const report = {};
    let totalFailures = 0;

    for (const theme of opts.themes) {
      await cdp.send('Emulation.setEmulatedMedia', {
        features: [{ name: 'prefers-color-scheme', value: theme }],
      });
      for (const route of opts.routes) {
        cdp.events = [];
        await cdp.send('Page.navigate', { url: `${opts.url}${route}` });
        await new Promise((r) => setTimeout(r, opts.waitMs));
        await cdp.send('Runtime.evaluate', {
          expression: `
            document.documentElement.setAttribute('data-theme', '${theme}');
            document.documentElement.classList.toggle('dark', ${theme === 'dark'});
            document.documentElement.classList.toggle('light', ${theme === 'light'});
            try { localStorage.setItem('theme', '${theme}'); } catch {}
          `,
        });
        await new Promise((r) => setTimeout(r, Math.min(300, opts.waitMs)));

        const evalRes = await cdp.send('Runtime.evaluate', {
          expression: AUDIT_EXPRESSION,
          returnByValue: true,
        });
        const consoleErrors = cdp.events
          .filter(
            (e) =>
              e.method === 'Runtime.exceptionThrown' ||
              (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'),
          )
          .map(
            (e) =>
              e.params?.exceptionDetails?.text ||
              JSON.stringify(e.params?.args?.map((a) => a.value)),
          );

        const key = `${routeSlug(route)}_${theme}`;
        const entry = { route, theme, ...evalRes.result.value, consoleErrors };
        const issues = countFindings(entry);
        entry.issues = issues;
        report[key] = entry;
        totalFailures += issues.length;

        if (opts.outDir) {
          const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
          fs.writeFileSync(
            path.join(opts.outDir, `${key}.png`),
            Buffer.from(shot.data, 'base64'),
          );
        }
      }
    }

    if (opts.json) {
      console.log(JSON.stringify(report, null, 2));
    } else {
      for (const [key, entry] of Object.entries(report)) {
        if (entry.issues.length === 0) {
          console.log(`PASS  ${key} (${entry.route}, ${entry.theme})`);
        } else {
          console.log(`FAIL  ${key} (${entry.route}, ${entry.theme}): ${entry.issues.join(', ')}`);
          for (const lc of entry.lowContrast) {
            console.log(`      contrast ${lc.ratio}:1 < ${lc.min}:1 on ${lc.sel} ("${lc.text}") ${lc.fg} on ${lc.bg}`);
          }
          for (const skip of entry.headingSkips) {
            console.log(`      heading skip ${skip.from.tag} -> ${skip.to.tag} ("${skip.to.text}")`);
          }
          for (const err of entry.consoleErrors) {
            console.log(`      console error: ${err}`);
          }
        }
      }
    }

    process.exitCode = totalFailures > 0 ? 1 : 0;
  } catch (err) {
    console.error(err.message || err);
    process.exitCode = 2;
  } finally {
    if (cdp) cdp.close();
    if (chrome.exitCode === null && !chrome.killed) {
      const exited = new Promise((resolve) => chrome.once('close', resolve));
      chrome.kill('SIGTERM');
      const timer = setTimeout(() => {
        if (chrome.exitCode === null) chrome.kill('SIGKILL');
      }, 2000);
      await exited;
      clearTimeout(timer);
    }
    try {
      fs.rmSync(userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
    } catch {
      // Best-effort cleanup if Chromium left a transient lockfile on teardown.
    }
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main();
}
