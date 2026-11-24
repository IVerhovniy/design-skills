#!/usr/bin/env python3
"""dsp.py — ядро обработки для synth.py, morph.py и mixer.py.

Осцилляторы без алиасинга (PolyBLEP), фазовые искажения (Casio CZ), FM с обратной связью,
унисон с аналоговым дрейфом, огибающие с кривизной, LFO, модулируемые фильтры (ZDF-SVF,
лестничный с насыщением), резонатор, дисперсия (цепочка all-pass), фейзер, сдвиг частоты,
модулируемая задержка, эффект Доплера, чебышёвские гармоники, кубическое чтение с дробной позиции.

Любой параметр, который может меняться во времени, принимает число или массив длины сигнала.
Частоты принимают Гц или ноту: 'A1', 'C#3', 'Eb2'.
"""
import math
import numpy as np
from scipy import signal as sg
import sfx as S

SR = S.SR
TAU = 2*np.pi
_NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(f):
    """'A4' → 440, 'C#2', 'Eb1'; число возвращается как есть."""
    if isinstance(f, str):
        n = _NOTE[f[0].upper()]; r = f[1:]
        while r and r[0] in '#b':
            n += 1 if r[0] == '#' else -1; r = r[1:]
        return 440*2**((n + 12*(int(r or 4)+1) - 69)/12)                # без октавы — четвёртая
    return f


def midi(f): return 69 + 12*np.log2(np.asarray(f, float)/440)
def st_ratio(st): return 2**(np.asarray(st, float)/12)
def cents_ratio(c): return 2**(np.asarray(c, float)/1200)


def arr(v, n):
    """Параметр → массив длины n (число растягивается, массив подгоняется интерполяцией)."""
    v = np.asarray(v, float)
    if v.ndim == 0: return np.full(n, float(v))
    if len(v) == n: return v
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(v)), v)


# ── огибающие и модуляция ───────────────────────────────────────────────────
def _shape(p, c):
    """Кривизна сегмента: c=0 линейно, c<0 — быстрый старт (как RC-цепь), c>0 — медленный старт."""
    if abs(c) < 1e-3: return p
    return (np.exp(c*p)-1)/(np.exp(c)-1)


def env(segments, start=0.0, dur=None):
    """Многосегментная огибающая: segments = [(длительность, цель, кривизна), ...].
    Пример удара: env([(0.002, 1, 0), (0.4, 0, -6)]). dur — добить последним значением."""
    out = []; v = start
    for d, target, c in segments:
        k = max(1, S.N(d)); p = np.arange(1, k+1)/k
        out.append(v + (target - v)*_shape(p, c)); v = target
    y = np.concatenate(out) if out else np.zeros(0)
    if dur is not None: y = S.pad(y, S.N(dur))[:S.N(dur)] if len(y) >= S.N(dur) else np.concatenate([y, np.full(S.N(dur)-len(y), v)])
    return y


def adsr(dur, a=0.005, d=0.25, s=0.6, r=0.4, hold=None, ca=-1.5, cd=-5, cr=-5):
    """ADSR с аналоговыми кривыми. hold — сколько держать до отпускания (по умолчанию dur − r)."""
    hold = (dur - r) if hold is None else hold
    seg = [(a, 1, ca), (d, s, cd)]
    sus = max(0.0, hold - a - d)
    if sus: seg.append((sus, s, 0))
    seg.append((r, 0, cr))
    return env(seg, dur=dur)


def lfo(dur, rate=5.0, shape='sine', depth=1.0, phase=0.0, seed=None):
    """LFO −depth…+depth. shape: sine, tri, saw, square, sh (случайные ступени), smooth (плавный случайный)."""
    n = S.N(dur); ph = (np.cumsum(arr(rate, n))/SR + phase) % 1
    if shape == 'sine': y = np.sin(TAU*ph)
    elif shape == 'tri': y = 1 - 4*np.abs(ph - 0.5)
    elif shape == 'saw': y = 2*ph - 1
    elif shape == 'square': y = np.where(ph < 0.5, 1.0, -1.0)
    else:
        r = np.random.default_rng(seed); steps = np.concatenate([[0], np.cumsum(np.diff(ph) < 0)])
        vals = r.uniform(-1, 1, int(steps[-1]) + 2)
        if shape == 'sh': y = vals[steps]
        else: y = np.interp(steps + ph, np.arange(len(vals)), vals)
    return y*depth


