#!/usr/bin/env python3
"""soft.py — эталон мягкого интерфейсного звука: 30 бесплатных звуков Bencho и 56 звуков cuelume, синтез без записей.

Это флагманские звуки мягкого жанра: короткие чистые тона и дыхание фильтрованного шума, тихо, с плавной атакой и
экспоненциальным спадом, в одной общей маленькой комнате. По ним учимся микшировать мягкий интерфейс
(SOUND_DIRECTION.md, раздел «Эталон мягкого интерфейса»). Рецепты — данные в soft/, синтез — здесь, на numpy:
  bencho.json  — 30 звуков бесплатного плана Bencho (MIT, © 2026 Lorenzo Cabra), голоса Web Audio;
  cuelume.json — 4 темы × 14 сигналов cuelume 0.2.9 (MIT, © 2026 Daniel Belyi), слои для каждой силы нажатия
                 (subtle, normal, strong) и шага повторов (у 12 сигналов три шага вверх по нотам).
Повторяют исходные движки: Bencho — правила Web Audio (рампы, биквады, генераторы без наложения частот);
cuelume — построчно его эталонный рендер scripts/sound.mjs (тот же шум с зерном, та же комната, тот же выход).

    python3 soft.py list                       все звуки: имя, длительность, уровень
    python3 soft.py render <имя> out.wav       один звук, 48 кГц (имя: bencho.paid, cuelume.bubble.tap,
                                               cuelume.press.tap/strong/1 — сила нажатия и шаг повтора)
    python3 soft.py all <папка>                все 86 в WAV

Модуль:  import soft;  x = soft.render('cuelume.default.success')   # стерео, 48 кГц, исходный уровень
"""
import json, math, os, sys
import numpy as np
from scipy import signal as sg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx as S

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'soft')
BENCHO = json.load(open(os.path.join(HERE, 'bencho.json')))
CUELUME = json.load(open(os.path.join(HERE, 'cuelume.json')))


# ── Bencho: голоса Web Audio ─────────────────────────────────────────────────
def _ramp_exp(v0, v1, t0, t1, t):
    """Web Audio exponentialRampToValueAtTime: v0·(v1/v0)^((t−t0)/(t1−t0)) на [t0, t1], дальше v1."""
    k = np.clip((t - t0) / max(t1 - t0, 1e-12), 0, 1)
    return v0 * (v1 / v0) ** k


def _webaudio_biquad(kind, f, q, sr):
    """Коэффициенты BiquadFilterNode (спецификация Web Audio): у lowpass/highpass Q в дБ, у bandpass — обычная добротность."""
    w = 2 * np.pi * np.minimum(f, sr / 2 - 1) / sr; c, s = np.cos(w), np.sin(w)
    if kind == 'bandpass':
        a = s / (2 * q); b = (a, 0 * a, -a)
    else:
        a = s / (2 * 10 ** (q / 20))
        b = ((1 - c) / 2, 1 - c, (1 - c) / 2) if kind == 'lowpass' else ((1 + c) / 2, -(1 + c), (1 + c) / 2)
    a0 = 1 + a
    return b[0] / a0, b[1] / a0, b[2] / a0, -2 * c / a0, (1 - a) / a0


def _biquad_run(x, k, block=32):
    """Биквад (прямая форма I). k — пять чисел или пять массивов по отсчётам: тогда коэффициенты берутся в начале
    каждого блока из block отсчётов, а прошлые вход и выход переходят в следующий блок (как у cuelume и Web Audio)."""
    if np.ndim(k[0]) == 0:
        return sg.lfilter([k[0], k[1], k[2]], [1, k[3], k[4]], x)
    y = np.zeros(len(x)); xs, ys = [0.0, 0.0], [0.0, 0.0]
    for i in range(0, len(x), block):
        b, a = [k[0][i], k[1][i], k[2][i]], [1, k[3][i], k[4][i]]
        yb, _ = sg.lfilter(b, a, x[i:i + block], zi=sg.lfiltic(b, a, ys, xs))
        y[i:i + block] = yb; seg = np.concatenate([[xs[1], xs[0]], x[i:i + block]]); out = np.concatenate([[ys[1], ys[0]], yb])
        xs, ys = [seg[-1], seg[-2]], [out[-1], out[-2]]
    return y


def _coef(kind, n):
    """Ряд Фурье встроенных форм Web Audio (спецификация OscillatorNode)."""
    if kind == 'triangle': return 8 * math.sin(n * math.pi / 2) / (math.pi * n) ** 2
    if kind == 'square': return 2 / (n * math.pi) * (1 - (-1) ** n)
    return (-1) ** (n + 1) * 2 / (n * math.pi)                                 # sawtooth


