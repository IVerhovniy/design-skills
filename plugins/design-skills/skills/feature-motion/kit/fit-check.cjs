#!/usr/bin/env node
/* fit-check.cjs — как экран сидит в 3D-телефоне: телефон анфас, вместо интерфейса белый экран, замер толщины чёрной рамки
   между экраном и металлом на всех сторонах и вдоль дуги каждого угла. Глазом по уменьшенному кадру неровную рамку
   не видно, а пользователь её видит сразу: это проверка перед каждой выдачей (§7, §8.1).

   Запуск из папки проекта (нужны kit/phone3d.js, kit/vendor/three.bundle.js, kit/assets/iphone17_pro_max.glb — §7.1):
     GPU=metal node kit/fit-check.cjs [--screen '{"FIT":{"top":0},"RADIUS":"75px 75px 73px 73px"}'] [--light frontal] [--tolerance 1.5]
   --screen   поправки P3.SCREEN, как в сцене; --light — пресет P3.useLight; --tolerance — допуск ±px в кадре 2880×2160 (разброс рамки до 2×допуска). Ровно вписанный экран этой модели: 11 px по сторонам, 10–13 px на углах.
   Пишет out/check/fit.png (кадр) и печатает толщину рамки; код выхода 1, если рамка неровная. */
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');

const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; };
const screenFix = opt('screen', '{}'), light = opt('light', 'frontal'), tolerance = +opt('tolerance', 1.5);
const ROOT = process.cwd(), dir = path.join(ROOT, 'out', 'check'); fs.mkdirSync(dir, {recursive: true});
const page = path.join(dir, 'fit-check.html');
fs.writeFileSync(page, `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#120c22}#stage{position:absolute;left:0;top:0;width:1440px;height:1080px;overflow:hidden}
#p3layer{position:absolute;inset:0}#p3screen{background:#fff}</style>
<script src="../../kit/vendor/three.bundle.js"></script><script src="../../kit/phone3d.js"></script></head>
<body><div id="stage"><div id="p3layer"><div id="p3screen"></div></div></div><script>
(async () => {
  P3.useLight(${JSON.stringify(light)}); Object.assign(P3.SCREEN, ${screenFix});
  await P3.init({glb: '../../kit/assets/iphone17_pro_max.glb', layer: document.getElementById('p3layer'), screen: document.getElementById('p3screen'), color: 'silver'});
  Object.assign(P3.s, {x: 720, y: 540, h: 980, rx: 0, ry: 0, rz: 0}); P3.render();
  document.querySelector('.p3-island')?.remove();                 // the island is not the border: keep the screen one white blob
  window.__ready = true;
})();
</script></body></html>`);

/* Замер на кадре: экран — белое пятно в центре; от его края наружу до первого яркого пикселя металла — толщина рамки.
   Стороны — по прямым на 20–80 % длины; углы — лучи из центра скругления через всю дугу (0–90°). */
