#!/usr/bin/env python3
"""space.py — пространство: настоящие помещения (свёртка с импульсами), алгоритмическая реверберация с режимами
и «эпохами», шиммер, пружина, пластина, гейт. Единая точка входа — space(x, 'пресет').

Настоящие помещения — импульсы, измеренные в реальных местах:
  MIT IR Survey (Traer, McDermott, PNAS 2016) — 271 обычное место: комнаты, ванные, кухни, офисы, классы, коридоры,
      бары, магазины, метро, машины, улицы, лес. Моно, 32 кГц.
  EchoThief (Chris Warren) — 115 мест с характером: лестницы, подземные переходы, тоннели, бетон брутализма,
      каньоны, пещеры, залы. Стерео, 44,1 кГц. Лицензия: только для своих работ (свёртка), файлы не раздавать.
  Файлы импульсов в плагин не кладутся: `python3 space.py ir-fetch` скачивает архивы у авторов и готовит библиотеку.

Алгоритмическая реверберация (сеть задержек с обратной связью, 8 линий, матрица Адамара, модуляция задержек,
частотно-зависимое затухание): режимы room, chamber, hall, concert_hall, cathedral, sanctuary, plate, ambience,
random_space, chorus_space, dirty_hall; эпохи '1970s' (узкая полоса, внутренняя частота 24 кГц, зерно),
'1980s' (32 кГц, лёгкое зерно), 'now' (чисто). Ориентир по характеру — классические цифровые ревербераторы
70–80-х и их современные эмуляции; это своя реализация, а не копия чужого алгоритма.

    python3 space.py ir-fetch [--from <папка с архивами>]   скачать и подготовить импульсы → sfx-library/ir
    python3 space.py ir-find <слова...>                      поиск импульса: «лестница бетон», «hall 2s bright»
    python3 space.py demo <код|файл> <папка>                 один звук во всех пространствах + лист спектрограмм
"""
import json, os, re, shutil, subprocess, sys, tempfile, unicodedata, zipfile
import numpy as np
from scipy import signal as sg
import sfx as S
import dsp as D

SR = S.SR


# ── анализ импульса ─────────────────────────────────────────────────────────
def _edc_db(h):
    e = np.cumsum((S.mono(h)**2)[::-1])[::-1]; return 10*np.log10(e/(e[0] + 1e-20) + 1e-20)


def _t30(h):
    L = _edc_db(h); a = np.argmax(L < -5); b = np.argmax(L < -35)
    if b <= a:                                                    # короткий динамический диапазон — по T20
        b = np.argmax(L < -25); return 3*(b - a)/SR if b > a else len(h)/SR
    return 2*(b - a)/SR


def analyze(h):
    """RT60 (по T30, метод Шрёдера) в полосах 125, 500, 2000, 8000 Гц и общий, EDT, C80 (ясность, дБ),
    задержка первого отражения, ширина стерео. h — импульс без прямого звука или с ним."""
    m = S.mono(h); out = {}
    for f in (125, 500, 2000, 8000):
        bp = sg.butter(2, [f/np.sqrt(2), min(f*np.sqrt(2), SR*0.45)], 'band', fs=SR, output='sos')
        out[f'rt_{f}'] = round(_t30(sg.sosfilt(bp, m)), 2)
    out['rt60'] = round(_t30(m), 2)
    L = _edc_db(m); out['edt'] = round(6*np.argmax(L < -10)/SR, 2)
    k = S.N(0.08); e = m**2; out['c80'] = round(float(10*np.log10(e[:k].sum()/(e[k:].sum() + 1e-20) + 1e-20)), 1)
    on = np.where(np.abs(m) > 0.1*np.abs(m).max())[0]; out['first_ms'] = round(on[0]/SR*1000, 1) if len(on) else 0.0
    out['bright'] = round(out['rt_8000']/max(out['rt_500'], 1e-3), 2)
    if h.ndim == 2:
        a, b = h[:, 0], h[:, 1]; out['corr'] = round(float(np.dot(a, b)/(np.linalg.norm(a)*np.linalg.norm(b) + 1e-12)), 2)
    out['dur'] = round(len(m)/SR, 2)
    return out


def _velvet(n_ms=12.0, density=1500, seed=0):
    """Бархатный шум: редкие ±1 импульсы. Свёртка с ним декоррелирует канал, почти не меняя тембр."""
    r = np.random.default_rng(seed); n = S.N(n_ms/1000); v = np.zeros(n)
    k = max(1, int(SR/density))
    for i in range(0, n, k): v[min(n - 1, i + r.integers(k))] = r.choice([-1, 1])*np.exp(-i/n*3)
    return v/np.sqrt((v**2).sum())


