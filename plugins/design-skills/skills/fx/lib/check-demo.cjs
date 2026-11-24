// Проверка демо fx в браузере: без ошибок страницы, каждый эффект делает то, что обещает, в свои моменты.
// Из папки проекта, где лежит кит feature-motion и kit/fx (SKILL.md, «Подключение»):
//   GPU=metal node kit/fx/check-demo.cjs   → кадры в out/fx-check/, код выхода 1, если что-то не так
const {chromium} = require(require.resolve('playwright', {paths: [process.cwd()]})), path = require('path'), fs = require('fs');
const page = 'file://' + path.resolve('kit/fx/demo.html'), out = path.resolve('out/fx-check');
fs.mkdirSync(out, {recursive: true});
const results = [];
const check = (name, ok, info) => { results.push(ok); console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${info ? ' — ' + info : ''}`); };

(async () => {
  const gpu = process.env.GPU === 'metal' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--enable-unsafe-swiftshader'];
  const browser = await chromium.launch({args: ['--allow-file-access-from-files', '--force-color-profile=srgb', ...gpu]});
  const p = await browser.newPage({viewport: {width: 1080, height: 1080}});
  const errors = []; p.on('pageerror', e => errors.push(e.message)); p.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await p.goto(page); await p.waitForFunction('window.__ready === true', null, {timeout: 60000});
  const plan = await p.evaluate('window.__plan'), dur = await p.evaluate('window.__duration');
  console.log('plan', JSON.stringify(plan), 'duration', dur.toFixed(2));
  const cdp = await p.context().newCDPSession(p);
  const shot = async (t, settle, name) => {
    await p.evaluate(t => window.__seek(t), t);
    if (settle) await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
    const {data} = await cdp.send('Page.captureScreenshot', {format: 'png', optimizeForSpeed: true});
    const buf = Buffer.from(data, 'base64'); if (name) fs.writeFileSync(path.join(out, name), buf); return buf;
  };
  // pixels of the shape's box in a screenshot, decoded in the page
  const shapeStats = async (a, b) => p.evaluate(async ([a, b]) => {
    const load = s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = 'data:image/png;base64,' + s; });
    const px = async s => { const i = await load(s), c = document.createElement('canvas'); c.width = 360; c.height = 315;
      const g = c.getContext('2d'); g.drawImage(i, -120, -220); return g.getImageData(0, 0, 360, 315).data; };
    const A = await px(a), B = await px(b); let diff = 0, n = 0;
    for (let i = 0; i < A.length; i += 4) { const d = Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]); if (d > 30) diff++; n++; }
    return diff / n;
  }, [a.toString('base64'), b.toString('base64')]);

  // wave: the same moment with the wave and with the wave taken out — only the wave differs
  const w1 = plan.said + 0.2, len = await p.evaluate('window.__fx.wave.len'), mid = w1 + 0.6;
  const without = async t => { await p.evaluate(() => { window.__runs = window.__fx.wave.runs.splice(0); });
    const b = await shot(t, true); await p.evaluate(() => window.__fx.wave.runs.push(...window.__runs)); return b; };
  const runs = await p.evaluate('window.__fx.wave.runs');
  for (const run of runs) {                                           // the front passes early in the run: the most it changes
    let most = 0;
    for (const u of [0.1, 0.15, 0.2, 0.25, 0.3]) {
      const t = run.at + u * len[run.kind], on = await shot(t, true), off = await without(t), share = await shapeStats(off, on);
      if (share > most) { most = share; fs.writeFileSync(path.join(out, `wave-${run.kind}.png`), on); }
    }
    check(`wave (${run.kind}): the shape changes while the front passes`, most > 0.03, `up to ${(most * 100).toFixed(1)} % of the box`);
  }
  const front = runs[0].at + 0.25 * len[runs[0].kind], during = await shot(front, true);
  // the renderer captures right after __seek (render.cjs): is the wave already drawn then?
  await shot(0.1, true);
  const instant = await shot(front, false, 'wave-instant.png');
  check('wave: the front is there in the instant capture', (await shapeStats(await without(front), instant)) > 0.03);
  const lag = await shapeStats(instant, during);
  check('wave: drawn by the time a capture follows __seek', lag < 0.01, `${(lag * 100).toFixed(2)} % differs from a settled frame`);
  // determinism: the same moment twice gives the same picture
  await shot(plan.lands + 0.4, true); const again1 = await shot(mid, true); await shot(0.2, true); const again2 = await shot(mid, true);
  const same = await shapeStats(again1, again2);
  check('wave: the same moment draws the same frame', same < 0.002, `${(same * 100).toFixed(2)} %`);

  // liquid: fuller at the end than at the start
  const start = await shot(0.2, true, 'start.png'), end = await shot(dur - 0.1, true, 'end.png');
  check('liquid: the level has risen by the end', (await shapeStats(start, end)) > 0.05);

  // voice: bars rise while the phrase is said
  const bars = await p.evaluate(t => { window.__seek(t); return [...document.querySelectorAll('#wave i')].map(i => i.getBoundingClientRect().height); }, plan.said - 0.3);
  check('voice: syllable bars while speaking', Math.max(...bars) > 6 && Math.min(...bars) <= 2.5, `max ${Math.max(...bars).toFixed(1)} px`);

  // rise: hidden before, rising in a wave, every letter settled at its end
  const rise = await p.evaluate(([a, b]) => {
    const ch = () => [...document.querySelectorAll('#line .ch, #line .emoji')];
    window.__seek(a); const early = ch().map(e => +getComputedStyle(e).opacity);
    window.__seek(b); const done = ch().map(e => ({o: +getComputedStyle(e).opacity, tr: getComputedStyle(e).transform}));
    const words = [...document.querySelectorAll('#line > span')].filter(s => s.style.whiteSpace === 'nowrap').length;
    return {early, done, words};
  }, [plan.said + 0.6 + 0.3, plan.shown + 0.01]);
  check('rise: the first letters are up while the last are still hidden', rise.early[0] > 0.3 && rise.early.at(-1) === 0, rise.early.slice(0, 3).map(v => v.toFixed(2)).join(' ') + ' … ' + rise.early.at(-1));
  check('rise: every letter settled at the end', rise.done.every(d => d.o === 1 && (d.tr === 'none' || /matrix\(1, 0, 0, 1, 0, 0\)/.test(d.tr))), `${rise.done.length} units`);
  check('rise: the emoji element is in the wave', rise.done.length === 'Буквывстаютволной'.length + 1);
  check('rise: words are kept whole', rise.words === 3);

  // glide: the clone flies, then the row shows exactly where the clone was
  const g = await p.evaluate(([t1, t2]) => {
    const clone = () => document.querySelector('#fly > span'), vis = e => getComputedStyle(e).visibility === 'visible' && +getComputedStyle(e).opacity > 0;
    window.__seek(t1); const r1 = clone().getBoundingClientRect(), flying = vis(clone()), rowHidden = !vis(document.getElementById('row'));
    const blur = document.querySelector('[id^=fx-blur] feGaussianBlur').getAttribute('stdDeviation');
    window.__seek(t2 - 0.0005); const c = clone().getBoundingClientRect();
    window.__seek(t2 + 0.001); const m = document.getElementById('msg').getBoundingClientRect(), shown = vis(document.getElementById('row')), cloneGone = !vis(clone());
    return {flying, rowHidden, blur, dx: Math.abs(c.x - m.x), dy: Math.abs(c.y - m.y), dw: Math.abs(c.width - m.width), shown, cloneGone};
  }, [plan.go + 0.4, plan.lands]);
  check('glide: in flight the clone is seen and the row is not', g.flying && g.rowHidden);
  check('glide: blurred along its way at speed', g.blur.split(' ').some(v => +v > 0.5), `stdDeviation ${g.blur}`);
  check('glide: lands exactly on the row', g.dx < 0.5 && g.dy < 0.5 && g.dw < 0.5, `Δx ${g.dx.toFixed(2)} Δy ${g.dy.toFixed(2)} Δw ${g.dw.toFixed(2)}`);
  check('glide: the row shows and the clone is gone when it lands', g.shown && g.cloneGone);
  await shot(plan.go + 0.4, true, 'glide.png');

  check('no page errors', errors.length === 0, errors.join(' | '));
  await browser.close();
  console.log(results.every(Boolean) ? 'ALL OK' : 'SOME FAILED'); process.exit(results.every(Boolean) ? 0 : 1);
})();
