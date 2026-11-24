#!/usr/bin/env node
/* stills.cjs — скриншоты сцены по времени: ответ на «скрины», «покажи», «варианты» (§7). Не видео и не куски.
   usage: GPU=metal node kit/stills.cjs work/scene.html out/review/vN 0 2.3 4.1 [--scale 1] [--query bg=warm&color=silver] [--tag a]
     --scale  1 — 1440×1080 для листа правок; 2 — 2880×2160, только для кропа 1:1 в месте артефакта
     --query  параметры адреса сцены — варианты (цвет, фон, ракурс) без правки кода
     --tag    приставка к имени файла: <tag>_t2.30.png */
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');
const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a.splice(i, 2)[1] : d; };
const scale = +opt('scale', 1), query = opt('query', ''), tag = opt('tag', '');
const [scene, dir, ...times] = a;
if(!scene || !dir || !times.length){ console.error('usage: node kit/stills.cjs scene.html outDir t1 [t2 …] [--scale 1] [--query …] [--tag …]'); process.exit(1); }
const GPU = process.env.GPU === 'metal' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--enable-unsafe-swiftshader'];
(async () => {
  const b = await chromium.launch({args: ['--force-color-profile=srgb', '--allow-file-access-from-files', ...GPU], executablePath: process.env.CHROMIUM_PATH || undefined});
  const p = await b.newPage({viewport: {width: 1920, height: 1080}, deviceScaleFactor: scale});
  p.on('console', m => { if(m.type() === 'error') console.error('[page]', m.text()); });
  p.on('pageerror', e => { console.error('[pageerror]', e.message); process.exit(2); });
  await p.goto('file://' + path.resolve(scene) + (query ? '?' + query : ''));
  const {w, h} = await p.evaluate(() => { const s = document.querySelector('#stage'); return {w: s.offsetWidth, h: s.offsetHeight}; });
  await p.setViewportSize({width: w, height: h});
  await p.waitForFunction('window.__ready===true', null, {timeout: 120000});
  await p.evaluate(async () => { await document.fonts.ready; });
  fs.mkdirSync(dir, {recursive: true});
  for(const t of times){
    await p.evaluate(t => window.__seek(t), +t);
    await p.screenshot({path: path.join(dir, `${tag ? tag + '_' : ''}t${(+t).toFixed(2)}.png`)});
  }
  console.log('stills:', times.join(' '), '→', dir);
  await b.close();
})();
