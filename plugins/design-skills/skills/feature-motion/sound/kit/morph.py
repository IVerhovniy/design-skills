#!/usr/bin/env python3
"""morph.py — преобразования готового звука: время, высота, гранулы, спектр, гибриды двух звуков.

Время и высота:  stretch (фазовый вокодер с фазовой привязкой и сбросом на атаках), smear (экстремальное
                 растяжение в текстуру), pitch (тон без смены длины, с сохранением формант), tune (в ноту),
                 varispeed, speed_curve, tape_stop, tape_start, stutter.
Гранулы:         granulate (облака, заморозка, скраб, питч-разброс, несколько источников), pulsar.
Спектр:          hpss (разделить атаку и тон), freeze, morph (перетекание A→B), vocode (характер B на материале A),
                 convolve (общие частоты двух звуков), follow (огибающая B на A).

Все функции принимают и возвращают float-массив 48 кГц, моно или (n, 2).

    python3 morph.py demo <код|файл> <папка>     двенадцать превращений одного звука
"""
import numpy as np
from scipy import signal as sg
from scipy.ndimage import median_filter, uniform_filter1d
import sfx as S
import dsp as D

SR = S.SR


def _each(fn, x, *a, **k):
    if x.ndim == 1: return fn(x, *a, **k)
    ch = [fn(x[:, c], *a, **k) for c in range(x.shape[1])]; n = min(len(c) for c in ch)
    return np.stack([c[:n] for c in ch], 1)


# ── время ───────────────────────────────────────────────────────────────────
def _timemap(x, factor, protect, pre=0.012):
    """Карта времени выход → вход (сэмплы): вокруг атак скорость 1, остальное растягивается сильнее,
    чтобы общая длина вышла ровно в factor раз."""
    L = len(x); T = L*factor
    if not protect: return np.array([0.0, T]), np.array([0.0, L])
    on = sorted(set([round(S.onset(x, -35), 3)] + [round(o, 3) for o in S.onsets(x, -32, 0.06)])); segs = []   # первая атака — всегда
    for o in on:
        a, b = max(0, S.N(o - pre)), min(L, S.N(o + protect))
        if segs and a <= segs[-1][1]: segs[-1][1] = max(segs[-1][1], b)
        else: segs.append([a, b])
    Lp = sum(b - a for a, b in segs); Lr = L - Lp
    if not segs or Lr <= 0 or (T - Lp)/Lr < 0.15: return np.array([0.0, T]), np.array([0.0, L])
    fr = (T - Lp)/Lr; xi = [0.0]; xo = [0.0]; cur = 0
    for a, b in segs:
        if a > cur: xi.append(a); xo.append(xo[-1] + (a - cur)*fr)
        xi.append(b); xo.append(xo[-1] + (b - a)); cur = b
    if cur < L: xi.append(L); xo.append(xo[-1] + (L - cur)*fr)
    return np.array(xo), np.array(xi)


