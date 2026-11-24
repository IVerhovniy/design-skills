/* FX.rise — text that a character or a person writes appears like a breath: letter by letter along the line, each
   one rises a few px out of a soft blur, a wave from below. Elements inside the text (an emoji in its own span, an
   icon) come in the same wave, in their place. Words do not break across lines. Needs motion.js and motion.css (.ch). */
(function () {
  // Text → words of letters (graphemes: a joined emoji or an accented letter is one) and the spaces between them.
  function pieces(text) {
    const out = [];
    for (const part of text.split(/(\s+)/)) {
      if (!part) continue;
      if (/^\s+$/.test(part)) { out.push({space: part}); continue; }
      out.push({word: [...new Intl.Segmenter(undefined, {granularity: 'grapheme'}).segment(part)].map(g => g.segment)});
    }
    return out;
  }

  /* el — the text, at its place in the layout; at — when the first letter starts. step — between letters, s;
     rise — each letter's rise, s; y — how far from below, px; blur — px at the start. → when the last letter has settled. */
  function rise(el, at, {step = 0.045, rise = 0.6, y = 8, blur = 3} = {}) {
    const letter = s => Object.assign(document.createElement('span'), {className: 'ch', textContent: s});
    const units = [], nodes = [];
    for (const n of [...el.childNodes]) {
      if (n.nodeType !== Node.TEXT_NODE) { units.push(n); nodes.push(n); continue; }
      for (const p of pieces(n.textContent)) {
        if (p.space) { nodes.push(document.createTextNode(p.space)); continue; }
        const word = document.createElement('span'); word.style.whiteSpace = 'nowrap';
        for (const g of p.word) units.push(word.appendChild(letter(g)));
        nodes.push(word);
      }
    }
    el.replaceChildren(...nodes);
    gsap.set(units, {autoAlpha: 0});
    M.tl.fromTo(units, {autoAlpha: 0, y, filter: `blur(${blur}px)`},
      {autoAlpha: 1, y: 0, filter: 'blur(0px)', duration: rise, ease: M.E.arrive, stagger: step, immediateRender: false}, at);
    return at + step * (units.length - 1) + rise;
  }

  if (typeof window === 'object') (window.FX = window.FX || {}).rise = rise;
  if (typeof module === 'object') module.exports = {pieces};
})();
