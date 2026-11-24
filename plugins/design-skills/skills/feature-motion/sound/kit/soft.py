#!/usr/bin/env python3
"""soft.py — эталон мягкого интерфейсного звука: 30 бесплатных звуков Bencho и 56 звуков cuelume, синтез без записей.

Это флагманские звуки мягкого жанра: короткие чистые тона и дыхание фильтрованного шума, тихо, с плавной атакой и
экспоненциальным спадом, в одной общей маленькой комнате. По ним учимся микшировать мягкий интерфейс
(SOUND_DIRECTION.md, раздел «Эталон мягкого интерфейса»). Рецепты — данные в soft/, синтез — здесь, на numpy:
  bencho.json  — 30 звуков бесплатного плана Bencho (MIT, © 2026 Lorenzo Cabra), голоса Web Audio;
  cuelume.json — 4 темы × 14 сигналов cuelume 0.2.9 (MIT, © 2026 Daniel Belyi), слои для каждой силы нажатия
                 (subtle, normal, strong) и шага повторов (у 12 сигналов три шага вверх по нотам).
Повторяют исходные движки на общей основе кита: рампы, огибающая ring, ряд Фурье и числа с зерном — dsp.py, фильтры sweep
и мягкий клип — sfx.py, маленькая комната — space.py. Bencho — правила Web Audio; cuelume — построчно scripts/sound.mjs.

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
import sfx as S, dsp as D, space as P

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'soft')
BENCHO = json.load(open(os.path.join(HERE, 'bencho.json')))
CUELUME = json.load(open(os.path.join(HERE, 'cuelume.json')))


# ── Bencho: голоса Web Audio ─────────────────────────────────────────────────
WAVE = {'sine': 'sine', 'triangle': 'tri', 'square': 'square', 'sawtooth': 'saw'}
FILTER = {'lowpass': 'lp', 'highpass': 'hp', 'bandpass': 'bp'}
def _q(kind, q): return q if kind == 'bandpass' else S.q_db(q)               # Web Audio: у lp/hp добротность в дБ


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
        f = D.ramp_exp(v['hz'], v['to'], t0, tg, t) if v.get('to') else np.full(len(t), float(v['hz']))
        if v.get('noise'):
            src = S.biquad_sweep(rng.uniform(-1, 1, len(t)), FILTER[v['noise']], f if v.get('to') else float(f[0]), _q(v['noise'], v.get('q', 1.0)), sr)
        else:
            src = D.fourier(WAVE[v.get('wave', 'sine')], np.cumsum(2 * np.pi * f / sr) - 2 * np.pi * f[0] / sr, f, sr)
        if v.get('cut'):
            src = S.biquad_sweep(src, 'lp', v['cut'], S.q_db(1.0), sr)
        g_peak, ta = v.get('gain', 0.05), min(v.get('atk', 4) / 1000, v['ms'] / 1000 * 0.6)
        rise = (1e-4 + (g_peak - 1e-4) * np.clip((t - t0) / ta, 0, 1)) if v.get('lin') else D.ramp_exp(1e-4, g_peak, t0, t0 + ta, t)
        g = np.where(t < t0 + ta, rise, D.ramp_exp(g_peak, 1e-4, t0 + ta, t1, t))
        out[i0:i1] += g * src
    return out


# ── cuelume: построчно scripts/sound.mjs ────────────────────────────────────
_K = CUELUME['constants']; _SR = CUELUME['sampleRate']; _PAD = 0.05


_CACHE = {}
def _assets():
    if not _CACHE:
        r = D.seeded(1)
        _CACHE.update(noise=np.array([2 * r() - 1 for _ in range(int(_K['NOISE_SECONDS'] * _SR))], np.float32).astype(np.float64),
                      rooms=[P.small_room_ir(s, _SR, _K['ROOM_SECONDS'], _K['ROOM_PREDELAY'], _K['ROOM_LOWPASS'], _K['ROOM_DECAY_DB'])
                             for s in _K['ROOM_SEEDS']])
    return _CACHE


def cue(theme, name, channel=0, emphasis='normal', step=0):
    """Сигнал cuelume, нажатие и отпускание, один канал — как scripts/sound.mjs: render(). emphasis — сила нажатия:
    subtle (тише, без верхних слоёв), normal, strong; step — шаг серии быстрых повторов (ноты идут вверх по walk)."""
    c = CUELUME['cues'][f'{theme}.{name}']; A = _assets()
    layers = c['variants'][f'{emphasis}.{step % len(c["walk"]) if c["walk"] else 0}']
    end = max(l.get('offset', 0) + l['attack'] + l['decay'] + _PAD for l in layers) + _K['ROOM_SECONDS'] + 0.05
    dry = np.zeros(int(math.ceil(end * _SR))); rand = D.seeded(D.seed_of(f'{theme}.{name}.{emphasis}.both.0'))
    for l in layers:
        start, n = int(round(l.get('offset', 0) * _SR)), int(round((l['attack'] + l['decay'] + _PAD) * _SR))
        n = min(n, len(dry) - start); t = np.arange(n) / _SR
        frm = l['frequency'] if l['kind'] == 'tone' else l['filterFrequency']
        noise_from = int(math.floor(rand() * len(A['noise'])))
        g = D.ring(t, l['peak'], l['attack'], l['decay'])
        if l.get('glideTo') is not None:
            gt = l['glideTime'] if l.get('glideTime') is not None else l['attack'] + l['decay']
            p = D.ramp_exp(frm, l['glideTo'], 0, gt, t)
        else: p = np.full(n, float(frm))
        if l['kind'] == 'tone':
            dry[start:start + n] += g * np.sin(np.cumsum(2 * np.pi * p / _SR))
        else:                                                                         # коэффициенты — раз в 32 отсчёта
            x = A['noise'][(noise_from + np.arange(n)) % len(A['noise'])]
            dry[start:start + n] += g * S.biquad_sweep(x, FILTER[l['filterType']], p, _q(l['filterType'], l.get('filterQ', 1)), _SR)
    gm, send = c['masterGain'] * _K['OUTPUT_GAIN'], _K['ROOM_SEND'] * c['room']
    wet = sg.fftconvolve(dry, A['rooms'][channel])[:len(dry)]
    return S.biquad_sweep((dry + wet * send) * gm, 'hp', _K['SUBSONIC_HZ'], S.q_db(-3), _SR)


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