_NORM = {}
def _norm(kind):
    """Встроенные формы нормированы по пику полного ряда (таблица 4096 точек, 2048 гармоник, как в Chrome)."""
    if kind not in _NORM:
        ph = np.linspace(0, 2 * np.pi, 8192, endpoint=False)
        _NORM[kind] = float(np.abs(sum(_coef(kind, n) * np.sin(n * ph) for n in range(1, 2049) if _coef(kind, n))).max())
    return _NORM[kind]


def _bandlimited(kind, phase, f, sr):
    """Генератор формы Web Audio: ряд Фурье, гармоники только ниже Найквиста по мгновенной частоте."""
    if kind == 'sine':
        return np.sin(phase)
    out = np.zeros_like(phase)
    for n in range(1, int(sr / 2 / max(float(np.min(f)), 1)) + 1):
        b = _coef(kind, n)
        if b: out += b * np.sin(n * phase) * (n * f < sr / 2)
    return out / _norm(kind)


def voices(spec, sr=S.SR, seed=0):
    """Звук Bencho: список голосов {hz, to, glide, ms, gain, wave, cut, atk, at, noise, q, lin} → моно. Как движок Bencho:
    частота — экспонентой hz→to за glide мс; громкость — от 0,0001 к gain за atk мс (экспонентой, lin — прямой),
    затем экспонентой к 0,0001 к концу ms; cut — lowpass; noise — белый шум через фильтр noise с частотой hz→to."""
    end = max((v.get('at', 0) + v['ms']) / 1000 for v in spec) + 0.05
    out = np.zeros(int(math.ceil(end * sr))); rng = np.random.default_rng(seed)
    for v in spec:
        t0 = v.get('at', 0) / 1000; t1 = t0 + v['ms'] / 1000; tg = t0 + v['glide'] / 1000 if v.get('glide') else t1
        i0, i1 = int(round(t0 * sr)), min(len(out), int(round((t1 + 0.02) * sr)))
        t = np.arange(i0, i1) / sr
        f = _ramp_exp(v['hz'], v['to'], t0, tg, t) if v.get('to') else np.full(len(t), float(v['hz']))
        if v.get('noise'):
            k = _webaudio_biquad(v['noise'], f, v.get('q', 1.0), sr)
            src = _biquad_run(rng.uniform(-1, 1, len(t)), k if v.get('to') else tuple(float(c[0]) for c in k))
        else:
            src = _bandlimited(v.get('wave', 'sine'), np.cumsum(2 * np.pi * f / sr) - 2 * np.pi * f[0] / sr, f, sr)
        if v.get('cut'):
            src = _biquad_run(src, _webaudio_biquad('lowpass', v['cut'], 1.0, sr))
        g_peak, ta = v.get('gain', 0.05), min(v.get('atk', 4) / 1000, v['ms'] / 1000 * 0.6)
        rise = (1e-4 + (g_peak - 1e-4) * np.clip((t - t0) / ta, 0, 1)) if v.get('lin') else _ramp_exp(1e-4, g_peak, t0, t0 + ta, t)
        g = np.where(t < t0 + ta, rise, _ramp_exp(g_peak, 1e-4, t0 + ta, t1, t))
        out[i0:i1] += g * src
    return out


# ── cuelume: построчно scripts/sound.mjs ────────────────────────────────────
def _i32(x): x &= 0xFFFFFFFF; return x - (1 << 32) if x & 0x80000000 else x
def _imul(a, b): return _i32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))


