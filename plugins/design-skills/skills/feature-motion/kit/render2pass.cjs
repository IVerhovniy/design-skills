#!/usr/bin/env node
// render2pass.cjs — the video in two passes per frame, for a 3D phone whose screen has glass or a backdrop blur (§8.1):
// the flat screen page is shot and laid onto the phone in the scene page as a picture, the scene frame goes to ffmpeg.
// Also writes <out>.cues.json — the sound cues, in the video's time. Rules for fps, blur and speed: §7.2а.
//   screen page: window.__seek(t), window.__ready, window.__duration, window.__cues (motion.js gives them); reads ?speed=
//   scene page:  window.__frame(src) — lays the screen picture onto the phone (an <img> in #p3screen), and window.__ready
// usage: GPU=metal node kit/render2pass.cjs out/master.mp4 [--fps 120] [--speed 1] [--mblur 1] [--workers 3] [--scale 2]
//          [--screen work/screen.html] [--scene work/scene.html] [--screen-size 375x815] [--screen-dsf 1.725]
//          [--stage 1440x1080] [--lead 1.2] [--crf 14]
//   --fps     frames per second of the video: smoothness comes from here, never from speeding up a finished file
//   --speed   how fast the timeline plays (1.75 — 1.75× faster): every frame is still a real moment of the animation
//   --mblur   moments blended into each frame (motion blur, shutter 180°); at 120 fps 1 is enough, at 30–60 fps 2–4
//   --workers parallel renders of consecutive chunks, joined without re-encoding (Apple Silicon: 3 is a good start)
//   --lead    holds the first frame for that long: Telegram may cut the very start of a video
const {chromium} = require('playwright');
const {spawn, execFileSync} = require('child_process');
const path = require('path'), fs = require('fs');

const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a.splice(i, 2)[1] : d; };
const fps = +opt('fps', 120), speed = +opt('speed', 1), mblur = Math.max(1, +opt('mblur', 1)), workers = Math.max(1, +opt('workers', 1));
const scale = +opt('scale', 1), lead = +opt('lead', 1.2), crf = opt('crf', '14');
const SCREEN_PAGE = path.resolve(opt('screen', 'work/screen.html')), SCENE_PAGE = path.resolve(opt('scene', 'work/scene.html'));
const [sw, sh] = opt('screen-size', '375x815').split('x').map(Number), SCREEN = {w: sw, h: sh};
const [W, H] = opt('stage', '1440x1080').split('x').map(Number);
// screen px per design px: about its on-screen size, ×1.5 more for supersampling (the 3D phone shows the screen ×1.15)
const SCREEN_DSF = +opt('screen-dsf', 1.15 * 1.5) * scale;
const part = opt('frames', null), out = path.resolve(a[0]);                     // --frames a:b — a chunk, set by the parent
const ROOT = process.cwd();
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
const screenUrl = () => 'file://' + SCREEN_PAGE + `?speed=${speed}`;
const total = dur => Math.round((dur / speed + lead) * fps);                    // frames of the whole video
const timeline = f => Math.max(0, f / fps - lead) * speed;                      // the animation's time at frame f

