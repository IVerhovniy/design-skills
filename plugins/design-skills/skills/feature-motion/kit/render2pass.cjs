#!/usr/bin/env node
// render2pass.cjs — the video in two passes per frame, for a 3D phone whose screen has glass or a backdrop blur (§8.1):
// the flat screen page is shot and laid onto the phone in the scene page as a picture, the scene frame goes to ffmpeg.
// Also writes <out>.cues.json — the sound cues, in the video's time. Rules for fps, blur and speed: §7.2а.
//   screen page: window.__seek(t), window.__ready, window.__duration, window.__cues (motion.js gives them); reads ?speed=
//   scene page:  window.__frame(src) — lays the screen picture onto the phone (an <img> in #p3screen), and window.__ready
// usage: GPU=metal node kit/render2pass.cjs out/master.mp4 [--fps 120] [--speed 1] [--mblur 1] [--workers 3] [--scale 2]
//          [--screen work/screen.html] [--scene work/scene.html] [--screen-size 375x815] [--screen-dsf 1.725]
//          [--stage 1440x1080] [--lead 1.2] [--crf 14] [--from 0] [--to <s>]
//   --fps     frames per second of the video: smoothness comes from here, never from speeding up a finished file
//   --speed   how fast the timeline plays (1.75 — 1.75× faster): every frame is still a real moment of the animation
//   --mblur   moments blended into each frame (motion blur, shutter 180°); at 120 fps 1 is enough, at 30–60 fps 2–4
//   --workers parallel renders of consecutive pieces, joined without re-encoding; auto (default) — measured on this machine, see below
//   --calibrate  measure the best number of processes again
//   --lead    holds the first frame for that long: Telegram may cut the very start of a video
//   --from/--to  a span of the video, s: to review fixes render only the pieces around them (§7); the whole video — only the final
// The scene is not seeked: the phone stands still and only the screen changes. A frame whose screen is the same as the last one
// is therefore the same frame, and it is reused instead of shot again.
const {chromium} = require('playwright');
const {spawn, execFileSync} = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');

const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a.splice(i, 2)[1] : d; };
const recalibrate = a.includes('--calibrate') && !!a.splice(a.indexOf('--calibrate'), 1);
const fps = +opt('fps', 120), speed = +opt('speed', 1), mblur = Math.max(1, +opt('mblur', 1)), workersArg = opt('workers', 'auto');
const scale = +opt('scale', 1), lead = +opt('lead', 1.2), crf = opt('crf', '14');
const SCREEN_PAGE = path.resolve(opt('screen', 'work/screen.html')), SCENE_PAGE = path.resolve(opt('scene', 'work/scene.html'));
const [sw, sh] = opt('screen-size', '375x815').split('x').map(Number), SCREEN = {w: sw, h: sh};
const [W, H] = opt('stage', '1440x1080').split('x').map(Number);
// screen px per design px: about its on-screen size, ×1.5 more for supersampling (the 3D phone shows the screen ×1.15)
const SCREEN_DSF = +opt('screen-dsf', 1.15 * 1.5) * scale;
const from = +opt('from', 0), to = opt('to', null);
const chunk = opt('chunk', null), out = path.resolve(a[0]);                     // --chunk k/K — the k-th of K pieces, set by the parent
const ROOT = process.cwd(), BOOT = +process.env.BOOT || Date.now(), CUES = path.resolve(opt('cues', out.replace(/\.mp4$/, '') + '.cues.json'));
const GPU = process.env.GPU === 'metal' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--enable-unsafe-swiftshader'];
const ENCODE = ['-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-movflags', '+faststart',
  // RGB → YUV with the BT.709 matrix and tagged as such: players read HD as BT.709, the default BT.601 washes out pinks
  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'];
const settle = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))));

/* A lossless PNG, fast: Chrome's own capture with light compression is ~4.6× faster than page.screenshot at 2880×2160 and gives
   the very same pixels. The clip must carry the scale: without it this Chrome captures at 1×. The GPU now and then stalls a
   capture for tens of seconds — wait and try again rather than lose the render. Returns base64. */