def drift(n, cents=4.0, rate=0.4, seed=None):
    """Аналоговый дрейф высоты: плавное случайное отклонение ±cents с характерной частотой rate."""
    r = np.random.default_rng(seed); k = max(4, int(n/SR*rate) + 4)
    pts = r.standard_normal(k)
    y = sg.resample(pts, n) if n > k else np.interp(np.arange(n), np.linspace(0, n, k), pts)
    return y/(np.std(y)+1e-9)*cents/2


# ── осцилляторы ─────────────────────────────────────────────────────────────
def phasor(f, n, phase0=0.0):
    """Фаза в циклах [0,1) и приращение dt для частоты f (число, нота или массив)."""
    f = arr(hz(f) if isinstance(f, str) else f, n); dt = f/SR
    return (np.cumsum(dt) - dt[0] + phase0) % 1, dt


def ramp_exp(v0, v1, t0, t1, t):
    """Экспоненциальная рампа Web Audio: v0·(v1/v0)^((t−t0)/(t1−t0)) на [t0, t1], до — v0, после — v1. Частота и громкость
    идут по ней ровно для слуха: равные доли времени — равные интервалы и децибелы."""
    k = np.clip((np.asarray(t, float) - t0)/max(t1 - t0, 1e-12), 0, 1)
    return v0*(v1/v0)**k


def ring(t, peak, attack, decay):
    """Огибающая мягкого звука: линейная атака до peak за attack с, затем экспонентой −60 дБ за decay с (как у cuelume).
    decay — «время до тишины», понятнее кривизны сегмента."""
    t = np.asarray(t, float)
    return np.where(t < 0, 0.0, np.where(t < attack, peak*t/max(attack, 1e-12), peak*np.exp((attack - t)*3*np.log(10)/decay)))


def _fourier_coef(kind, n):
    if kind == 'tri': return 8*np.sin(n*np.pi/2)/(np.pi*n)**2
    if kind == 'square': return 2/(n*np.pi)*(1 - (-1)**n)
    return (-1)**(n + 1)*2/(n*np.pi)                                    # saw


_FOURIER_NORM = {}
def fourier(kind, phase, f, sr=None):
    """Форма по точному ряду Фурье (как встроенные формы Web Audio): гармоники только ниже Найквиста по мгновенной частоте,
    пик нормирован по полному ряду (2048 гармоник). Чище polyBLEP для коротких звуков; phase — радианы, f — Гц по отсчётам."""
    sr = sr or SR; f = np.broadcast_to(np.asarray(f, float), np.shape(phase))
    if kind == 'sine': return np.sin(phase)
    if kind not in _FOURIER_NORM:
        ph = np.linspace(0, TAU, 8192, endpoint=False)
        _FOURIER_NORM[kind] = float(np.abs(sum(_fourier_coef(kind, n)*np.sin(n*ph) for n in range(1, 2049) if _fourier_coef(kind, n))).max())
    out = np.zeros(np.shape(phase))
    for n in range(1, int(sr/2/max(float(np.min(f)), 1)) + 1):
        b = _fourier_coef(kind, n)
        if b: out += b*np.sin(n*phase)*(n*f < sr/2)
    return out/_FOURIER_NORM[kind]


