/* fx — the effects library for feature-motion scenes (window.FX). Load after motion.js, then the effects you use.
   Every effect is driven by the scene's time: tweens on M.tl, or a draw per frame through FX.onFrame. No clock of its
   own, no requestAnimationFrame, no Math.random — the frame at t is the same on every render. */
(function () {
  if (typeof window !== 'object') return;
  const FX = window.FX = window.FX || {};

  /* fn(t) after the timeline is at t, on every frame the renderer asks for (window.__seek from motion.js).
     Several effects chain in the order they were added: put what an effect reads before the effect. */
  FX.onFrame = fn => { const prev = window.__seek; window.__seek = t => { prev(t); fn(t); }; };

  /* Motion blur for something that moves: a Gaussian blur stretched along its velocity — none at rest, the most at full
     speed (about a 1/200 s shutter, at most 4 px). set(vx, vy) takes px per second of scene time; the renderer's
     ?speed= plays the scene faster, so the blur grows with it. Put .css into the element's filter. */
  let blurs = 0;
  FX.motionBlur = () => {
    const id = 'fx-blur-' + (++blurs), playback = +(new URLSearchParams(location.search).get('speed') || 1);
    document.body.insertAdjacentHTML('beforeend', `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="${id}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="0 0"/></filter></svg>`);
    const g = document.querySelector(`#${id} feGaussianBlur`), px = v => Math.min(4, Math.abs(v) * playback / 200).toFixed(2);
    return {css: `url(#${id})`, set: (vx, vy) => g.setAttribute('stdDeviation', `${px(vx)} ${px(vy)}`)};
  };
})();