async function capturer(page, w, h, dsf) {
  const cdp = await page.context().newCDPSession(page);
  const shot = () => cdp.send('Page.captureScreenshot', {format: 'png', optimizeForSpeed: true, clip: {x: 0, y: 0, width: w, height: h, scale: dsf}});
  return async () => {
    for (let k = 1; ; k++) {
      let timer;                                                    // cleared after each shot: a live timer keeps the process up 90 s
      try { return (await Promise.race([shot(), new Promise((_, no) => { timer = setTimeout(() => no(new Error('capture stalled')), 90000); })])).data; }
      catch (e) { if (k === 3) throw e; console.error(`\n${e.message}, retry ${k}`); }
      finally { clearTimeout(timer); }
    }
  };
}

async function open(browser, url, viewport, dsf) {
  const p = await browser.newPage({viewport, deviceScaleFactor: dsf});
  p.on('pageerror', e => { console.error('[pageerror]', e.message); process.exit(2); });
  await p.goto(url); await p.waitForFunction('window.__ready === true', null, {timeout: 90000}); return p;
}
const screenUrl = () => 'file://' + SCREEN_PAGE + `?speed=${speed}`, sceneUrl = () => `file://${SCENE_PAGE}?format=${W > H * 1.5 ? '16x9' : '4x3'}`;
const total = dur => Math.round((dur / speed + lead) * fps);                    // frames of the whole video
const timeline = f => Math.max(0, f / fps - lead) * speed;                      // the animation's time at frame f