def seeded(seed):
    """Генератор чисел с зерном (mulberry32, как у cuelume): одно зерно — одни числа в Python и в JS."""
    i32 = lambda v: ((v & 0xFFFFFFFF) ^ 0x80000000) - 0x80000000
    imul = lambda a, b: i32((a & 0xFFFFFFFF)*(b & 0xFFFFFFFF))
    state = seed & 0xFFFFFFFF
    def rand():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        m = imul(i32(state ^ (state >> 15)), i32(1 | state))
        m = i32((m + imul(i32(m ^ ((m & 0xFFFFFFFF) >> 7)), i32(61 | m))) ^ m)
        return ((m ^ ((m & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF)/2**32
    return rand


def seed_of(text):
    """Зерно из строки (FNV-1a, как у cuelume)."""
    h = 2166136261
    for ch in text: h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h - (1 << 32) if h & 0x80000000 else h


def _blep(t, dt):
    y = np.zeros_like(t); a = t < dt; b = t > 1 - dt
    x = t[a]/dt[a]; y[a] = x + x - x*x - 1
    x = (t[b] - 1)/dt[b]; y[b] = x*x + x + x + 1
    return y


def osc(f, dur, shape='saw', pw=0.5, phase0=None, seed=None, os=2):
    """Осциллятор без алиасинга: sine, saw, square (pw — скважность, можно массивом), tri, noise.
    PolyBLEP плюс передискретизация ×os: на высоких нотах зеркальные частоты ниже −60 дБ."""
    n = S.N(dur)
    if shape == 'noise': return np.random.default_rng(seed).uniform(-1, 1, n)
    ph0 = np.random.default_rng(seed).random() if phase0 is None else phase0
    if shape == 'sine':
        t, _ = phasor(f, n, ph0); return np.sin(TAU*t)
    m = n*os; fo = arr(hz(f) if isinstance(f, str) else f, n)
    fo = np.interp(np.arange(m)/os, np.arange(n), fo)/os           # та же частота на сетке ×os
    t, dt = phasor(fo, m, ph0)
    if shape == 'saw': y = 2*t - 1 - _blep(t, dt)
    elif shape == 'tri': y = 1 - 4*np.abs(t - 0.5)                  # гармоники треугольника падают на 12 дБ/окт: хватает ×os
    else:
        pwo = np.interp(np.arange(m)/os, np.arange(n), arr(pw, n))
        y = np.where(t < pwo, 1.0, -1.0) + _blep(t, dt) - _blep((t - pwo) % 1, dt)
        if shape != 'square': raise ValueError(shape)
    return sg.resample_poly(y, 1, os)[:n] if os > 1 else y


def unison(f, dur, shape='saw', voices=7, detune=25.0, spread=0.8, drift_c=3.0, seed=1):
    """Суперсо-стек: voices голосов с расстройкой ±detune центов, разведённых по стерео, с дрейфом. → (n, 2)."""
    n = S.N(dur); r = np.random.default_rng(seed); base = arr(hz(f), n)
    out = np.zeros((n, 2))
    offs = np.linspace(-1, 1, voices) if voices > 1 else np.zeros(1)
    for i, o in enumerate(offs):
        fi = base*cents_ratio(o*detune + drift(n, drift_c, 0.3, seed=seed*100+i))
        v = osc(fi, dur, shape, phase0=r.random())
        p = o*spread; th = (p+1)*np.pi/4
        g = 1.0 if abs(o) < 1e-9 else 0.8
        out[:, 0] += v*np.cos(th)*g; out[:, 1] += v*np.sin(th)*g
    return out/np.sqrt(voices)


def pd(f, dur, dcw=0.5, shape='saw', seed=None):
    """Фазовые искажения (Casio CZ): косинус читается по изломанной фазе. dcw 0…1 (можно огибающей) —
    глубина искажения, работает как фильтр. shape: saw, square, pulse, reso_saw, reso_tri, reso_trap."""
    n = S.N(dur); t, dt = phasor(f, n, 0.0 if seed is None else np.random.default_rng(seed).random())
    d = np.clip(arr(dcw, n), 0, 0.995)
    if shape == 'saw':
        m = 0.5 - 0.5*d; psi = np.where(t < m, 0.5*t/np.maximum(m, 1e-4), 0.5 + 0.5*(t - m)/(1 - m))
        return np.cos(TAU*psi)
    if shape in ('square', 'pulse'):
        half = t >= 0.5 if shape == 'square' else np.zeros(n, bool)
        p = ((t % 0.5)/0.5) if shape == 'square' else t
        q = np.minimum(1.0, p/np.maximum(1 - d, 1e-3))
        psi = (0.5*q + 0.5*half) if shape == 'square' else q
        return np.cos(TAU*psi)
    k = 1 + d*15                                                    # резонансная «форманта»
    car = np.cos(TAU*((t*k) % 1))
    if shape == 'reso_saw':
        return 0.8*((1 - t)*(car - 1) + 0.5)                       # окно спадает к концу периода: разрыва нет
    w = 1 - np.abs(2*t - 1) if shape == 'reso_tri' else np.clip(2*(1 - t), 0, 1)
    return w*(car - 1)/2 + 0.5*w - 0.25


def fm(f, dur, ratio=2.0, index=3.0, fb=0.0, carrier_ratio=1.0, mod2=None):
    """FM (фазовая модуляция, как в DX7): несущая f·carrier_ratio, модулятор f·ratio с индексом index
    (число или огибающая). fb — обратная связь модулятора (0…1,5: от чистого к пиле и шуму).
    mod2=(ratio, index) — второй модулятор последовательно (стек 3→2→1)."""
    n = S.N(dur); base = arr(hz(f), n)
    pm = np.cumsum(base*ratio)/SR*TAU
    if mod2:
        r2, i2 = mod2; pm = pm + arr(i2, n)*np.sin(np.cumsum(base*r2)/SR*TAU)
    if fb:
        m = np.empty(n); y1 = y2 = 0.0; fbv = arr(fb, n)
        for i, (p, k) in enumerate(zip(pm.tolist(), fbv.tolist())):
            v = math.sin(p + k*(y1 + y2)*0.5); y2, y1 = y1, v; m[i] = v
    else:
        m = np.sin(pm)
    return np.sin(np.cumsum(base*carrier_ratio)/SR*TAU + arr(index, n)*m)


# ── фильтры с модуляцией ────────────────────────────────────────────────────
def _g(fc, n):
    fc = np.clip(arr(fc, n), 5, SR*0.49); return np.tan(np.pi*fc/SR)


def svf(x, fc, res=0.2, mode='lp', drive=0.0):
    """ZDF-SVF (Zavalishin / Simper): срез fc и резонанс res 0…1 можно менять каждый сэмпл без щелчков.
    mode: lp, bp, hp, notch, peak, bpn (полоса с нормированным пиком). drive>0 — насыщение в контуре."""
    if x.ndim == 2: return np.stack([svf(x[:, c], fc, res, mode, drive) for c in range(2)], 1)
    n = len(x); g = _g(fc, n); k = 1.414*(1 - np.clip(arr(res, n), 0, 0.995)) + 0.01
    a1 = 1/(1 + g*(g + k)); a2 = g*a1; a3 = g*a2
    out = np.empty(n); ic1 = ic2 = 0.0; dr = float(drive)
    sel = {'lp': 0, 'bp': 1, 'hp': 2, 'notch': 3, 'peak': 4, 'bpn': 5}[mode]
    for i, (v0, A1, A2, A3, K) in enumerate(zip(x.tolist(), a1.tolist(), a2.tolist(), a3.tolist(), k.tolist())):
        v3 = v0 - ic2; v1 = A1*ic1 + A2*v3; v2 = ic2 + A2*ic1 + A3*v3
        ic1 = 2*v1 - ic1; ic2 = 2*v2 - ic2
        if dr: ic1 = math.tanh(ic1*dr)/dr
        out[i] = (v2, v1, v0 - K*v1 - v2, v0 - K*v1, v0 - K*v1 - 2*v2, K*v1)[sel]
    return out


def ladder(x, fc, res=0.3, drive=1.0, comp=0.5):
    """Лестничный фильтр 24 дБ/окт (ZDF, четыре однополюсника с общей обратной связью) с насыщением на входе.
    res 0…1 (при ~0,95 самовозбуждается), drive — нагрузка каскада, comp — компенсация провала низа от резонанса."""
    if x.ndim == 2: return np.stack([ladder(x[:, c], fc, res, drive, comp) for c in range(2)], 1)
    n = len(x); g = _g(fc, n); G = g/(1 + g); B = 1/(1 + g); kk = 4*np.clip(arr(res, n), 0, 1.05)
    s1 = s2 = s3 = s4 = 0.0; out = np.empty(n); dr = max(float(drive), 1e-3)
    for i, (v0, Gi, Bi, K) in enumerate(zip(x.tolist(), G.tolist(), B.tolist(), kk.tolist())):
        G2 = Gi*Gi; G4 = G2*G2
        sig = G2*Gi*Bi*s1 + G2*Bi*s2 + Gi*Bi*s3 + Bi*s4
        y4 = (G4*v0*(1 + comp*K) + sig)/(1 + K*G4)
        u = math.tanh(dr*(v0*(1 + comp*K) - K*y4))/dr
        v = (u - s1)*Gi; y1 = v + s1; s1 = y1 + v
        v = (y1 - s2)*Gi; y2 = v + s2; s2 = y2 + v
        v = (y2 - s3)*Gi; y3 = v + s3; s3 = y3 + v
        v = (y3 - s4)*Gi; y = v + s4; s4 = y + v
        out[i] = y
    return out


def onepole(x, fc, mode='lp'):
    """Однополюсный фильтр 6 дБ/окт с модулируемым срезом (воздушное поглощение, мягкие тона)."""
    if x.ndim == 2: return np.stack([onepole(x[:, c], fc, mode) for c in range(2)], 1)
    n = len(x); G = _g(fc, n); G = G/(1 + G); s = 0.0; out = np.empty(n)
    for i, (v0, Gi) in enumerate(zip(x.tolist(), G.tolist())):
        v = (v0 - s)*Gi; y = v + s; s = y + v; out[i] = y
    return out if mode == 'lp' else x - out


def resonator(x, f, fb=0.985, damp=0.25, mix=1.0):
    """Гребёнчатый резонатор (струна Карплуса–Стронга): любой шум или удар начинает звучать нотой f.
    fb — длина звона (0,9 коротко … 0,999 долго), damp — потемнение повторов. f можно менять во времени."""
    if x.ndim == 2: return np.stack([resonator(x[:, c], f, fb, damp, mix) for c in range(2)], 1)
    n = len(x); d = SR/np.clip(arr(hz(f) if isinstance(f, str) else f, n), 20, SR/4)
    L = int(d.max()) + 4; buf = [0.0]*L; w = 0; lp = 0.0; out = np.empty(n); a = float(damp)
    for i, (v0, di) in enumerate(zip(x.tolist(), d.tolist())):
        r = w - di; ri = int(np.floor(r)); fr = r - ri
        y = buf[ri % L]*(1 - fr) + buf[(ri + 1) % L]*fr
        lp = (1 - a)*y + a*lp
        buf[w % L] = v0 + fb*lp; w += 1; out[i] = y
    return x*(1 - mix) + out*mix


def allpass_chain(x, stages=48, a=-0.6):
    """Дисперсия: цепочка all-pass фильтров задерживает частоты по-разному. Импульс превращается в «пью»
    (лазер, пружина, звон металла), удар — в тягучий звон. a −0,95…0,95: знак и близость к ±1 — характер."""
    y = x
    for _ in range(stages): y = sg.lfilter([a, 1], [1, a], y, axis=0)
    return y


def phaser(x, rate=0.3, depth=0.8, center=900, stages=6, fb=0.5, mix=0.5):
    """Фейзер: модулируемые all-pass каскады с обратной связью дают плывущие провалы в спектре."""
    if x.ndim == 2: return np.stack([phaser(x[:, c], rate, depth, center, stages, fb, mix) for c in range(2)], 1)
    n = len(x); f = center*2**(lfo(n/SR, rate, 'sine', depth*2.5))
    g = np.tan(np.pi*np.clip(f, 20, SR*0.45)/SR); A = (g - 1)/(g + 1)
    st = [0.0]*stages; last = 0.0; out = np.empty(n)
    for i, (v0, a) in enumerate(zip(x.tolist(), A.tolist())):
        v = v0 + fb*last
        for k in range(stages):
            y = a*v + st[k]; st[k] = v - a*y; v = y
        last = v; out[i] = v
    return x*(1 - mix) + out*mix


# ── время и пространство ────────────────────────────────────────────────────
def read(x, pos):
    """Чтение сигнала в дробных позициях (сэмплы) кубической интерполяцией Эрмита. Основа вариспида и гранул."""
    n = len(x); p = np.clip(pos, 0, n - 1.0001); i = np.floor(p).astype(int); t = p - i
    def at(k): return x[np.clip(k, 0, n - 1)]
    xm, x0, x1, x2 = at(i - 1), at(i), at(i + 1), at(i + 2)
    if x.ndim == 2: t = t[:, None]
    c1 = 0.5*(x1 - xm); c2 = xm - 2.5*x0 + 2*x1 - 0.5*x2; c3 = 0.5*(x2 - xm) + 1.5*(x0 - x1)
    return ((c3*t + c2)*t + c1)*t + x0


def mod_delay(x, delay, fb=0.0, mix=1.0):
    """Задержка с модуляцией (сек, число или массив): хорус, флэнджер, вибрато, Доплер."""
    n = len(x); d = arr(delay, n)*SR
    if not fb:
        y = read(x, np.arange(n) - d); return x*(1 - mix) + y*mix
    m = S.mono(x); L = int(d.max()) + 4; buf = [0.0]*L; out = np.empty(n)
    for i, (v0, di) in enumerate(zip(m.tolist(), d.tolist())):
        r = i - di; ri = int(np.floor(r)); fr = r - ri
        y = buf[ri % L]*(1 - fr) + buf[(ri + 1) % L]*fr
        buf[i % L] = v0 + fb*y; out[i] = y
    return m*(1 - mix) + out*mix


def freq_shift(x, shift):
    """Сдвиг частоты (Боде): все гармоники сдвигаются на shift Гц, отношения ломаются → металлический,
    «неземной» призвук. Маленькие сдвиги (0,5–5 Гц) дают биения и движение."""
    if x.ndim == 2: return np.stack([freq_shift(x[:, c], shift) for c in range(2)], 1)
    n = len(x); a = sg.hilbert(x); ph = np.cumsum(arr(shift, n))/SR*TAU
    return np.real(a*np.exp(1j*ph))


def ringmod(x, f, mix=1.0):
    """Кольцевая модуляция синусом f (или другим сигналом): суммы и разности частот, колокольный металл."""
    n = len(x); car = f if isinstance(f, np.ndarray) and len(f) == n else np.sin(np.cumsum(arr(hz(f), n))/SR*TAU)
    car = car[:, None] if x.ndim == 2 and car.ndim == 1 else car
    return x*(1 - mix) + x*car*mix


def harmonics(x, amps=(1, 0.5, 0.3, 0.2)):
    """Чебышёвский вейвшейпер: на синусоидальном входе даёт ровно заданные гармоники (1-я, 2-я, 3-я…)."""
    pk = S.peak(x) or 1.0; v = np.clip(x/pk, -1, 1)
    T0, T1 = np.ones_like(v), v; y = amps[0]*T1
    for a in amps[1:]:
        T0, T1 = T1, 2*v*T1 - T0; y = y + a*T1
    return y*pk/sum(abs(a) for a in amps)


def doppler(x, dur=None, speed=40.0, dist=3.0, start=-30.0, c=343.0, air=True):
    """Пролёт мимо слушателя по прямой: источник идёт по x от start (м) со скоростью speed (м/с) на расстоянии
    dist. Задержка d/c даёт доплеровский сдвиг, 1/d — громкость, поглощение воздуха — потемнение вдали,
    угол — панораму. → стерео."""
    m = S.mono(x); dur = dur or len(m)/SR; n = S.N(dur); m = S.pad(m, n)[:n]
    tau = np.arange(n)/SR                                           # момент излучения
    px = start + speed*tau; d = np.sqrt(px**2 + dist**2)
    arrive = tau + d/c                                              # когда этот кусок дойдёт до уха
    t = np.arange(n)/SR + arrive[0]                                 # ось слушателя: с прихода первого сэмпла
    em = np.interp(t, arrive, tau)                                  # что было излучено к моменту t (точно, без приближения)
    y = read(m, em*SR)
    pxt = start + speed*em; dt_ = np.sqrt(pxt**2 + dist**2)
    y = y*(dist/dt_)
    if air: y = onepole(y, np.clip(20000*(dist/dt_)**0.7, 1500, 20000))
    th = (np.clip(pxt/np.maximum(dt_, 1e-6), -1, 1) + 1)*np.pi/4
    return np.stack([y*np.cos(th), y*np.sin(th)], 1)*np.sqrt(2)
