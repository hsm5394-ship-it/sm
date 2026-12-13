#!/usr/bin/env node
/**
 * 고양시 드론 영상 렌더러
 *  1) index.html 을 로컬 HTTP 서버로 띄우고 Puppeteer(헤드리스 Chromium)로 연다
 *  2) window.renderAt(t) 로 프레임마다 시간을 고정해 렌더 → output/frames/frame_00000.jpg 저장
 *  3) ffmpeg 로 프레임을 합쳐 output/goyang-drone.mp4 생성 (1080x1920, 30fps)
 *
 * 사용법:
 *   node render.js                 # 전체 렌더 + MP4
 *   node render.js --still 0,7,18,29   # 지정 시각의 미리보기 PNG만 output/stills/ 에 저장
 *   node render.js --skip-frames   # 이미 저장된 프레임으로 MP4만 다시 생성
 *
 * Three.js는 index.html 에서 CDN(jsdelivr)으로 불러온다. 오프라인 렌더 환경에서도 같은 버전이
 * 쓰이도록, 그 요청 하나만 로컬 node_modules/three 사본으로 응답한다.
 */
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const puppeteer = require('puppeteer-core');

const ROOT = __dirname;
const OUT = path.join(ROOT, 'output');
const FRAMES = path.join(OUT, 'frames');
const MP4 = path.join(OUT, 'goyang-drone.mp4');
const FPS = 30, DURATION = 30, W = 1080, H = 1920;
const THREE_LOCAL = path.join(ROOT, 'node_modules/three/build/three.module.js');

const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const has = (name) => args.includes(name);

function findChrome() {
  const cands = [process.env.CHROME_PATH, '/opt/pw-browsers/chromium', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome'];
  for (const c of cands) if (c && fs.existsSync(c)) return c;
  throw new Error('Chromium 실행 파일을 찾지 못했습니다. CHROME_PATH 환경변수로 지정하세요.');
}

function startServer() {
  const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript' };
  const srv = http.createServer((req, res) => {
    const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
    if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
    fs.createReadStream(p).pipe(res);
  });
  return new Promise(r => srv.listen(0, '127.0.0.1', () => r(srv)));
}

async function openPage(port) {
  const browser = await puppeteer.launch({
    executablePath: findChrome(),
    headless: true,
    args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
           `--window-size=${W},${H}`],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.setRequestInterception(true);
  page.on('request', req => {
    if (/cdn\.jsdelivr\.net\/npm\/three@[^/]+\/build\/three\.module\.js/.test(req.url()) && fs.existsSync(THREE_LOCAL)) {
      return req.respond({ status: 200, contentType: 'text/javascript', headers: { 'Access-Control-Allow-Origin': '*' }, body: fs.readFileSync(THREE_LOCAL) });
    }
    req.continue();
  });
  page.on('pageerror', e => console.error('[page error]', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('[console]', m.text()); });
  await page.goto(`http://127.0.0.1:${port}/index.html?render=1`, { waitUntil: 'load' });
  await page.waitForFunction('window.sceneReady === true', { timeout: 120000 });
  return { browser, page };
}

async function grab(page, t, type = 'jpeg') {
  const dataUrl = await page.evaluate((t, type) => {
    window.renderAt(t);
    const c = document.querySelector('canvas');
    return type === 'png' ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', 0.95);
  }, t, type);
  return Buffer.from(dataUrl.split(',')[1], 'base64');
}

function runFfmpeg() {
  fs.mkdirSync(OUT, { recursive: true });
  const r = spawnSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(FRAMES, 'frame_%05d.jpg'),
    '-frames:v', String(FPS * DURATION),
    '-vf', `scale=${W}:${H}:flags=lanczos,format=yuv420p`,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-movflags', '+faststart',
    '-r', String(FPS), MP4,
  ], { stdio: 'inherit' });
  if (r.status !== 0) throw new Error('ffmpeg 실패');
  console.log('MP4 생성:', MP4);
}

(async () => {
  if (has('--skip-frames')) return runFfmpeg();

  const srv = await startServer();
  const { browser, page } = await openPage(srv.address().port);
  try {
    if (has('--still')) {
      const dir = path.join(OUT, 'stills'); fs.mkdirSync(dir, { recursive: true });
      for (const t of opt('--still').split(',').map(Number)) {
        const f = path.join(dir, `still_${String(t).padStart(2, '0')}s.png`);
        fs.writeFileSync(f, await grab(page, t, 'png'));
        console.log('저장:', f);
      }
      return;
    }
    fs.rmSync(FRAMES, { recursive: true, force: true });
    fs.mkdirSync(FRAMES, { recursive: true });
    const total = FPS * DURATION, t0 = Date.now();
    for (let i = 0; i < total; i++) {
      const t = i / FPS;                        // 0 ~ 29.967s
      fs.writeFileSync(path.join(FRAMES, `frame_${String(i).padStart(5, '0')}.jpg`), await grab(page, t));
      if (i % 30 === 0 || i === total - 1) {
        const el = (Date.now() - t0) / 1000, eta = el / (i + 1) * (total - i - 1);
        console.log(`frame ${i + 1}/${total}  t=${t.toFixed(2)}s  경과 ${el.toFixed(0)}s  남은 ${eta.toFixed(0)}s`);
      }
    }
  } finally {
    await browser.close();
    srv.close();
  }
  if (!has('--still')) runFfmpeg();
})().catch(e => { console.error(e); process.exit(1); });
