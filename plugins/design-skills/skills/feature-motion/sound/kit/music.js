/* music.js — музыка внутри сцены feature-motion: доли, такты, дропы и энергия трека во времени сцены,
   плюс деформация времени из плана синхрона (sync.py plan). Подключить после motion.js:

     <script src="../music/sync.js"></script>      <!-- пишет sync.py plan/grid: window.SYNC = {...} -->
     <script src="../kit/music.js"></script>

   и закончить сцену вызовом M.syncDone(tail) вместо M.done(tail) — тогда рендер сам пойдёт по времени ролика,
   а звуковые метки пересчитаются (это заменяет ручную вставку снипета §7.3).

   M.beats(from, to, every)   времена долей в сцене (every: 2 — каждая вторая)
   M.bars(from, to)           сильные доли (начала тактов)
   M.drops                    дропы трека
   M.energy(t)                энергия трека 0…1 в момент сцены t
   M.snap(t, kind)            ближайшая доля ('beat') или сильная доля ('bar') к t — строить новое прямо на сетке
   M.onBeats(fn, {from, to, every, bars})   вызвать fn(t, i, energy) на каждой доле — свой код на ритм
   M.pulse(target, {from, to, every, bars, scale, dur})   мягкий пульс элемента на долях; сила — по энергии.
                                                          Только по запросу: правило «ничего лишнего» в силе. */
(() => {
  const S = window.SYNC || {}, M = window.M;
  const B = S.beats_scene || [], D = S.downbeats_scene || [], E = S.energy_scene || [], dt = S.energy_dt || 0.05;
  const inRange = (from, to) => t => t >= from && t <= to;
  M.drops = S.drops_scene || [];
  M.beats = (from = 0, to = 1e9, every = 1) => B.filter((t, i) => inRange(from, to)(t) && i % every === 0);
  M.bars = (from = 0, to = 1e9) => D.filter(inRange(from, to));
  M.energy = t => { if (!E.length) return 0.5; const x = t / dt, k = Math.floor(x);
    if (k < 0) return E[0]; if (k >= E.length - 1) return E[E.length - 1]; return E[k] + (E[k + 1] - E[k]) * (x - k); };
  M.snap = (t, kind = 'beat') => { const L = kind === 'bar' ? D : B; if (!L.length) return t;
    return L.reduce((a, b) => Math.abs(b - t) < Math.abs(a - t) ? b : a); };
  M.onBeats = (fn, {from = 0, to = 1e9, every = 1, bars = false} = {}) =>
    (bars ? M.bars(from, to) : M.beats(from, to, every)).forEach((t, i) => fn(t, i, M.energy(t)));
  M.pulse = (target, {from = 0, to = 1e9, every = 1, bars = false, scale = 0.03, dur = 0.2} = {}) =>
    M.onBeats((t, i, e) => {
      const k = 1 + scale * (0.4 + 0.6 * e), node = M.$(target);
      M.tl.to(node, {scale: k, duration: dur * 0.3, ease: 'power2.out'}, t).to(node, {scale: 1, duration: dur * 0.7, ease: 'power2.inOut'}, t + dur * 0.3);
    }, {from, to, every, bars});
  const W = S.warp || null;
  const lerp = (xs, ys, v) => { if (v <= xs[0]) return ys[0] + (v - xs[0]);
    for (let i = 1; i < xs.length; i++) if (v <= xs[i]) return ys[i - 1] + (v - xs[i - 1]) * (ys[i] - ys[i - 1]) / (xs[i] - xs[i - 1]);
    const n = xs.length - 1; return ys[n] + (v - xs[n]); };
  M.syncDone = (extra = 0) => {
    M.done(extra);
    if (!W || W.length < 2) return;
    const WI = W.map(p => p[0]), WO = W.map(p => p[1]);
    window.__seek = t => { M.tl.seek(Math.max(0, lerp(WO, WI, t)), false); };
    window.__duration = lerp(WI, WO, window.__duration);
    const w = t => +lerp(WI, WO, t).toFixed(3);                  // время сцены → время ролика, и у меток, и у замеров движения
    window.__cues = window.__cues.map(c => ({...c, at: w(c.at), ...(c.motion ? {motion: {...c.motion, start: w(c.motion.start),
      peak: w(c.motion.peak), arrive: w(c.motion.arrive), end: w(c.motion.end), dur: +(w(c.motion.end) - w(c.motion.start)).toFixed(3)}} : {})}));
  };
})();