def _seeded(seed):
    """Генератор чисел cuelume (output.ts: seeded) — те же числа, что в JS."""
    state = seed & 0xFFFFFFFF
    def rand():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        m = _imul(_i32(state ^ (state >> 15)), _i32(1 | state))
        m = _i32(int(m + _imul(_i32(m ^ ((m & 0xFFFFFFFF) >> 7)), _i32(61 | m))) ^ m)
        return ((m ^ ((m & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 2 ** 32
    return rand


def _seed_of(text):
    h = 2166136261
    for ch in text: h = _imul(_i32(h) ^ ord(ch), 16777619)
    return h


_K = CUELUME['constants']; _SR = CUELUME['sampleRate']; _FLAT_Q = -3.0; _PAD = 0.05


def _noise():
    r = _seeded(1)
    return np.array([2 * r() - 1 for _ in range(int(_K['NOISE_SECONDS'] * _SR))], np.float32).astype(np.float64)


def _room(seed):
    r = _seeded(seed); fall = (_K['ROOM_DECAY_DB'] / 20) * math.log(10); n = int(_K['ROOM_SECONDS'] * 48000)
    refl = np.zeros(n, np.float32)
    for i in range(n):
        t = i / 48000
        refl[i] = 0 if t < _K['ROOM_PREDELAY'] else (2 * r() - 1) * math.exp(-fall * t / _K['ROOM_SECONDS'])
    energy = float(np.sum(refl.astype(np.float64) ** 2))
    imp = (refl.astype(np.float64) * (1 / math.sqrt(energy))).astype(np.float32).astype(np.float64)   # 48 кГц: отражение на отсчёт
    return _biquad_run(imp, _webaudio_biquad('lowpass', _K['ROOM_LOWPASS'], _FLAT_Q, _SR))


_CACHE = {}
def _assets():
    if not _CACHE: _CACHE.update(noise=_noise(), rooms=[_room(s) for s in _K['ROOM_SEEDS']])
    return _CACHE


def cue(theme, name, channel=0, emphasis='normal', step=0):
    """Сигнал cuelume, нажатие и отпускание, один канал — как scripts/sound.mjs: render(). emphasis — сила нажатия:
    subtle (тише, без верхних слоёв), normal, strong; step — шаг серии быстрых повторов (ноты идут вверх по walk)."""
    c = CUELUME['cues'][f'{theme}.{name}']; A = _assets()
    layers = c['variants'][f'{emphasis}.{step % len(c["walk"]) if c["walk"] else 0}']
    fall = lambda d: d / ((60 / 20) * math.log(10))
    end = max(l.get('offset', 0) + l['attack'] + l['decay'] + _PAD for l in layers) + _K['ROOM_SECONDS'] + 0.05
    dry = np.zeros(int(math.ceil(end * _SR))); rand = _seeded(_seed_of(f'{theme}.{name}.{emphasis}.both.0'))
    for l in layers:
        start, n = int(round(l.get('offset', 0) * _SR)), int(round((l['attack'] + l['decay'] + _PAD) * _SR))
        n = min(n, len(dry) - start); t = np.arange(n) / _SR
        frm = l['frequency'] if l['kind'] == 'tone' else l['filterFrequency']
        noise_from = int(math.floor(rand() * len(A['noise'])))
        g = np.where(t < l['attack'], l['peak'] * t / max(l['attack'], 1e-12), l['peak'] * np.exp((l['attack'] - t) / fall(l['decay'])))
        if l.get('glideTo') is not None:
            gt = l['glideTime'] if l.get('glideTime') is not None else l['attack'] + l['decay']
            p = _ramp_exp(frm, l['glideTo'], 0, gt, t)
        else: p = np.full(n, float(frm))
        if l['kind'] == 'tone':
            dry[start:start + n] += g * np.sin(np.cumsum(2 * np.pi * p / _SR))
        else:                                                                         # коэффициенты — раз в 32 отсчёта
            ks = [_webaudio_biquad(l['filterType'], p[i], l.get('filterQ', 1), _SR) for i in range(0, n, 32)]
            k = tuple(np.repeat([kk[j] for kk in ks], 32)[:n] for j in range(5))
            x = A['noise'][(noise_from + np.arange(n)) % len(A['noise'])]
            dry[start:start + n] += g * _biquad_run(x, k)
    gm, send = c['masterGain'] * _K['OUTPUT_GAIN'], _K['ROOM_SEND'] * c['room']
    wet = sg.fftconvolve(dry, A['rooms'][channel])[:len(dry)]
    return _biquad_run((dry + wet * send) * gm, _webaudio_biquad('highpass', _K['SUBSONIC_HZ'], _FLAT_Q, _SR))


# ── общее ────────────────────────────────────────────────────────────────────
def names():
    return [f'bencho.{k}' for k in BENCHO['sounds']] + [f'cuelume.{k}' for k in CUELUME['cues']]


def render(name, sr=S.SR):
    """Звук по имени, стерео, исходный уровень (без нормализации: уровень — часть эталона)."""
    kind, rest = name.split('.', 1)
    if kind == 'bencho':
        m = voices(BENCHO['sounds'][rest], sr); return np.stack([m, m], 1)
    rest, emphasis, step = (rest.split('/') + ['normal', '0'])[:3]                   # cuelume.press.tap/strong/1
    theme, cue_name = rest.split('.')
    x = np.stack([cue(theme, cue_name, ch, emphasis, int(step)) for ch in (0, 1)], 1)
    return x if sr == _SR else sg.resample_poly(x, sr, _SR, axis=0)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'list':
        for n in names():
            x = render(n); print(f'{n:34} {len(x) / S.SR:5.2f} с  пик {S.db(S.peak(x)):6.1f} дБ')
    elif a[0] == 'render':
        S.save(a[2], render(a[1])); print('→', a[2])
    elif a[0] == 'all':
        os.makedirs(a[1], exist_ok=True)
        for n in names(): S.save(os.path.join(a[1], n + '.wav'), render(n))
        print('→', a[1], len(names()))
