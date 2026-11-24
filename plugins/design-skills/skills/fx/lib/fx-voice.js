/* FX.voice — the live waveform of a voice recording: dots scroll left under a fixed playhead, and what is said leaves
   syllable-shaped bars behind it; between words the dots are quiet. say(text, at) plans a take from the words' lengths,
   so the recording lasts as long as the phrase would. host — a box for the waveform; the bars take its text colour. */
(function () {
  const noise = s => { const v = Math.sin(s * 12.9898 + 78.233) * 43758.5453; return v - Math.floor(v); };
  // How loud the take is at tau, for sample s: a word swells and fades, with a bump per syllable (about 3 letters).
  const level = (take, tau, s) => {
    const w = take.words.find(([a, b]) => tau >= a && tau < b); if (!w) return 0;
    const [a, b, chars] = w, u = (tau - a) / (b - a), syl = Math.max(1, Math.round(chars / 3));
    return Math.pow(Math.sin(Math.PI * u), 0.6) * (0.55 + 0.45 * Math.abs(Math.sin(Math.PI * u * syl))) * (0.7 + 0.3 * noise(s));
  };

  /* dots — how many fit; pitch — px between them; head — the playhead's dot; speed — px per second; tall — the tallest bar.
     word — s per five-letter word; space — s between words; lead — from the start of recording to the first word; tail — after the last. */
  function voice(host, {dots = 29, pitch = 5.5, head = 18, speed = 40, tall = 14, word = 0.24, space = 0.06, lead = 0.2, tail = 0.3} = {}) {
    if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
    host.style.overflow = 'hidden';
    const bars = Array.from({length: dots + 1}, () => {
      const i = host.appendChild(document.createElement('i'));
      i.style.cssText = 'position:absolute;left:0;top:50%;width:2px;height:2px;border-radius:1px;background:currentColor';
      return i;
    });
    const takes = [];
    window.FX.onFrame(t => {
      const take = takes.find(k => t >= k.on && t <= k.off + 0.5); if (!take) return;
      const e = (Math.min(t, take.off) - take.on) * speed / pitch, k = Math.floor(e), frac = e - k;
      bars.forEach((bar, i) => {
        const s = k - (head - i), a = s < 0 || s > k ? 0 : level(take, take.on + s * pitch / speed, s), h = 2 + tall * a;
        gsap.set(bar, {x: (i - frac) * pitch, y: -h / 2, height: h, opacity: a > 0.02 ? 0.9 : 0.42});
      });
    });
    return {
      say(text, at) {                                                  // → when the take ends: tap stop or send here
        const take = {on: at, words: []}; let a = at + lead;
        for (const w of text.split(/\s+/).filter(Boolean)) { const len = word * (0.6 + 0.4 * w.length / 5); take.words.push([a, a + len, w.length]); a += len + space; }
        take.off = a + tail; takes.push(take);
        return take.off;
      },
    };
  }

  if (typeof window === 'object') (window.FX = window.FX || {}).voice = voice;
})();