async function renderChunk(k, K, file) {
  // rAF unthrottled: the 3-frame settle after each seek takes milliseconds instead of ~50 ms; frames stay bit-identical.
  // CPU raster for the page (WebGL stays on the GPU): with GPU raster a layer drawn once keeps its first raster, so a frame
  // depended on the frames shot before it, and a piece started mid-video came out a little different (measured, up to 81 levels)
  const browser = await chromium.launch({args: ['--force-color-profile=srgb', '--disable-lcd-text', '--allow-file-access-from-files',
    '--disable-gpu-vsync', '--disable-frame-rate-limit', '--disable-gpu-rasterization', ...GPU]});
  // one page after the other: loaded at once, the screen page now and then settled into slightly different frames (measured)
  const screen = await open(browser, screenUrl(), {width: SCREEN.w, height: SCREEN.h}, SCREEN_DSF);
  const scene = await open(browser, sceneUrl(), {width: W, height: H}, scale);
  // every process reads the length itself, so none waits for another; they all get the same pieces of the same span
  const n = total(await screen.evaluate('window.__duration')), F0 = Math.min(n, Math.round(from * fps)), F1 = to == null ? n : Math.min(n, Math.round(+to * fps));
  const f0 = F0 + Math.round((F1 - F0) * k / K), f1 = F0 + Math.round((F1 - F0) * (k + 1) / K);
  if (k === 0) {                                                                // the sound cues, in the time of the video (or of the span)
    const cues = await screen.evaluate('window.__cues || []');
    fs.writeFileSync(CUES, JSON.stringify(cues.map(c => ({...c, at: +(c.at / speed + lead - F0 / fps).toFixed(3)}))
      .filter(c => c.at >= 0 && c.at <= (F1 - F0) / fps), null, 1));
    console.log(`${F1 - F0} frames at ${fps} fps (${((F1 - F0) / fps).toFixed(2)} s from ${(F0 / fps).toFixed(2)} s), speed ×${speed}, motion blur ${mblur}, ${K} worker(s)`);
  }
  const shootScreen = await capturer(screen, SCREEN.w, SCREEN.h, SCREEN_DSF), shootScene = await capturer(scene, W, H, scale);
  const blend = mblur > 1 ? `tmix=frames=${mblur},select='not(mod(n+1\\,${mblur}))',setpts=N/${fps}/TB,` : '';
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps * mblur), '-i', '-',
    '-vf', `${blend}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p`, '-r', String(fps), ...ENCODE, file], {stdio: ['pipe', 'inherit', 'inherit']});
  const t0 = Date.now(); let last = {t: null, screen: null, png: null}, reused = 0;
  const T = {seek: 0, screen: 0, frame: 0, scene: 0, write: 0}, lap = (k, t) => { T[k] += Date.now() - t; return Date.now(); };   // PROFILE=1
  if (process.env.PROFILE) console.error(`\n[${k}] ready to shoot after ${((t0 - BOOT) / 1000).toFixed(1)} s`);
  for (let f = Math.max(0, f0 - 2); f < f0; f++) {                             // warm-up: the two frames before the piece, not written,
    await screen.evaluate(t => window.__seek(t), timeline(f)); await screen.evaluate(settle);   // so it starts as a continuous run does
    await scene.evaluate(b => window.__frame('data:image/png;base64,' + b), await shootScreen()); await scene.evaluate(settle); await shootScene();
  }
  for (let f = f0; f < f1; f++) {
    for (let s = 0; s < mblur; s++) {
      const t = mblur > 1 ? Math.max(0, timeline(f) + (s / (mblur - 1) - 0.5) * 0.5 * speed / fps) : timeline(f);
      let c = Date.now();
      if (t !== last.t) {                                                       // the lead repeats one moment: shoot it once
        await screen.evaluate(t => window.__seek(t), t); await screen.evaluate(settle); c = lap('seek', c);
        const b64 = await shootScreen(); c = lap('screen', c);
        if (b64 === last.screen) { last.t = t; reused++; }                      // the same screen on a still phone: the same frame
        else {
          await scene.evaluate(b => window.__frame('data:image/png;base64,' + b), b64); await scene.evaluate(settle); c = lap('frame', c);
          last = {t, screen: b64, png: Buffer.from(await shootScene(), 'base64')}; c = lap('scene', c);
        }
      }
      if (!ff.stdin.write(last.png)) await new Promise(r => ff.stdin.once('drain', r));
      lap('write', c);
    }
    if ((f - f0) % 60 === 0) process.stdout.write(`\r${path.basename(file)} ${f - f0}/${f1 - f0} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  if (process.env.PROFILE) console.error('\nms per frame:', Object.entries(T).map(([k, v]) => `${k} ${(v / (f1 - f0) / mblur).toFixed(0)}`).join(', '),
    `| total ${((Date.now() - t0) / (f1 - f0)).toFixed(0)} | reused ${reused} of ${f1 - f0}`);
  await browser.close();
}

/* K processes render K consecutive pieces of [from, to) at once, each with its own browser; the pieces are joined without
   re-encoding. Every process reads the video's length itself, so they all start right away. */
async function renderPieces(K, file, from, to, cues, quiet, quality = crf) {
  const t0 = Date.now(), parts = [...Array(K)].map((_, k) => file.replace(/\.mp4$/, `.part${k}.mp4`));
  await Promise.all(parts.map((piece, k) => new Promise((ok, fail) => {
    const args = [__filename, piece, '--chunk', `${k}/${K}`, '--fps', fps, '--speed', speed, '--mblur', mblur, '--scale', scale,
      '--screen', SCREEN_PAGE, '--scene', SCENE_PAGE, '--screen-size', `${SCREEN.w}x${SCREEN.h}`, '--screen-dsf', SCREEN_DSF / scale,
      '--stage', `${W}x${H}`, '--lead', lead, '--crf', quality, '--from', from, ...(to == null ? [] : ['--to', to]), '--cues', cues].map(String);
    spawn(process.execPath, args, {stdio: quiet ? 'ignore' : 'inherit', env: {...process.env, BOOT: String(t0)}})
      .on('close', code => code ? fail(new Error(`piece ${k}: exit ${code}`)) : ok());
  })));
  const list = file.replace(/\.mp4$/, '.parts.txt');
  fs.writeFileSync(list, parts.map(p => `file '${p}'`).join('\n'));
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', file]);
  for (const p of [...parts, list]) fs.unlinkSync(p);
}

/* How many processes at once — measured on this machine, not guessed. The first render at a frame size on a machine renders
   the same 96 frames losslessly with 1, 2, 3 … processes, keeps a count only if every frame equals the one-process frames exactly
   (hashes of the decoded frames), and takes the fastest of those; it stops at the first count that changes a frame. With CPU
   raster and the warm-up every count gives the very same frames; the check stays as a guard on other machines. Memory caps the count
   (about 1.5 GB a process, 4 GB left to the system): a cloud box with 8 GB gets 2. The answer is kept per machine, renderer and
   frame size in ~/.cache/design-skills/render-workers.json; --workers N overrides it, --calibrate measures again. */
const CACHE = path.join(os.homedir(), '.cache', 'design-skills', 'render-workers.json');
async function bestWorkers() {
  const key = `${os.cpus()[0].model}, ${os.cpus().length} cores, ${Math.round(os.totalmem() / 2 ** 30)} GB | render2pass ${W * scale}×${H * scale}`;
  const known = fs.existsSync(CACHE) ? JSON.parse(fs.readFileSync(CACHE)) : {};
  if (known[key] && !recalibrate) { console.log(`workers: ${known[key]} (measured on this machine before; --calibrate to measure again)`); return known[key]; }
  const cap = Math.max(1, Math.min(os.cpus().length, Math.floor((os.totalmem() / 2 ** 30 - 4) / 1.5)));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'render-workers-'));
  console.log(`workers: measuring the best number of processes on this machine (once, up to ${cap}) …`);
  const frames = file => execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-map', '0:v', '-f', 'framemd5', '-']).toString()
    .split('\n').filter(l => l && !l.startsWith('#')).map(l => l.split(',').pop().trim());
  const n = 96;                                                                 // frames right after the still lead: all real work
  let best = {k: 1, rate: 0}, worse = 0, reference = null;
  try {
    for (let k = 1; k <= cap && worse < 2; k++) {
      const file = path.join(tmp, `k${k}.mp4`), t0 = Date.now();
      await renderPieces(k, file, lead, lead + n / fps, path.join(tmp, 'cues.json'), true, 0);   // crf 0: lossless, so frames compare
      const rate = n / ((Date.now() - t0) / 1000), shot = frames(file);
      reference = reference || shot;
      const changed = shot.filter((h, i) => h !== reference[i]).length + Math.abs(shot.length - reference.length);
      console.log(`  ${k} process(es): ${rate.toFixed(1)} frames/s${changed ? `, ${changed} of ${n} frames differ from one process — stop` : ', frames the same'}`);
      if (changed) break;
      if (rate > best.rate * 1.03) { best = {k, rate}; worse = 0; } else worse++;
    }
  } finally { fs.rmSync(tmp, {recursive: true, force: true}); }
  fs.mkdirSync(path.dirname(CACHE), {recursive: true});
  fs.writeFileSync(CACHE, JSON.stringify({...known, [key]: best.k}, null, 1));
  console.log(`workers: ${best.k}`);
  return best.k;
}

(async () => {
  if (chunk) { const [k, K] = chunk.split('/').map(Number); await renderChunk(k, K, out); return; }
  fs.mkdirSync(path.dirname(out), {recursive: true});
  const workers = workersArg === 'auto' ? await bestWorkers() : Math.max(1, +workersArg);
  const t0 = Date.now();
  if (workers === 1) await renderChunk(0, 1, out);
  else await renderPieces(workers, out, from, to, CUES, false);
  console.log(`\n→ ${path.relative(ROOT, out)}  ${JSON.parse(fs.readFileSync(CUES)).length} cues, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
})();