def prepare_ir(raw, keep_direct=False):
    """Импульс → готов к свёртке: прямой звук вырезан (иначе он дублирует сухой звук и даёт гребёнку),
    хвост обрезан там, где он тонет в шуме измерения, энергия нормирована, моно → стерео декорреляцией."""
    h = np.atleast_2d(raw.T).T if raw.ndim == 1 else raw.copy()
    m = S.mono(h); p = int(np.argmax(np.abs(m[:S.N(0.2)])))
    if not keep_direct:
        cut = p + S.N(0.0025); h = h[cut:]
        h[:S.N(0.001)] *= np.linspace(0, 1, S.N(0.001))[:, None]
    else:
        h = h[max(0, p - S.N(0.002)):]
    env = S.db(S.env(S.mono(h), 20)); floor = np.median(env[-max(S.N(0.2), len(env)//10):])
    above = np.where(env > floor + 6)[0]
    end = min(len(h), (above[-1] if len(above) else len(h)) + S.N(0.05))
    h = h[:end]; f = min(S.N(0.08), len(h)//4); h[-f:] *= np.linspace(1, 0, f)[:, None]
    if h.shape[1] == 1:
        v = _velvet(); hr = sg.fftconvolve(h[:, 0], v)[:len(h)]
        h = np.stack([h[:, 0], hr*np.sqrt((h[:, 0]**2).sum()/((hr**2).sum() + 1e-20))], 1)
    return h/np.sqrt((h**2).sum()/2)


# ── свёртка с импульсом ─────────────────────────────────────────────────────
def convolve(x, h, wet=-10.0, pre=0.0, decay=1.0, hp=150, lp=None, width=1.0, early=0.0, late=0.0, dry=True):
    """Реверберация свёрткой с импульсом h (массив или код из библиотеки ir).
    decay — множитель длины хвоста (0,5 — вдвое короче; больше 1,3 поднимает шум измерения),
    early/late — громкость ранних отражений (первые 80 мс) и хвоста в дБ, pre — пауза до эффекта, с."""
    if isinstance(h, str): h = ir(h)
    h = h.copy(); t = np.arange(len(h))/SR
    if decay != 1.0:
        rt = max(analyze(h)['rt60'], 0.05); h *= np.exp(-6.908*t*(1/decay - 1)/rt)[:, None]
    if early or late:
        g = np.where(t < 0.08, S.amp(early), S.amp(late)); w = S.N(0.01)
        h *= np.convolve(np.r_[np.full(w, g[0]), g, np.full(w, g[-1])], np.ones(w)/w, 'same')[w:w+len(g)][:, None]   # переход 10 мс
    if pre: h = np.concatenate([np.zeros((S.N(pre), 2)), h])
    src = S.stereo(x)
    w = np.stack([sg.fftconvolve(src[:, c], h[:, c]) for c in range(2)], 1)
    w = S.eq(w, *([('hp', hp)] if hp else []), *([('lp', lp)] if lp else []))
    w = S.width(w, width)*S.amp(wet)
    return w + S.pad(src, len(w)) if dry else w


# ── алгоритмическая реверберация (FDN) ──────────────────────────────────────
_DELAYS = np.array([1049, 1223, 1381, 1531, 1693, 1867, 2003, 2179])      # сэмплы при 48 кГц, size = 1 (22–45 мс)
_EARLY = {  # (мин мс, макс мс, число отражений) ранних отражений по типу помещения
    'room': (3, 35, 12), 'chamber': (5, 60, 14), 'hall': (12, 95, 10), 'church': (25, 150, 9)}
MODES = {
    'room':         dict(size=0.45, diff=0.70, early='room',    early_db=-3,  mod=(0.7, 3),   attack=0.2, bass=1.0, hf=9000),
    'chamber':      dict(size=0.70, diff=0.75, early='chamber', early_db=-5,  mod=(0.5, 4),   attack=0.3, bass=1.1, hf=8000),
    'hall':         dict(size=1.00, diff=0.75, early='hall',    early_db=-8,  mod=(0.4, 6),   attack=0.4, bass=1.2, hf=7000),
    'concert_hall': dict(size=1.40, diff=0.80, early='hall',    early_db=-9,  mod=(0.35, 8),  attack=0.6, bass=1.3, hf=6500),
    'cathedral':    dict(size=2.00, diff=0.80, early='church',  early_db=-12, mod=(0.25, 10), attack=0.8, bass=1.3, hf=5000),
    'sanctuary':    dict(size=2.40, diff=0.85, early='church',  early_db=-6,  mod=(0.2, 12),  attack=1.0, bass=1.4, hf=4500),
    'plate':        dict(size=0.60, diff=0.85, early=None,      early_db=None, mod=(0.9, 3),  attack=0.05, bass=0.8, hf=12000),
    'ambience':     dict(size=0.35, diff=0.60, early='room',    early_db=0,   mod=(0.6, 2),   attack=0.1, bass=1.0, hf=10000, late_db=-10),
    'random_space': dict(size=1.10, diff=0.70, early='hall',    early_db=-8,  mod=(0.25, 24), attack=0.4, bass=1.1, hf=7000, rnd=True),
    'chorus_space': dict(size=1.00, diff=0.75, early='hall',    early_db=-9,  mod=(1.1, 40),  attack=0.4, bass=1.0, hf=8000),
    'dirty_hall':   dict(size=1.00, diff=0.60, early='hall',    early_db=-8,  mod=(0.5, 10),  attack=0.3, bass=1.2, hf=5500, drive=8),
}
COLORS = {'1970s': dict(sr=24000, bw=7500, bits=10, drive=4, mod_rate=0.6),
          '1980s': dict(sr=32000, bw=11000, bits=12, drive=1.5, mod_rate=0.8),
          'now':   dict(sr=48000, bw=19000, bits=None, drive=0, mod_rate=1.0)}


def _hadamard(n):
    H = np.array([[1.0]])
    while H.shape[0] < n: H = np.block([[H, H], [H, -H]])
    return H/np.sqrt(n)


def _early_ir(kind, sr, seed=11):
    lo, hi, k = _EARLY[kind]; r = np.random.default_rng(seed); n = int(hi/1000*sr) + 2; h = np.zeros((n, 2))
    for i, t in enumerate(np.sort(r.uniform(lo, hi, k))):
        j = int(t/1000*sr); g = (lo/t)**0.7*r.choice([-1, 1]); pan = 0.5 + 0.4*(1 if i % 2 else -1)*r.random()
        h[j, 0] += g*np.sqrt(1 - pan); h[j, 1] += g*np.sqrt(pan)
    return h/np.sqrt((h**2).sum()/2 + 1e-20)


def _allpass(x, d, g):
    """All-pass Шрёдера с задержкой d сэмплов: размывает импульс, не меняя АЧХ."""
    b = np.zeros(d + 1); a = np.zeros(d + 1); b[0] = -g; b[d] = 1; a[0] = 1; a[d] = -g
    return sg.lfilter(b, a, x)


def _fdn(u, sr, rt60, size, hf, bass, mod_rate, mod_depth, rnd, seed=5):
    n = 8; d = np.maximum(np.round(_DELAYS*size*sr/48000).astype(int), 64); r = np.random.default_rng(seed)
    depth = mod_depth*sr/48000; B = int(d.min() - depth - 3); tail = int(rt60*1.3*sr)
    N = len(u) + tail; u = np.concatenate([u, np.zeros(tail)])
    g = 10**(-3*d/(rt60*sr)); gl = 10**(-3*d/(rt60*bass*sr))
    sos = []
    for i in range(n):
        lp = sg.butter(1, min(hf, sr*0.45), 'low', fs=sr, output='sos')[0]
        A = 10**(20*np.log10(gl[i]/g[i])/40); w0 = 2*np.pi*250/sr; c, s = np.cos(w0), np.sin(w0); al = s/2*np.sqrt(2); k2 = 2*np.sqrt(A)*al
        sh = np.array([A*((A+1)-(A-1)*c+k2), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-k2), (A+1)+(A-1)*c+k2, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-k2])
        sh = np.r_[sh[:3]/sh[3], 1, sh[4:]/sh[3]]
        sos.append(np.stack([lp, sh]))
    zi = [np.zeros((2, 2)) for _ in range(n)]
    H = _hadamard(n); bvec = r.choice([-1.0, 1.0], n)/np.sqrt(n)
    cL = np.array([1, -1, 1, -1, 1, -1, 1, -1])*r.uniform(0.7, 1, n); cR = np.array([1, 1, -1, -1, -1, 1, 1, -1])*r.uniform(0.7, 1, n)
    L = int(d.max() + 2*depth + B + 8); buf = np.zeros((L, n)); out = np.zeros((N, 2)); cols = np.arange(n)
    ph = r.uniform(0, 2*np.pi, n); rates = mod_rate*r.uniform(0.7, 1.3, n)
    if rnd:                                                       # случайная плавная модуляция («random space»)
        steps = int(N/sr*rates.max()*2) + 4
        knots = r.uniform(-1, 1, (steps, n)); kt = np.linspace(0, N, steps)
    for s0 in range(0, N, B):
        k = np.arange(s0, min(N, s0 + B)); m = len(k)
        if rnd: md = np.stack([np.interp(k, kt, knots[:, i]) for i in range(n)], 1)*depth
        else: md = np.sin(2*np.pi*rates[None, :]*k[:, None]/sr + ph[None, :])*depth
        pos = k[:, None] - d[None, :] - md - depth - 1
        i0 = np.floor(pos).astype(int); fr = pos - i0
        v = buf[i0 % L, cols]*(1 - fr) + buf[(i0 + 1) % L, cols]*fr
        f = np.empty_like(v)
        for i in range(n): f[:, i], zi[i] = sg.sosfilt(sos[i], v[:, i], zi=zi[i])
        f[np.abs(f) < 1e-30] = 0.0                                    # без субнормальных чисел: они медленные
        # einsum вместо @: матричное умножение numpy 2.0 через Accelerate на macOS даёт ложные предупреждения
        out[k, 0] = np.einsum('ij,j->i', f, cL); out[k, 1] = np.einsum('ij,j->i', f, cR)
        buf[k % L] = u[k][:, None]*bvec[None, :] + np.einsum('ij,jk->ik', f*g[None, :], H)
    if not np.isfinite(out).all(): raise FloatingPointError('сеть задержек неустойчива — проверь decay и bass')
    return out


_NORM = {}


def algo(x, mode='hall', color='now', decay=2.0, size=None, pre=0.015, hf=None, bass=None, mod=None, diffusion=None,
         early=None, wet=-10.0, width=1.0, dry=True, seed=5):
    """Алгоритмическая реверберация. mode — характер (MODES), color — эпоха ('1970s', '1980s', 'now'),
    decay — RT60 в секундах, size — масштаб задержек (больше — реже отражения, «крупнее»), hf — срез затухания верха (Гц),
    bass — множитель затухания низа (больше 1 — низ звучит дольше), mod — (частота Гц, глубина в сэмплах),
    diffusion 0…0,9 — плотность, early — уровень ранних отражений (дБ). Остальное — как в sfx.reverb."""
    P = dict(MODES[mode]); C = COLORS[color]
    size = size or P['size']; hf = min(hf or P['hf'], C['bw']); bass = bass or P['bass']
    rate, depth = mod or P['mod']; rate *= C['mod_rate']; diff = diffusion if diffusion is not None else P['diff']
    sr = C['sr']; src = S.mono(x)
    u = sg.resample_poly(src, sr//1000, 48) if sr != SR else src
    if pre: u = np.concatenate([np.zeros(int(pre*sr)), u])
    for dl, sc in ((142, 1), (107, 1), (379, 1), (277, 1)):          # входная диффузия: размывает атаку
        u = _allpass(u, max(8, int(dl*(0.6 + P['attack'])*sr/48000)), diff*0.85)
    key = (mode, color, round(decay, 2), round(size, 2), round(hf), round(bass, 2), rate, depth, round(diff, 2))
    if key not in _NORM:                                              # нормировка: энергия отклика сети = 1
        imp = np.zeros(int(0.01*sr)); imp[0] = 1
        for dl in (142, 107, 379, 277): imp = _allpass(np.r_[imp, np.zeros(int(0.02*sr))], max(8, int(dl*(0.6 + P['attack'])*sr/48000)), diff*0.85)
        hi = _fdn(imp, sr, decay, size, hf, bass, rate, depth, P.get('rnd', False), seed)
        _NORM[key] = 1/np.sqrt((hi**2).sum()/2 + 1e-20)
    late = _fdn(u, sr, decay, size, hf, bass, rate, depth, P.get('rnd', False), seed)*_NORM[key]
    late *= S.amp(P.get('late_db', 0))
    if P['early']:
        e = _early_ir(P['early'], sr); eu = np.concatenate([np.zeros(int(pre*sr)), sg.resample_poly(src, sr//1000, 48) if sr != SR else src])
        er = np.stack([sg.fftconvolve(eu, e[:, c]) for c in range(2)], 1)*S.amp(early if early is not None else P['early_db'])
        n = max(len(late), len(er)); late = S.pad(late, n) + S.pad(er, n)
    w = late
    if sr != SR: w = sg.resample_poly(w, 48, sr//1000, axis=0)
    w = S.eq(w, ('lp24', C['bw']), ('hp', 40))
    drive = C['drive'] + P.get('drive', 0)
    if drive: w = S.saturate(w, drive, 'tanh', mix=0.7)
    if C['bits']:
        pk = S.peak(w) + 1e-9; w = S.bitcrush(w/pk, C['bits'] + 2)*pk
    w = S.width(w, width)*S.amp(wet)
    return w + S.pad(S.stereo(x), len(w)) if dry else w


# ── шиммер, пружина, гейт ───────────────────────────────────────────────────
def shimmer(x, shift=12, feedback=0.55, passes=3, mode='hall', decay=3.5, color='now', wet=-8.0, dark=9000, dry=True):
    """Шиммер: транспозиция в петле обратной связи. Каждый проход хвост сдвигается на shift полутонов
    (+12 — октава вверх, классика Eno/Lanois; +7 — квинта; −12 — вниз, «орган») и снова уходит в реверберацию,
    поэтому хвост поднимается и светлеет со временем. dark срезает верх в петле: меньше алиасинга и «стекла»."""
    import morph as M
    cur = algo(x, mode, color, decay, wet=0, dry=False); total = cur.copy()
    for p in range(passes):
        cur = M.pitch(cur, shift, protect=0)*feedback
        if dark: cur = S.eq(cur, ('lp', dark))
        cur = algo(cur, mode, color, decay, pre=0.0, wet=0, dry=False)
        total = S.pad(total, len(cur)) + S.pad(cur, len(total))[:max(len(total), len(cur))]
    w = S.fade(total, 0, 400)*S.amp(wet)
    return w + S.pad(S.stereo(x), len(w)) if dry else w


_SPRING = {}


def spring_ir(decay=2.0, delay=0.032, stages=80, a=0.62, tone=4500, seed=3):
    """Импульс пружины: эхо через линию задержки, каждое проходит дисперсию (цепочка all-pass) —
    отсюда «пью» и металлический звон. Две пружины с чуть разной длиной дают стерео."""
    key = (decay, delay, stages, a, tone)
    if key in _SPRING: return _SPRING[key]
    n = S.N(decay*1.4); chans = []
    for c, dl in enumerate((delay, delay*1.083)):
        h = np.zeros(n); e = np.zeros(n); e[0] = 1.0; g = 10**(-3*dl/decay); k = S.N(dl); lp = sg.butter(1, tone, 'low', fs=SR, output='sos')
        for i in range(int(decay*1.4/dl)):
            e = np.r_[np.zeros(k), e[:-k]] if k < n else np.zeros(n)
            e = D.allpass_chain(e, stages//4, a); e = sg.sosfilt(lp, e)*g
            h += e
            if np.abs(e).max() < 1e-5: break
        chans.append(h)
    h = np.stack(chans, 1); h = S.eq(h, ('hp', 250))
    _SPRING[key] = h/np.sqrt((h**2).sum()/2); return _SPRING[key]


def spring(x, decay=2.0, delay=0.032, tone=4500, wet=-10.0, dry=True):
    """Пружинная реверберация (гитарный комбик, дабовые эхо, ретро): металлический, «капающий» хвост."""
    return convolve(x, spring_ir(decay, delay, tone=tone), wet, hp=200, dry=dry)


def gated(x, mode='plate', decay=1.8, hold=0.28, release=0.015, wet=-6.0, dry=True):
    """Гейт-реверберация 80-х: плотный хвост обрывается через hold секунд после конца звука."""
    w = algo(x, mode, '1980s', decay, wet=0, dry=False)
    e = S.db(S.env(S.pad(S.mono(x), len(w)), 5)); open_ = e > S.db(S.peak(x)) - 30
    idx = np.where(open_)[0]; g = np.zeros(len(w))
    if len(idx):
        last = np.maximum.accumulate(np.where(open_, np.arange(len(w)), -10**9))
        since = (np.arange(len(w)) - last)/SR
        g = np.clip(1 - (since - hold)/release, 0, 1); g[np.arange(len(w)) < idx[0]] = 0
    w = w*g[:, None]*S.amp(wet)
    return w + S.pad(S.stereo(x), len(w)) if dry else w


# ── библиотека импульсов ────────────────────────────────────────────────────
def small_room_ir(seed=3110, sr=None, seconds=0.25, predelay=0.008, lowpass=3500, decay_db=60):
    """Маленькая общая комната мягкого интерфейса (как у cuelume): плотная россыпь отражений из шума с зерном, первое через
    predelay, спад decay_db за seconds, глухие стены lowpass. Энергия импульса — 1. Каналы стерео — разные seed (3110, 5639)."""
    import dsp as D
    sr = sr or S.SR; r = D.seeded(seed); fall = (decay_db/20)*np.log(10); n = int(seconds*48000)
    refl = np.zeros(n, np.float32)
    for i in range(n):
        t = i/48000
        refl[i] = 0 if t < predelay else (2*r() - 1)*np.exp(-fall*t/seconds)
    refl = refl.astype(np.float64); scale = 1/np.sqrt(np.sum(refl**2)); imp = np.zeros(int(seconds*sr), np.float32)
    at = np.arange(n)/48000*sr; k = np.floor(at).astype(int); late = at - k
    for i in range(n):                                                  # отражения на сетку sr (при 48 кГц — по отсчёту)
        if k[i] < len(imp): imp[k[i]] += np.float32(refl[i]*scale*(1 - late[i]))
        if late[i] and k[i] + 1 < len(imp): imp[k[i] + 1] += np.float32(refl[i]*scale*late[i])
    return S.biquad_sweep(imp.astype(np.float64), 'lp', lowpass, q=S.q_db(-3), sr=sr)


def small_room(x, send=0.08, sr=None):
    """Посыл в маленькую общую комнату: стерео, −22 дБ по умолчанию. Результатам (успех, готово) — send вдвое больше."""
    from scipy.signal import fftconvolve
    m = S.mono(x) if np.ndim(x) == 2 else x
    wet = np.stack([fftconvolve(m, small_room_ir(s, sr))[:len(m)] for s in (3110, 5639)], 1)
    return (np.stack([m, m], 1) if np.ndim(x) == 1 else x) + wet*send


def _lib_root():
    import library as L
    return os.path.join(L.ROOT, 'ir')


def ir_catalog():
    p = os.path.join(_lib_root(), 'ir_catalog.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def ir(code):
    """Готовый импульс (стерео, без прямого звука, энергия 1) по коду библиотеки или пути к файлу."""
    if os.path.exists(code): return prepare_ir(S.load(code))
    cat = ir_catalog()
    if code not in cat:
        hits = [c for c in cat if c.startswith(code)]
        if len(hits) != 1: raise KeyError(f'{code}: {"нет такого импульса" if not hits else "неоднозначно: " + ", ".join(hits[:6])}'
                                          + ('' if cat else ' — библиотека импульсов не скачана: python3 space.py ir-fetch'))
        code = hits[0]
    p = os.path.join(_lib_root(), cat[code]['file'])
    if not os.path.exists(p): raise FileNotFoundError(f'{code}: файл импульса не скачан — python3 space.py ir-fetch')
    h = S.load(p)
    return h if h.ndim == 2 else S.stereo(h)


def ir_ready():
    """Скачаны ли импульсы (есть ли хотя бы один файл из каталога)."""
    cat = ir_catalog()
    return any(os.path.exists(os.path.join(_lib_root(), e['file'])) for e in list(cat.values())[:20])


SOURCES = {
    'mit': dict(url='https://mcdermottlab.mit.edu/Reverb/IRMAudio/Audio.zip', zip='mit_ir_survey.zip',
                license='MIT IR Survey, Traer и McDermott, PNAS 2016; в зеркалах указана CC BY 4.0, на странице проекта лицензия не указана — сослаться на статью',
                ship=False),
    'echothief': dict(url='https://www.echothief.com/wp-content/uploads/2024/07/EchoThiefImpulseResponseLibrary.zip',
                      zip='echothief.zip', license='EchoThief, Chris Warren: можно для своих работ (свёртка со звуками); иное — по согласованию с автором; не для обучения ИИ',
                      ship=False),
}
GROUPS = [  # (регулярка по имени, группа, русское описание) — первое совпадение побеждает
    (r'car\b|_car|train_|train$', 'vehicle', 'транспорт'), (r'shower|bathroom', 'bath', 'ванная'),
    (r'stair', 'stair', 'лестница'), (r'parking ?lot|parkinglot|ampitheater|amphitheater', 'outdoor', 'улица и природа'),
    (r'underpass|tunnel|underground|subway|garage|parking', 'tunnel', 'тоннель, переход, паркинг'),
    (r'church|cathedral|chapel|sanctuar|mission', 'church', 'церковь'),
    (r'office|classroom|clasroom|conference|meeting|lounge|computer|hallway|corridor|lobby|laundry|dorm|drama', 'office', 'офис, класс, коридор'),
    (r'hall|auditorium|theater|theatre|ballroom|venue|arena|gym|pool|atrium|mall|station|library|convention', 'hall', 'зал'),
    (r'forest|field|beach|canyon|cave|glacier|cliff|chasm|trail|park|outside|outdoor|street|creek|wash|slot|backyard|driveway|bridge|playground|skate|reservoir|path|nature|punchbowl', 'outdoor', 'улица и природа'),
    (r'bedroom|livingroom|living_room|kitchen|pantry|diningroom|foyer|porch|basement|cabin|babysroom', 'home', 'жилая комната'),
    (r'bar|pub|restaurant|cafe|coffee|pizzeria|sandwich|samdwich|food|market|store|shop|parlor|gallery|dry ?clean|bookstore', 'public', 'кафе, магазин'),
]


def _group(name):
    n = unicodedata.normalize('NFC', name).lower()
    for pat, g, _ in GROUPS:
        if re.search(pat, n): return g
    return 'space'


def ir_fetch(from_dir=None, dest=None, sources=('mit', 'echothief')):
    """Скачать архивы у авторов (или взять из from_dir), подготовить импульсы и каталог в sfx-library/ir.
    Файлы распаковываются во временную папку и только читаются."""
    dest = dest or _lib_root(); os.makedirs(dest, exist_ok=True); cat = ir_catalog(); n_new = 0
    known = {(e['origin'], e['source']): c for c, e in cat.items()}   # каталог из скилла: коды остаются прежними
    for src in sources:
        info = SOURCES[src]; zp = os.path.join(from_dir, info['zip']) if from_dir else None
        cache = os.path.join(dest, '_download'); os.makedirs(cache, exist_ok=True)
        if not (zp and os.path.exists(zp)):
            zp = os.path.join(cache, info['zip'])
            if not os.path.exists(zp):
                print('скачиваю', info['url']); subprocess.run(['curl', '-sS', '-L', '--max-time', '600', '-o', zp, info['url']], check=True)
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(zp) as z:
                for m in z.namelist():
                    if m.lower().endswith('.wav') and '__macosx' not in m.lower() and '..' not in m: z.extract(m, tmp)
            for root, _, files in os.walk(tmp):
                for f in sorted(files):
                    if not f.lower().endswith('.wav'): continue
                    base = re.sub(r'^h\d+_', '', os.path.splitext(f)[0]); base = re.sub(r'_\d*txt?s?$', '', base)
                    cat_name = os.path.basename(root) if src == 'echothief' else ''
                    old = known.get((src, f))
                    if old and os.path.exists(os.path.join(dest, cat[old]['file'])): continue
                    try: h = prepare_ir(S.load(os.path.join(root, f)))
                    except Exception as e: print('  пропуск', f, e); continue
                    a = analyze(h); g = _group(base + ' ' + cat_name)
                    if src == 'echothief' and cat_name.lower() in ('stairwells',): g = 'stair'
                    if src == 'echothief' and cat_name.lower() in ('underpasses', 'underground'): g = 'tunnel'
                    if src == 'echothief' and cat_name.lower() == 'nature': g = 'outdoor'
                    if old: code, g = old, cat[old]['group']
                    else:
                        k = 1
                        while f'ir_{g}_{k:03d}' in cat: k += 1
                        code = f'ir_{g}_{k:03d}'
                    rel = f'{g}/{code}.flac'
                    os.makedirs(os.path.join(dest, g), exist_ok=True); S.save(os.path.join(dest, rel), S.normalize(h, peak_db=-1, tp=None))
                    cat[code] = dict(source=f, origin=src, name=re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', base).replace('_', ' '),
                                     group=g, file=rel, license=info['license'], ship=info['ship'], **a)
                    n_new += 1
    json.dump(cat, open(os.path.join(dest, 'ir_catalog.json'), 'w'), ensure_ascii=False, indent=1, sort_keys=True)
    write_ir_md(cat, dest)
    print(f'→ {dest}: {len(cat)} импульсов (новых {n_new})')
    return cat


GROUP_RU = {g: ru for _, g, ru in GROUPS}; GROUP_RU['space'] = 'прочее'
_IR_ALIASES = {'лестница': 'stair', 'бетон': 'stair', 'тоннель': 'tunnel', 'переход': 'tunnel', 'паркинг': 'tunnel',
               'церковь': 'church', 'собор': 'church', 'зал': 'hall', 'улица': 'outdoor', 'лес': 'outdoor', 'природа': 'outdoor',
               'пещера': 'cave', 'каньон': 'canyon', 'комната': 'home', 'кухня': 'kitchen', 'ванная': 'bath', 'машина': 'vehicle',
               'офис': 'office', 'класс': 'classroom', 'коридор': 'hallway', 'кафе': 'public', 'бар': 'bar', 'магазин': 'public',
               'короткий': 'short', 'длинный': 'long', 'яркий': 'bright', 'тёмный': 'dark', 'темный': 'dark'}


def ir_find(q, n=10, cat=None):
    """Поиск импульса: слова группы и названия места, а также 'short' (RT60 < 0,6 с), 'long' (> 2 с), '2s' (около 2 с),
    'bright' (верх затухает не быстрее середины), 'dark'. Русские слова тоже: «лестница бетон», «собор длинный»."""
    cat = ir_catalog() if cat is None else cat; res = []
    terms = [_IR_ALIASES.get(w, w) for w in re.split(r'[\s,]+', q.lower()) if w]
    for code, e in cat.items():
        sc = 0
        for t in terms:
            m = re.match(r'^(\d+(?:[.,]\d+)?)s$', t)
            if m: sc += 2 - min(2, abs(e['rt60'] - float(m.group(1).replace(',', '.'))))
            elif t == 'short': sc += e['rt60'] < 0.6
            elif t == 'long': sc += e['rt60'] > 2
            elif t == 'bright': sc += e['bright'] >= 0.8
            elif t == 'dark': sc += e['bright'] < 0.5
            elif t == e['group']: sc += 2
            elif t in e['name'].lower() or t in code: sc += 1
        if sc > 0: res.append((sc, code))
    return [c for _, c in sorted(res, key=lambda r: (-r[0], r[1]))[:n]]


def write_ir_md(cat, dest):
    lines = ['# Импульсы помещений', '', 'Собирается командой `python3 kit/space.py ir-fetch`. RT60 — время спада на 60 дБ (по T30), '
             'яркость — RT60 на 8 кГц к RT60 на 500 Гц, C80 — ясность в дБ (больше — суше и разборчивее).', '',
             '| Группа | Что это | Импульсов |', '|---|---|---|']
    for g in sorted({e['group'] for e in cat.values()}):
        lines.append(f"| `{g}` | {GROUP_RU.get(g, g)} | {sum(1 for e in cat.values() if e['group'] == g)} |")
    lines += ['', 'Источники и права — поле `license` в `ir_catalog.json`; файлы импульсов не раздавать, только использовать в своих работах.', '']
    for g in sorted({e['group'] for e in cat.values()}):
        lines += [f'## {g} — {GROUP_RU.get(g, g)}', '', '| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |', '|---|---|---|---|---|---|---|']
        for c, e in sorted((c, e) for c, e in cat.items() if e['group'] == g):
            lines.append(f"| `{c}` | {e['name']} | {e['rt60']} | {e['rt_125']} / {e['rt_500']} / {e['rt_2000']} / {e['rt_8000']} | {e['c80']} | {e['bright']} | {e['origin']} |")
        lines.append('')
    open(os.path.join(dest, 'IR_CATALOG.md'), 'w').write('\n'.join(lines))


# ── пресеты пространства ────────────────────────────────────────────────────
PRESETS = {  # имя → (функция, параметры). Уровень wet — относительно сухого звука
    'dry':            ('none', {}),
    'ui_air':         ('algo', dict(mode='ambience', decay=0.35, wet=-20)),
    'small_room':     ('algo', dict(mode='room', decay=0.45, wet=-16)),
    'studio_room':    ('algo', dict(mode='room', decay=0.7, wet=-14, hf=11000)),
    'chamber_70s':    ('algo', dict(mode='chamber', color='1970s', decay=1.4, wet=-12)),
    'hall_80s':       ('algo', dict(mode='hall', color='1980s', decay=2.2, wet=-11, pre=0.025)),
    'concert_hall':   ('algo', dict(mode='concert_hall', decay=2.6, wet=-11, pre=0.03)),
    'cathedral':      ('algo', dict(mode='cathedral', decay=5.0, wet=-10, pre=0.04)),
    'sanctuary':      ('algo', dict(mode='sanctuary', decay=6.5, wet=-9, pre=0.05)),
    'plate_bright':   ('algo', dict(mode='plate', decay=1.8, wet=-12, pre=0.01)),
    'plate_dark_70s': ('algo', dict(mode='plate', color='1970s', decay=2.4, wet=-11)),
    'chorus_space':   ('algo', dict(mode='chorus_space', decay=3.0, wet=-11)),
    'random_space':   ('algo', dict(mode='random_space', decay=3.5, wet=-11)),
    'dirty_hall':     ('algo', dict(mode='dirty_hall', color='1970s', decay=2.5, wet=-10)),
    'shimmer_octave': ('shimmer', dict(shift=12, decay=4.0, wet=-9)),
    'shimmer_fifth':  ('shimmer', dict(shift=7, decay=3.5, wet=-10)),
    'shimmer_down':   ('shimmer', dict(shift=-12, decay=4.0, wet=-10, dark=6000)),
    'spring_vintage': ('spring', dict(decay=2.2, wet=-11)),
    'gated_80s':      ('gated', dict(decay=1.8, hold=0.28, wet=-6)),
}


def trim_tail(y, floor=-80.0):
    """Отрезать хвост, где эффект ушёл ниже floor дБ от пика (шиммер и длинные залы дают десятки секунд тишины)."""
    e = S.db(S.env(S.mono(y), 20)); idx = np.where(e > e.max() + floor)[0]
    if not len(idx): return y
    end = min(len(y), idx[-1] + S.N(0.05)); return S.fade(y[:end], 0, 50)


def space(x, preset='small_room', wet=None, dry=True, **kw):
    """Единая точка входа: пресет (PRESETS), 'ir:<код>' или 'ir:<слова поиска>' — настоящее помещение из библиотеки
    импульсов. wet переопределяет уровень эффекта. decay_scale — множитель длины хвоста (темп ролика: быстрый 0,7,
    медленный 1,3). Возвращает сухой звук + эффект (или только эффект при dry=False)."""
    ds = kw.pop('decay_scale', 1.0)
    if preset.startswith('ir:'):
        q = preset[3:]; code = q if q in ir_catalog() else (ir_find(q, 1) or [None])[0]
        if code is None: raise KeyError(f'импульс не найден: {q}')
        kw.setdefault('decay', ds)
        return trim_tail(convolve(x, code, -10 if wet is None else wet, dry=dry, **kw))
    kind, p = PRESETS[preset]; p = dict(p); p.update(kw)
    if wet is not None: p['wet'] = wet
    if 'decay' in p: p['decay'] = p['decay']*ds
    if kind == 'none': return S.stereo(x) if dry else S.stereo(x)*0
    fn = {'algo': algo, 'shimmer': shimmer, 'spring': spring, 'gated': gated}[kind]
    return trim_tail(fn(x, dry=dry, **p))


# ── демо ────────────────────────────────────────────────────────────────────
def demo(src, out):
    import mixer as X
    x = X.load(src); os.makedirs(out, exist_ok=True); items = {'00_сухо': S.stereo(x)}
    for name in PRESETS:
        if name != 'dry': items[name] = space(x, name)
    cat = ir_catalog() if ir_ready() else {}
    if not cat: print('импульсы реальных мест не скачаны — пропускаю их (python3 space.py ir-fetch)')
    for q in ('bath', 'stair', 'tunnel', 'church', 'hall 2s', 'outdoor canyon', 'vehicle', 'home'):
        r = ir_find(q, 1, cat)
        if r: items[f'ir_{q.replace(" ", "_")}_{r[0]}'] = space(x, 'ir:' + r[0])
    for k, v in items.items(): S.save(os.path.join(out, k + '.wav'), S.normalize(v, peak_db=-1, tp=-1))
    return items


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'ir-fetch':
        ir_fetch(a[a.index('--from')+1] if '--from' in a else None)
    elif a and a[0] == 'ir-find':
        cat = ir_catalog()
        for c in ir_find(' '.join(a[1:]), 12, cat):
            e = cat[c]; print(f"{c:16} RT60 {e['rt60']:5.2f} с  ярк {e['bright']:4.2f}  C80 {e['c80']:5.1f}  {GROUP_RU.get(e['group'])}: {e['name']}")
    elif len(a) == 3 and a[0] == 'demo':
        it = demo(a[1], a[2]); print('→', a[2], len(it), 'файлов')
    else:
        print(__doc__)