def _pv(x, factor, n=2048, lock=True, protect=0.04, tmap=None):
    """Фазовый вокодер (Laroche — Dolson) с картой времени. Синтезный шаг n/4, анализный задаёт карта.
    lock — фазы бинов привязаны к спектральным пикам (нет «фазовости»).
    protect — секунд после каждой атаки идут со скоростью 1; на этих участках частоты с резким ростом энергии
    берут фазу из оригинала (сброс по частотам, как в профессиональных растягивателях): удар остаётся ударом,
    а хвост предыдущей ноты не рвётся."""
    Rs = n//4; w = np.hanning(n+1)[:-1]; L = len(x); out_len = int(round(L*factor))
    xo, xi = tmap if tmap is not None else _timemap(x, factor, protect)
    nfr = int(np.ceil(out_len/Rs)) + 1
    pos = np.round(np.interp(np.arange(nfr)*Rs, xo, xi)).astype(int)
    xp = np.concatenate([np.zeros(n//2), x, np.zeros(n*2 + Rs)])
    pos = np.minimum(pos, len(xp) - n)
    Z = np.fft.rfft(xp[pos[:, None] + np.arange(n)]*w, axis=1)
    mag, pha = np.abs(Z), np.angle(Z); K = mag.shape[1]
    omega = 2*np.pi*np.arange(K)/n; idx = np.arange(K)
    y = np.zeros(nfr*Rs + n); ps = pha[0].copy(); inst = omega.copy()
    run = np.r_[True, np.diff(pos) == Rs]; floor = 1e-3*mag.max()
    y[:n] += np.fft.irfft(Z[0])*w
    for t in range(1, nfr):
        Ra = pos[t] - pos[t-1]
        if Ra > 0:
            d = pha[t] - pha[t-1] - omega*Ra; d -= 2*np.pi*np.round(d/(2*np.pi)); inst = omega + d/Ra
        if lock:
            m = mag[t]
            pk = np.where((m[2:-2] > m[1:-3]) & (m[2:-2] > m[:-4]) & (m[2:-2] > m[3:-1]) & (m[2:-2] > m[4:]))[0] + 2
            if len(pk):
                reg = np.searchsorted((pk[:-1] + pk[1:])//2 + 1, idx, side='right'); p = pk[reg]
                ps = (ps[pk] + Rs*inst[pk])[reg] + pha[t] - pha[t][p]
            else: ps = ps + Rs*inst
        else: ps = ps + Rs*inst
        if run[t]:                                                   # участок скорости 1 у атаки:
            jump = (mag[t] > 2.0*mag[t-1]) & (mag[t] > floor)        # частоты, где энергия резко выросла, — это атака;
            ps[jump] = pha[t][jump]                                  # их фаза из оригинала, хвост прежней ноты не рвётся
        y[t*Rs:t*Rs+n] += np.fft.irfft(mag[t]*np.exp(1j*ps))*w
    return y[n//2:n//2+out_len]/1.5                                  # сумма hann² при перекрытии 75 % = 1,5


def _grain_stretch(x, factor, tmap, grain=0.05, jitter=0.012, seed=0):
    """Гранулярное растяжение: окна Ханна с перекрытием 75 %, место чтения идёт по карте времени со случайным
    разбросом. Шум остаётся шумом (вокодер делает из него тон), зато тональный звук получает «зерно»."""
    r = np.random.default_rng(seed); g = S.N(grain)//4*4; hop = g//4; w = np.hanning(g+1)[:-1]
    out_len = int(round(len(x)*factor)); nfr = out_len//hop + 1; xo, xi = tmap
    centre = np.interp(np.arange(nfr)*hop, xo, xi)
    rate = np.gradient(centre)/hop                                    # 1 — участок атаки, там разброс не нужен
    keep = np.abs(rate - 1) < 0.02
    centre = centre + np.where(keep, 0, r.uniform(-1, 1, nfr)*jitter*SR)
    # на участках атак гранулы складываются когерентно (сумма окон = 2), на растянутых — как шум (√1,5)
    gain = np.where(keep, 1/2.0, 1/np.sqrt(1.5))
    y = np.zeros((nfr*hop + g,) + x.shape[1:]); ww = w[:, None] if x.ndim == 2 else w
    for k in range(nfr):
        y[k*hop:k*hop+g] += D.read(x, centre[k] - g/2 + np.arange(g))*ww*gain[k]
    return y[g//2:g//2+out_len]


def noisiness(x):
    """Спектральная плоскостность 0…1 в полосе 100 Гц – 10 кГц: 0 — чистый тон, выше 0,25 — шумовой звук."""
    f, P = sg.welch(S.mono(x), SR, nperseg=min(4096, max(256, len(x)//2*2))); P = P[(f > 100) & (f < 10000)] + 1e-20
    return float(np.exp(np.mean(np.log(P)))/np.mean(P))


def stretch(x, factor, protect=0.04, n=2048, lock=True, mode='auto'):
    """Изменить длину в factor раз без смены высоты (2 — вдвое медленнее). Хорошо до ×0,5…×4.
    mode: 'pv' — фазовый вокодер, для тонального (ноты, колокола, гул); 'grain' — гранулярный, для шумового
    (механика, удары, шорохи, свиши); 'auto' — выбрать по плоскостности спектра.
    protect — сколько секунд после каждой атаки не растягивать (0 — растягивать всё, для фонов и тонов).
    n — окно вокодера: 2048 для тонального и низкого, 1024 для яркого."""
    if abs(factor - 1) < 1e-6: return x.copy()
    if mode == 'auto': mode = 'grain' if noisiness(x) > 0.25 else 'pv'
    # участок скорости 1 начинается раньше атаки на длину окна: все кадры, задевающие атаку, идут без растяжения
    tmap = _timemap(S.mono(x), factor, protect, pre=(0.05 if mode == 'grain' else 0.75*n/SR) if protect else 0.012)
    if mode == 'grain': return _grain_stretch(x, factor, tmap)
    if x.ndim == 1: return _pv(x, factor, n, lock, protect, tmap)
    return np.stack([_pv(x[:, c], factor, n, lock, protect, tmap) for c in range(x.shape[1])], 1)


def smear(x, factor=8.0, win=0.25, seed=0):
    """Экстремальное растяжение (Paulstretch): большие окна, случайные фазы. Любой звук становится
    тянущейся текстурой без ритма и атак: ×8…×50. Каналы получают разные фазы → широкое стерео."""
    def one(c, sd):
        r = np.random.default_rng(sd); n = int(win*SR)//2*2; h = n//2
        w = (1 - np.linspace(-1, 1, n)**2)**1.25
        cp = np.concatenate([np.zeros(h), c, np.zeros(n)])
        nfr = int(len(c)*factor/h) + 2; y = np.zeros(nfr*h + n)
        for k in range(nfr):
            p = int(k*h/factor)
            if p + n > len(cp): break
            m = np.abs(np.fft.rfft(cp[p:p+n]*w))
            y[k*h:k*h+n] += np.fft.irfft(m*np.exp(1j*r.uniform(0, 2*np.pi, len(m))))*w
        return y[h:h+int(len(c)*factor)]
    st = S.stereo(x)
    return np.stack([one(st[:, 0], seed), one(st[:, 1], seed + 1)], 1)


def freeze(x, at=0.1, dur=4.0, win=0.18, seed=0):
    """Заморозка: спектр в момент at тянется dur секунд как ровная текстура. Из удара — пэд, из голоса — хор."""
    a = max(0, S.N(at - win)); seg = x[a:a + S.N(win*2.5)]
    y = smear(seg, dur/(len(seg)/SR), win, seed)[:S.N(dur)]
    return S.fade(y, min(300, dur*250), min(600, dur*300), 'scurve', 'scurve')


def varispeed(x, st=0.0, ratio=None):
    """Скорость и высота вместе, как на ленте: st полутонов или ratio (2 — вдвое быстрее и на октаву выше)."""
    r = ratio or float(D.st_ratio(st))
    return D.read(x, np.arange(0, len(x) - 1, r))


def speed_curve(x, rate):
    """Переменная скорость воспроизведения: rate — массив (1 — как есть, 0 — стоп, отрицательная — назад)."""
    pos = np.cumsum(np.asarray(rate, float)); pos = pos[(pos >= 0) & (pos < len(x) - 1)]
    return D.read(x, pos)


def tape_stop(x, at=None, dur=0.6, curve=2.0):
    """Остановка ленты: с момента at скорость и высота падают до нуля за dur секунд."""
    at = (len(x)/SR - dur) if at is None else at; a = S.N(at); k = S.N(dur)
    rate = np.concatenate([np.ones(a), (1 - np.linspace(0, 1, k))**curve])
    y = speed_curve(x, rate); return S.fade(y, 0, 15)


def tape_start(x, dur=0.5, curve=2.0):
    """Разгон ленты: скорость растёт от нуля до нормальной за dur секунд."""
    k = S.N(dur); rate = np.concatenate([np.linspace(0, 1, k)**(1/curve), np.ones(len(x))])
    return S.fade(speed_curve(x, rate), 8, 0)


def stutter(x, at=0.0, slice_len=0.08, repeats=6, decay=-2.0, pitch_step=0.0, accel=1.0):
    """Заикание: кусок slice_len с момента at повторяется repeats раз. decay дБ на повтор,
    pitch_step полутонов на повтор, accel<1 — повторы учащаются. Остальной звук идёт после."""
    a, k = S.N(at), S.N(slice_len); sl = S.fade(x[a:a+k], 1, 4); parts = [x[:a]]; L = float(slice_len)
    for i in range(repeats):
        g = varispeed(sl, pitch_step*i) if pitch_step else sl
        g = S.fade(g[:max(64, S.N(L))], 1, 4)*S.amp(decay*i); parts.append(g); L *= accel
    parts.append(x[a+k:])
    return np.concatenate([p if p.ndim == x.ndim else S.stereo(p) for p in parts])


# ── высота ──────────────────────────────────────────────────────────────────
def _envelope(mag, width=24):
    """Спектральная огибающая: сглаживание модуля по частоте (форманты без гармоник)."""
    return uniform_filter1d(mag, width, axis=0, mode='nearest') + 1e-9


def pitch(x, st, formant=False, protect=0.04, n=2048, mode='auto'):
    """Сдвиг высоты на st полутонов без смены длины. formant=True сохраняет спектральную огибающую:
    голос и предметы не «уменьшаются» и не «вырастают», меняется только нота."""
    if abs(st) < 1e-6: return x.copy()
    r = float(D.st_ratio(st)); n0 = len(x)
    y = stretch(x, r, protect, n, mode=mode)
    y = D.read(y, np.arange(0, len(y) - 1, r)); y = S.pad(y, n0)[:n0]
    if formant:
        def fix(o, s):
            f, t, Zo = sg.stft(o, SR, nperseg=2048, noverlap=1536); _, _, Zs = sg.stft(s, SR, nperseg=2048, noverlap=1536)
            k = min(Zo.shape[1], Zs.shape[1])
            g = np.clip(_envelope(np.abs(Zo[:, :k]))/_envelope(np.abs(Zs[:, :k])), 0.1, 10)
            return sg.istft(Zs[:, :k]*g, SR, nperseg=2048, noverlap=1536)[1][:len(s)]
        y = np.stack([fix(x[:, c], y[:, c]) for c in range(2)], 1) if x.ndim == 2 else fix(x, y)
        y = S.pad(y, n0)[:n0]
    return y


def tune(x, note, max_st=7.0, **k):
    """Подтянуть тональный звук к ноте (к ближайшей октаве этой ноты). Возвращает (звук, сдвиг в полутонах).
    Если тон не определяется (шум, удар) — звук не трогается, сдвиг None."""
    import library as L
    f0, ap = L.yin(S.mono(x))
    if ap > 0.2: return x, None
    d = (D.midi(D.hz(note)) - D.midi(f0)) % 12
    if d > 6: d -= 12
    if abs(d) > max_st: return x, None
    return pitch(x, float(d), **k), round(float(d), 2)


# ── гранулы ─────────────────────────────────────────────────────────────────
_WIN = {
    'hann':   lambda n: np.hanning(n),
    'tukey':  lambda n: sg.windows.tukey(n, 0.25),                 # почти прямоугольное: плотно, слышен материал
    'gauss':  lambda n: sg.windows.gaussian(n, n/6),               # мягкое облако
    'perc':   lambda n: np.exp(-np.arange(n)/(n/5))*np.minimum(1, np.arange(n)/max(2, n*0.02)),   # удар: резкий вход
    'swell':  lambda n: (np.exp(-np.arange(n)/(n/5))*np.minimum(1, np.arange(n)/max(2, n*0.02)))[::-1],  # реверс
}


def _par(v, n):
    """Параметр гранулятора: число, (от, до) или массив → массив по времени выхода."""
    if isinstance(v, tuple) and len(v) == 2: return np.linspace(v[0], v[1], n)
    return D.arr(v, n)


def granulate(src, dur, grain=0.08, density=30.0, pos=(0.0, 1.0), jitter=0.01, pitch=0.0, pitch_jit=0.0,
              spread=0.8, reverse=0.0, window='hann', amp_jit=0.3, sync=False, weights=None, seed=0, pitch_set=None,
              scatter=1.0, equal=False):
    """Гранулятор. src — звук или список звуков (гранулы берутся из всех, weights — доли).
    Любой параметр — число, (от, до) или массив по времени:
      grain — длина гранулы, с (0,005–0,5); density — гранул в секунду;
      pos — место чтения в источнике 0…1: (0,1) — проход, число — заморозка, массив — скраб;
      jitter — случайный разброс места, с; pitch — сдвиг в полутонах, pitch_jit — разброс;
      spread — ширина панорамы; reverse — доля гранул задом наперёд;
      sync=True — гранулы идут строго периодично: при density ≥ 30 частота следования слышна как тон;
      pitch_set — список полутонов (например аккорд [0, 4, 7, 12]): каждая гранула берёт случайный из них;
      scatter — разброс интервалов: 1 — случайный поток (бывают паузы), 0,3 — почти равномерно, 0 — строго;
      equal=True — каждая гранула выравнивается по громкости: затухающий источник даёт ровный поток.
    Короткая гранула + высокая плотность = гладкая текстура; длинная + низкая = россыпь узнаваемых кусков."""
    srcs = [S.mono(s) for s in (src if isinstance(src, (list, tuple)) else [src])]
    r = np.random.default_rng(seed); n = S.N(dur); out = np.zeros((n, 2))
    G, Dn, P, J, Pi, Pj = (_par(v, n) for v in (grain, density, pos, jitter, pitch, pitch_jit))
    Sp, Rv = _par(spread, n), _par(reverse, n)
    t = 0.0
    while t < dur:
        i = min(n - 1, int(t*SR)); d = max(Dn[i], 0.05)
        t += (1/d) if sync else (r.exponential(1/d) if scatter >= 1 else (1/d)*(1 + scatter*r.uniform(-1, 1)))
        if t >= dur: break
        i = min(n - 1, int(t*SR)); s = srcs[r.choice(len(srcs), p=weights)]
        st = Pi[i] + r.normal(0, 1)*Pj[i] + (pitch_set[r.integers(len(pitch_set))] if pitch_set else 0)
        ratio = float(D.st_ratio(st))
        gl = max(32, min(int(G[i]*SR), int((len(s) - 2)/ratio)))      # гранула не длиннее записи
        c = np.clip(P[i], 0, 1)*(len(s) - 1) + r.uniform(-1, 1)*J[i]*SR
        c = float(np.clip(c, 0, max(0.0, len(s) - 2 - gl*ratio)))      # и целиком внутри неё: без чтения тишины за краем
        idx = c + np.arange(gl)*ratio
        if r.random() < Rv[i]: idx = idx[::-1]
        g = D.read(s, idx)
        if equal: g = g/(np.sqrt(np.mean(g*g)) + 1e-9)*0.25
        g = g*_WIN[window](gl)*(1 - amp_jit*r.random())
        th = (np.clip(r.uniform(-1, 1)*Sp[i], -1, 1) + 1)*np.pi/4
        e = min(n, i + gl); out[i:e, 0] += g[:e-i]*np.cos(th); out[i:e, 1] += g[:e-i]*np.sin(th)
    return out/max(1.0, np.sqrt(float(np.mean(Dn*G))))


def pulsar(src, note, dur, grain=0.02, pos=0.2, formant=0.0, **k):
    """Пульсарный синтез: гранулы источника следуют с частотой ноты — любой звук становится осциллятором.
    formant (полутоны) сдвигает тембр, не меняя ноту."""
    return granulate(src, dur, grain, D.hz(note), pos, 0.0, formant, 0.0, sync=True, window='hann', amp_jit=0.0, **k)


# ── спектр ──────────────────────────────────────────────────────────────────
def hpss(x, n=2048, k_time=21, k_freq=21, power=2.0):
    """Разделить звук на тональную часть и ударную (медианная фильтрация спектрограммы, Fitzgerald 2010).
    Возвращает (тон, удар): тон тянется по времени, удар — вертикальная полоса по частоте.
    Так берут атаку от одного звука и тело от другого."""
    def one(c):
        f, t, Z = sg.stft(c, SR, nperseg=n, noverlap=n*3//4); M = np.abs(Z)
        H = median_filter(M, size=(1, k_time)); P = median_filter(M, size=(k_freq, 1))
        mh = H**power/(H**power + P**power + 1e-12)
        h = sg.istft(Z*mh, SR, nperseg=n, noverlap=n*3//4)[1]; p = sg.istft(Z*(1 - mh), SR, nperseg=n, noverlap=n*3//4)[1]
        return S.pad(h, len(c))[:len(c)], S.pad(p, len(c))[:len(c)]
    if x.ndim == 1: return one(x)
    a = [one(x[:, c]) for c in range(2)]
    return np.stack([a[0][0], a[1][0]], 1), np.stack([a[0][1], a[1][1]], 1)


def _match(a, b):
    n = max(len(a), len(b)); return S.pad(a, n), S.pad(b, n)


def morph(a, b, curve=None, n=2048):
    """Перетекание A→B в спектре: модули интерполируются геометрически (в дБ), фаза — от взвешенной суммы.
    curve — доля B по времени (массив 0…1), по умолчанию плавно от 0 до 1. Длины выравниваются по длинному;
    чтобы совпали события, заранее приведи звуки к одной длине через stretch."""
    a, b = _match(S.mono(a), S.mono(b))
    f, t, A = sg.stft(a, SR, nperseg=n, noverlap=n*3//4); _, _, B = sg.stft(b, SR, nperseg=n, noverlap=n*3//4)
    w = D.arr(np.linspace(0, 1, A.shape[1]) if curve is None else curve, A.shape[1])[None, :]
    mag = np.exp((1 - w)*np.log(np.abs(A) + 1e-7) + w*np.log(np.abs(B) + 1e-7))
    ph = np.angle((1 - w)*A + w*B + 1e-12)
    return sg.istft(mag*np.exp(1j*ph), SR, nperseg=n, noverlap=n*3//4)[1][:len(a)]


def vocode(carrier, modulator, width=20, n=2048, mix=1.0):
    """Кросс-синтез: спектральная огибающая и динамика modulator накладываются на материал carrier.
    Смех поверх синт-аккорда — робот; удар поверх шума — шум с характером удара."""
    c, m = _match(S.mono(carrier), S.mono(modulator))
    f, t, C = sg.stft(c, SR, nperseg=n, noverlap=n*3//4); _, _, M = sg.stft(m, SR, nperseg=n, noverlap=n*3//4)
    y = sg.istft(C/_envelope(np.abs(C), width)*_envelope(np.abs(M), width), SR, nperseg=n, noverlap=n*3//4)[1][:len(c)]
    y *= S.rms(m)/S.rms(y)
    return c*(1 - mix) + y*mix


def convolve(a, b, tilt=6.0, length=None):
    """Свёртка двух звуков: остаются частоты, общие для обоих, время складывается. Удар ⊛ металл = удар,
    звучащий «внутри» металла. tilt — подъём верха в дБ (свёртка темнит). Атаки обоих должны быть в начале."""
    a, b = S.mono(a), S.mono(b)
    y = sg.fftconvolve(a, b)
    y = S.eq(y, ('high', 2500, tilt), ('hp', 30))
    y = y[:S.N(length)] if length else y
    return S.fade(y/(S.peak(y) + 1e-9), 0, min(300, len(y)/SR*300))


def follow(x, src, ms=8.0, depth=1.0):
    """Наложить на x динамику src: тянущийся шум начинает «дышать» как удар или речь."""
    e = S.env(S.pad(S.mono(src), len(x))[:len(x)], ms); e = e/(e.max() + 1e-12)
    g = (1 - depth) + depth*e
    return x*(g[:, None] if x.ndim == 2 else g)


def demo(src, out):
    """Двенадцать превращений одного звука — показать, что из него можно сделать."""
    import os, mixer as X, synth as Y
    x = X.load(src); os.makedirs(out, exist_ok=True)
    def sv(name, y): S.save(os.path.join(out, name + '.wav'), S.normalize(y, peak_db=-1, tp=-1))
    sv('00_source', x)
    sv('01_pitch_down_octave', pitch(x, -12))                         # на октаву ниже, длина та же
    sv('02_pitch_down_octave_formant', pitch(x, -12, formant=True))   # нота ниже, «размер» предмета прежний
    sv('03_varispeed_down_octave', varispeed(x, -12))                 # как замедленная лента: ниже и длиннее
    sv('04_stretch_x3_attack_kept', stretch(x, 3))                    # втрое длиннее, атака цела
    sv('05_smear_x20_texture', S.fade(smear(x, 20), 300, 800))        # тянущаяся текстура
    sv('06_freeze_pad', freeze(x, S.onset(x) + 0.03, 4))              # заморозка момента в пэд
    sv('07_grain_cloud_rising', granulate(x, 4, (0.12, 0.03), (6, 90), (0, 1), 0.02, (-12, 12), 0.5, seed=2))
    sv('08_pulsar_note_A2', S.fade(pulsar(x, 'A2', 2.0, pos=0.3), 5, 300))          # звук стал осциллятором
    sv('09_tape_stop', tape_stop(S.pad(x, max(len(x), S.N(1.0))), None, 0.7))
    sv('10_stutter_falling', stutter(x, S.onset(x), 0.06, 7, -2.5, -1.5, 0.92))
    br = S.mono(Y.braam('C1', 3.0)); sv('11_vocode_on_braam', vocode(br, S.mono(smear(x, len(br)/len(x)))[:len(br)]))  # тембр звука на медной стене
    sv('12_convolve_with_bell', convolve(x, Y.modal('C4', material='bell'), length=4))        # звук «внутри» колокола
    return out


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == 'demo': print('→', demo(sys.argv[2], sys.argv[3]))
    else: print(__doc__)