async function renderChunk(f0, f1, file) {
  // rAF unthrottled: the 3-frame settle after each seek takes milliseconds instead of ~50 ms; frames stay bit-identical
  const browser = await chromium.launch({args: ['--force-color-profile=srgb', '--disable-lcd-text', '--allow-file-access-from-files',
    '--disable-gpu-vsync', '--disable-frame-rate-limit', ...GPU]});
  const screen = await open(browser, screenUrl(), {width: SCREEN.w, height: SCREEN.h}, SCREEN_DSF);
  const scene = await open(browser, `file://${SCENE_PAGE}?format=${W > H * 1.5 ? '16x9' : '4x3'}`, {width: W, height: H}, scale);
  const shootScreen = await capturer(screen, SCREEN.w, SCREEN.h, SCREEN_DSF), shootScene = await capturer(scene, W, H, scale);
  const blend = mblur > 1 ? `tmix=frames=${mblur},select='not(mod(n+1\\,${mblur}))',setpts=N/${fps}/TB,` : '';
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps * mblur), '-i', '-',
    '-vf', `${blend}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p`, '-r', String(fps), ...ENCODE, file], {stdio: ['pipe', 'inherit', 'inherit']});
  const t0 = Date.now(); let last = {t: null, png: null};
  const T = {seek: 0, screen: 0, frame: 0, scene: 0, write: 0}, lap = (k, t) => { T[k] += Date.now() - t; return Date.now(); };   // PROFILE=1
  for (let f = f0; f < f1; f++) {
    for (let s = 0; s < mblur; s++) {
      const t = mblur > 1 ? Math.max(0, timeline(f) + (s / (mblur - 1) - 0.5) * 0.5 * speed / fps) : timeline(f);
      let c = Date.now();
      if (t !== last.t) {                                                       // the lead repeats one moment: shoot it once
        await screen.evaluate(t => window.__seek(t), t); await screen.evaluate(settle); c = lap('seek', c);
        const b64 = await shootScreen(); c = lap('screen', c);
        await scene.evaluate(b => window.__frame('data:image/png;base64,' + b), b64); await scene.evaluate(settle); c = lap('frame', c);
        last = {t, png: Buffer.from(await shootScene(), 'base64')}; c = lap('scene', c);
      }
      if (!ff.stdin.write(last.png)) await new Promise(r => ff.stdin.once('drain', r));
      lap('write', c);
    }
    if ((f - f0) % 60 === 0) process.stdout.write(`\r${path.basename(file)} ${f - f0}/${f1 - f0} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  if (process.env.PROFILE) console.error('\nms per frame:', Object.entries(T).map(([k, v]) => `${k} ${(v / (f1 - f0) / mblur).toFixed(0)}`).join(', '),
    `| total ${((Date.now() - t0) / (f1 - f0)).toFixed(0)}`);
  await browser.close();
}

(async () => {
  if (part) { const [f0, f1] = part.split(':').map(Number); await renderChunk(f0, f1, out); return; }
  const t0 = Date.now();
  // the timeline's length and its sound cues come from the screen page
  const browser = await chromium.launch({args: ['--allow-file-access-from-files', ...GPU]});
  const page = await open(browser, screenUrl(), {width: SCREEN.w, height: SCREEN.h}, 1);
  const duration = await page.evaluate('window.__duration'), cues = await page.evaluate('window.__cues || []');
  await browser.close();
  const n = total(duration);
  fs.mkdirSync(path.dirname(out), {recursive: true});
  fs.writeFileSync(out.replace(/\.mp4$/, '') + '.cues.json',
    JSON.stringify(cues.map(c => ({...c, at: +(c.at / speed + lead).toFixed(3)})), null, 1));
  console.log(`${n} frames at ${fps} fps (${(n / fps).toFixed(2)} s), speed ×${speed}, motion blur ${mblur}, ${workers} worker(s)`);
  if (workers === 1) await renderChunk(0, n, out);
  else {                                                                        // consecutive chunks, each its own process
    const cut = k => Math.round(n * k / workers), parts = [...Array(workers)].map((_, k) => out.replace(/\.mp4$/, `.part${k}.mp4`));
    await Promise.all(parts.map((file, k) => new Promise((ok, fail) => {
      const args = [__filename, file, '--frames', `${cut(k)}:${cut(k + 1)}`, '--fps', fps, '--speed', speed, '--mblur', mblur, '--scale', scale,
        '--screen', SCREEN_PAGE, '--scene', SCENE_PAGE, '--screen-size', `${SCREEN.w}x${SCREEN.h}`, '--screen-dsf', SCREEN_DSF / scale,
        '--stage', `${W}x${H}`, '--lead', lead, '--crf', crf].map(String);
      spawn(process.execPath, args, {stdio: 'inherit', env: process.env}).on('close', code => code ? fail(new Error(`chunk ${k}: exit ${code}`)) : ok());
    })));
    const list = out.replace(/\.mp4$/, '.parts.txt');
    fs.writeFileSync(list, parts.map(p => `file '${p}'`).join('\n'));
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', out]);
    for (const p of [...parts, list]) fs.unlinkSync(p);
  }
  console.log(`\n→ ${path.relative(ROOT, out)}  ${n} frames, ${cues.length} cues, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
})();
