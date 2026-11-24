/* FX.glide — moves an element from one place to another whole, as one piece with its emoji and badges: a clone flies
   a soft arc, slow in and slow out, blurred along its way while it is fast, and settles exactly on the element, which
   shows the moment the clone lands. lift > 0 raises it like a sticker on the way: a little larger, a soft shadow at
   the middle of the trip. No squash and no bounce: this is for text and interface, not for characters. */
(function () {
  // A quadratic Bézier a → (p) → b at u, with its velocity per unit of u.
  function arc(a, p, b, u) {
    const q = 1 - u;
    return {x: q * q * a.x + 2 * q * u * p.x + u * u * b.x, y: q * q * a.y + 2 * q * u * p.y + u * u * b.y,
            vx: 2 * q * (p.x - a.x) + 2 * u * (b.x - p.x), vy: 2 * q * (p.y - a.y) + 2 * u * (b.y - p.y)};
  }
  // d(eased)/dt of an ease over dur seconds, at k (0–1 of the time).
  const rate = (f, k, dur) => { const a = Math.max(0, k - 0.002), b = Math.min(1, k + 0.002); return (f(b) - f(a)) / (b - a) / dur; };

  /* el — the element where it rests (hidden until the clone lands); at — when it takes off; dur — the flight, s.
     from(b) → where it starts: centre {x, y}, scale s, opacity o; b — where it rests: centre x, y and size w, h, stage px.
     bend(a, b) → the arc's control point; keep the whole path on screen. layer — what the clone flies in (#fly);
     reveal — what shows as it lands, el or its whole row (a message with its avatar). → when it lands.
     Hold 0.5–0.6 s before it takes off, so the eye has read where it is. */
  function glide(el, at, {dur, from, bend, lift = 0, layer = M.$('#fly'), reveal = el}) {
    if (!layer) throw new Error('FX.glide: add <div id="fly"></div> to #stage (motion.css styles it) or pass layer');
    const rest = at + dur, r = M.rectAt(el, rest), b = {x: r.x + r.w / 2, y: r.y + r.h / 2, w: r.w, h: r.h};
    const a = from(b), p = bend(a, b), st = {k: 0}, ease = gsap.parseEase(M.E.soft), mb = window.FX.motionBlur();
    const c = el.cloneNode(true), cs = getComputedStyle(el);              // the clone keeps the element's own look
    c.removeAttribute('id');
    Object.assign(c.style, {position: 'absolute', left: 0, top: 0, margin: 0, boxSizing: 'border-box', width: el.offsetWidth + 'px',
      font: cs.font, letterSpacing: cs.letterSpacing, color: cs.color, whiteSpace: cs.whiteSpace, transformOrigin: '50% 50%'});
    layer.appendChild(c);
    const draw = () => {
      const k = st.k, u = ease(k), up = Math.sin(Math.PI * k), pt = arc(a, p, b, u), du = rate(ease, k, dur);
      mb.set(pt.vx * du, pt.vy * du);
      c.style.opacity = Math.min(1, a.o + k / 0.35);
      c.style.transform = `translate(${pt.x - b.w / 2}px,${pt.y - b.h / 2}px) scale(${(a.s + (1 - a.s) * u) * (1 + 0.1 * lift * up)})`;
      c.style.filter = mb.css + (lift ? ` drop-shadow(0 ${6 * up}px ${12 * up}px rgba(30,10,80,${0.5 * up}))` : '');
    };
    gsap.set([c, reveal], {autoAlpha: 0}); draw();
    M.tl.set(c, {autoAlpha: 1}, at).to(st, {k: 1, duration: dur, ease: 'none', onUpdate: draw}, at)
      .set(reveal, {autoAlpha: 1}, rest).set(c, {autoAlpha: 0}, rest);
    return rest;
  }

  if (typeof window === 'object') (window.FX = window.FX || {}).glide = glide;
  if (typeof module === 'object') module.exports = {arc, rate};
})();
