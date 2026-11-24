/* FX.wave — the Distortion Waves wave (Jakub Antalik, MIT) as a reaction on the timeline: sparks gather at the source,
   then a front with a lens runs across the view. The library plays in real time; here each frame is scrubbed to the
   scene's time, so every render is the same. Waves queue: a new one starts when the previous has settled.
   Needs vendor/distortion-waves.bundle.js (window.DW) before this file. */
(function () {
  /* Off: what lights the edge — the rim, the hairline, the inhale and pull that draw the picture in from the edge, the
     edge blur. On a small shape they draw a pale band around it. */
  const CALM = {rimStrength: 0, hairlineOpacity: 0, inhale: 0, pull: 0, blur: 0, rimFade: 0.3, hairlineFade: 0.3};

  // A run starts when asked or when the one before it ends, whichever is later. → its start
  function queue(runs, at, kind, len) {
    const prev = runs[runs.length - 1];
    at = Math.max(at, prev ? prev.at + len[prev.kind] : -Infinity);
    runs.push({at, kind});
    return at;
  }
  // The run on at t and how far it has gone (u: 0–1), or null.
  function active(runs, len, t) {
    const on = runs.find(r => t >= r.at && t < r.at + len[r.kind]);
    return on ? {kind: on.kind, u: (t - on.at) / len[on.kind]} : null;
  }

  /* host — the element the wave covers (a CSS mask on it keeps the wave inside a shape); view — the content inside it.
     A <canvas data-dw-live> in the view is read every frame, so the wave bends what it shows as it changes.
     styles — the kinds of reaction: {name: waveStyle numbers over the type's defaults}, e.g. {...FX.wave.CALM, travel: 1.8}.
     palette — {colors: [[r,g,b]…], ahead, behind} from the object's own colours; source — {x, y, w, h} in the host's px. */
  async function wave(host, view, {type = 'center', palette, source, styles}) {
    const DW = window.DW;
    if (!DW) throw new Error('FX.wave: load vendor/distortion-waves.bundle.js before fx-wave.js');
    const base = {type, palette, source, live: false, prewarm: false};
    const ctrl = new DW.WaveController(host, view);
    ctrl.update(base); await ctrl.prepare();
    const len = Object.fromEntries(Object.entries(styles).map(([k, s]) => [k, DW.duration({...DW.defaultStyle(type), ...s})]));
    const runs = [], idle = Object.keys(styles)[0];
    window.FX.onFrame(t => {                                           // the library draws it on the browser's next frame
      const on = active(runs, len, t);
      ctrl.update({...base, waveStyle: styles[on ? on.kind : idle], scrub: on ? on.u : 0});
    });
    return {
      pulse: (at, kind) => queue(runs, at, kind, len) + len[kind],    // → when this wave has settled
      at: t => active(runs, len, t),                                   // to make something else answer the wave
      runs, len,
    };
  }

  if (typeof window === 'object') { const FX = window.FX = window.FX || {}; FX.wave = Object.assign(wave, {CALM}); }
  if (typeof module === 'object') module.exports = {queue, active, CALM};
})();