function measure() {
  const img = document.getElementById('shot'), c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0); const {data, width: W, height: H} = g.getImageData(0, 0, c.width, c.height);
  const L = (x, y) => { const i = (Math.round(y) * W + Math.round(x)) * 4; return (data[i] + data[i + 1] + data[i + 2]) / 3; };
  // the screen: the white patch connected to the centre — a white highlight on the metal is not the screen
  const scr = new Uint8Array(W * H), stack = [((H >> 1) * W) + (W >> 1)]; scr[stack[0]] = 1;
  while (stack.length) {
    const i = stack.pop(), x = i % W, y = (i / W) | 0;
    for (const j of [i - 1, i + 1, i - W, i + W]) if (j >= 0 && j < W * H && !scr[j] && Math.abs((j % W) - x) <= 1 && data[j * 4] + data[j * 4 + 1] + data[j * 4 + 2] >= 750) { scr[j] = 1; stack.push(j); }
  }
  const white = (x, y) => { x = Math.round(x); y = Math.round(y); return x >= 0 && y >= 0 && x < W && y < H && scr[y * W + x] === 1; };
  const nearWhite = (x, y) => { for (let oy = -4; oy <= 4; oy++) for (let ox = -4; ox <= 4; ox++) if (white(x + ox, y + oy)) return true; return false; };
  const metal = (x, y) => L(x, y) > 90 && !nearWhite(x, y);       // bright, and not the screen's own grey edge
  const cx = W / 2, cy = H / 2; let x0 = cx, x1 = cx, y0 = cy, y1 = cy;
  while (white(x0 - 1, cy)) x0--; while (white(x1 + 1, cy)) x1++; while (white(cx, y0 - 1)) y0--; while (white(cx, y1 + 1)) y1++;
  /* From a point inside the screen along (dx, dy) to the screen's edge, then the border's thickness there: the distance to
     the nearest metal pixel further out — measured straight across the border, not along the ray, so a corner is not
     overstated where the ray crosses the border at a slant. The screen's own anti-aliased edge (grey) is not metal. */
  const ray = (sx, sy, dx, dy) => {
    let x = sx, y = sy, n = 0; while (white(x, y) && n++ < 4000) { x += dx; y += dy; }
    const ux = dx / Math.hypot(dx, dy), uy = dy / Math.hypot(dx, dy); let best = Infinity;
    for (let oy = -40; oy <= 40; oy++) for (let ox = -40; ox <= 40; ox++) {
      if (ox * ux + oy * uy < 3 || !metal(x + ox, y + oy)) continue;           // outwards only, past the grey edge
      const d = Math.hypot(ox, oy); if (d < best) best = d;
    }
    return best;
  };
  const side = (f) => { const v = []; for (let q = 0.2; q <= 0.8; q += 0.05) v.push(f(q)); v.sort((p, q) => p - q); return v[v.length >> 1]; };
  const sides = {
    left: side(q => ray(cx, y0 + q * (y1 - y0), -0.5, 0)), right: side(q => ray(cx, y0 + q * (y1 - y0), 0.5, 0)),
    top: side(q => ray(x0 + q * (x1 - x0) * 0.35, cy, 0, -0.5)), bottom: side(q => ray(x0 + q * (x1 - x0), cy, 0, 0.5)),
  };
  const R = 0.07 * (x1 - x0), corners = {};
  for (const [nm, sx, sy] of [['TL', -1, -1], ['TR', 1, -1], ['BL', -1, 1], ['BR', 1, 1]]) {
    const ox = sx < 0 ? x0 + R : x1 - R, oy = sy < 0 ? y0 + R : y1 - R, v = [];
    for (let deg = 0; deg <= 90; deg += 5) { const r = deg * Math.PI / 180; v.push(ray(ox, oy, 0.5 * sx * Math.cos(r), 0.5 * sy * Math.sin(r))); }
    corners[nm] = {min: Math.min(...v), max: Math.max(...v), mid: v[9]};
  }
  return {screen: [x0, y0, x1, y1], sides, corners};
}

(async () => {
  const gpu = process.env.GPU === 'metal' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : ['--enable-unsafe-swiftshader'];
  const browser = await chromium.launch({args: ['--force-color-profile=srgb', '--allow-file-access-from-files', ...gpu]});
  const p = await browser.newPage({viewport: {width: 1440, height: 1080}, deviceScaleFactor: 2});
  p.on('pageerror', e => { console.error('[pageerror]', e.message); process.exit(2); });
  await p.goto('file://' + page); await p.waitForFunction('window.__ready === true', null, {timeout: 90000});
  await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const shot = path.join(dir, 'fit.png'); await p.screenshot({path: shot});
  const q = await browser.newPage(); await q.setContent(`<img id="shot" src="data:image/png;base64,${fs.readFileSync(shot).toString('base64')}">`);
  await q.waitForFunction(() => document.getElementById('shot').complete);
  const m = await q.evaluate(measure); await browser.close();
  const all = [...Object.values(m.sides), ...Object.values(m.corners).flatMap(c => [c.min, c.max])];
  const spread = Math.max(...all) - Math.min(...all), f = v => v.toFixed(1);
  console.log(`рамка, px в кадре 2880×2160 — стороны: слева ${f(m.sides.left)}, справа ${f(m.sides.right)}, сверху ${f(m.sides.top)}, снизу ${f(m.sides.bottom)}`);
  for (const [k, c] of Object.entries(m.corners)) console.log(`  угол ${k}: ${f(c.min)}–${f(c.max)} (на 45° ${f(c.mid)})`);
  console.log(`разброс ${f(spread)} px — ${spread <= 2 * tolerance ? 'ровно' : 'неровно: поправь P3.SCREEN.FIT / RADIUS / SHAPE'};  кадр: ${path.relative(ROOT, shot)}`);
  process.exit(spread <= 2 * tolerance ? 0 : 1);
})();
