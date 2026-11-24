#!/usr/bin/env python3
"""sfx.py — звуковой инструментарий для моушен-роликов на numpy + scipy + ffmpeg.

Монтаж и фейды, EQ, компрессия, лимитер, транзиенты, сатурация и лента, шумы (белый, розовый,
коричневый, шипение, фон сети, винил), реверберация и хвосты, дилей, лоу-фай, стерео,
громкость по EBU R128 (LUFS, true peak). Это базовый слой: на нём стоят dsp.py (осцилляторы,
фильтры с модуляцией), synth.py (инструменты), morph.py (время, высота, гранулы, спектр),
mixer.py (слои, таймлайн, мастер), library.py (каталог), see.py (спектрограммы).
Теория и цифры — SOUND_DESIGN.md, принципы подачи — SOUND_DIRECTION.md, карта модулей — SOUND_KIT.md.

Модуль:
    import sfx as S
    x = S.load('in.mp3')                                   # float64, 48 кГц, (n,) или (n, 2)
    x = S.eq(x, ('hp', 120), ('peak', 3500, 2, 1.2))       # срез низа, подъём атаки
    x = S.comp(x, thr=-20, ratio=3, attack=10, release=80)
    S.save('out.wav', S.normalize(x, lufs=-18, tp=-1))

CLI:
    python3 sfx.py info  <files...>                 длительность, пик, true peak, LUFS, начало звука, яркость
    python3 sfx.py prep  <in> <out.wav> [--start S] [--end S] [--trim -45] [--fade 1,40] [--hp 40]
                         [--mono] [--lufs -18] [--tp -1]
    python3 sfx.py slice <in> <out_dir> [--thr -35] [--gap 0.12]   нарезка длинной записи по атакам
    python3 sfx.py demo  <out_dir> --src <file>     примеры приёмов обработки на одном звуке

На macOS с непринятой лицензией Xcode: DEVELOPER_DIR=/Library/Developer/CommandLineTools python3 sfx.py ...
"""
import numpy as np, subprocess, sys, os, wave
from fractions import Fraction
from scipy import signal as sg
from scipy.ndimage import minimum_filter1d

SR = 48000
rng = np.random.default_rng(7)


# ── база ────────────────────────────────────────────────────────────────────
def db(v): return 20*np.log10(np.maximum(np.abs(v), 1e-12))
def amp(d): return 10**(np.asarray(d, float)/20)
def N(sec): return int(round(sec*SR))
def T(dur): return np.arange(N(dur))/SR
def mono(x): return x.mean(1) if x.ndim == 2 else x
def stereo(x): return np.stack([x, x], 1) if x.ndim == 1 else x
def _col(g, x): return g[:, None] if x.ndim == 2 else g
def per_ch(fn, x, *a, **k):
    if x.ndim == 1: return fn(x, *a, **k)
    return np.stack([fn(x[:, c], *a, **k) for c in range(x.shape[1])], 1)
def pad(x, n):
    """Дописать тишину до длины n."""
    if len(x) >= n: return x
    return np.concatenate([x, np.zeros((n-len(x),)+x.shape[1:])])
def rms(x): return float(np.sqrt(np.mean(np.square(x)))+1e-12)
def peak(x): return float(np.abs(x).max()) if len(x) else 0.0


# ── файлы ───────────────────────────────────────────────────────────────────
def load(path, channels=None):
    """Любой формат через ffmpeg → float64 в 48 кГц. Для mp3 проверь начало: энкодер добавляет задержку."""
    if channels is None:
        out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                                       'stream=channels', '-of', 'csv=p=0', path]).decode()
        channels = int(out.strip().split(',')[0])
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-map', '0:a:0', '-f', 'f32le',
                                   '-ac', str(channels), '-ar', str(SR), '-'])
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return x if channels == 1 else x.reshape(-1, channels)


def save(path, x, bits=24):
    """WAV 16 или 24 бита с TPDF-дизером. Предупреждает о клипе."""
    x = np.asarray(x, float); ch = 1 if x.ndim == 1 else x.shape[1]
    if peak(x) > 1: print(f'  ! клип в {path}: пик {db(peak(x)):+.1f} dBFS', file=sys.stderr)
    q = 2**(bits-1)-1
    v = np.round(np.clip(x + (rng.random(x.shape)-rng.random(x.shape))/q, -1, 1)*q).astype('<i4')
    data = v.reshape(-1).view(np.uint8).reshape(-1, 4)[:, :bits//8].tobytes()
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with wave.open(path, 'w') as w:
        w.setnchannels(ch); w.setsampwidth(bits//8); w.setframerate(SR); w.writeframes(data)
    return path


# ── монтаж ──────────────────────────────────────────────────────────────────
def cut(x, start=0.0, end=None):
    """Вырезать кусок [start, end) в секундах. Края потом закрой fade()."""
    return x[N(start): None if end is None else N(end)].copy()


def snap(x, i, search=0.005):
    """Ближайший к сэмплу i переход через ноль: склейка в нуле не щёлкает."""
    m = mono(x); k = N(search); lo, hi = max(i-k, 1), min(i+k, len(m)-1)
    z = np.where(np.signbit(m[lo-1:hi-1]) != np.signbit(m[lo:hi]))[0] + lo
    return int(i if not len(z) else z[np.argmin(np.abs(z-i))])


def env(x, ms=5.0):
    """Огибающая: скользящее RMS с окном ms."""
    k = max(1, N(ms/1000)); m = mono(x)**2
    return np.sqrt(np.maximum(np.convolve(m, np.ones(k)/k, 'same'), 0))


def onset(x, thr=-40.0):
    """Время начала звука: первый сэмпл огибающей выше пика + thr дБ."""
    e = db(env(x, 1)); on = np.where(e > db(peak(x)) + thr)[0]
    return on[0]/SR if len(on) else 0.0


def trim_silence(x, thr=-45.0, pre=0.002, post=0.03):
    """Срезать тишину в начале и конце (порог относительно пика), край закрыть фейдом."""
    e = db(env(x, 2)); on = np.where(e > db(peak(x)) + thr)[0]
    if not len(on): return x[:0]
    a = max(0, on[0]-N(pre)); b = min(len(x), on[-1]+N(post))
    return fade(x[a:b], in_ms=0.5 if a > 0 else 0, out_ms=post*1000)


CURVES = {  # форма нарастания p∈[0,1] → гейн; fade-out — та же кривая, развёрнутая во времени
    'lin':    lambda p: p,
    'exp':    lambda p: p**3,                        # in: медленный старт, нагнетание; out: быстрый спад, как естественный хвост
    'log':    lambda p: 1-(1-p)**3,                  # in: быстрый подъём, бережёт атаку; out: держит тело, гаснет в конце
    'eqpow':  lambda p: np.sin(p*np.pi/2),           # равная мощность: кроссфейд разного материала
    'scurve': lambda p: p*p*(3-2*p),                 # мягкие оба края: длинные переходы, музыка
    'db':     lambda p: np.where(p > 0, amp(-60*(1-p)), 0.0),  # линейно в децибелах: ровно на слух
}


def fade(x, in_ms=0.0, out_ms=0.0, curve_in='log', curve_out='exp'):
    y = np.array(x, float)
    for ms, cur, head in ((in_ms, curve_in, True), (out_ms, curve_out, False)):
        k = min(N(ms/1000), len(y))
        if k < 2: continue
        g = CURVES[cur](np.linspace(0, 1, k))
        g = _col(g if head else g[::-1], y)
        if head: y[:k] *= g
        else: y[-k:] *= g
    return y


def crossfade(a, b, ms=10.0, curve='eqpow'):
    """Склейка внахлёст. eqpow — для разного материала, lin — для одного дубля (коррелированного)."""
    if a.ndim != b.ndim: a, b = stereo(a), stereo(b)
    k = min(N(ms/1000), len(a), len(b)); p = np.linspace(0, 1, k)
    gi, go = _col(CURVES[curve](p), a), _col(CURVES[curve](1-p), a)
    return np.concatenate([a[:-k], a[-k:]*go + b[:k]*gi, b[k:]])


def mix(items, dur=None):
    """Сведение слоёв: items = [(x, at_sec, gain_db), ...]. Стерео, если хоть один слой стерео."""
    st = any(x.ndim == 2 for x, *_ in items)
    end = max(N(at)+len(x) for x, at, *_ in items)
    out = np.zeros((max(end, N(dur or 0)), 2) if st else max(end, N(dur or 0)))
    for x, at, *g in items:
        x = stereo(x) if st else x; i = N(at)
        out[i:i+len(x)] += x*amp(g[0] if g else 0)
    return out[:N(dur)] if dur else out


def gain(x, d): return x*amp(d)
def reverse(x): return x[::-1].copy()


def speed(x, ratio):
    """Вариспид: ratio 2 — вдвое быстрее и на октаву выше, как на ленте."""
    f = Fraction(1/ratio).limit_denominator(500)
    return sg.resample_poly(x, f.numerator, f.denominator, axis=0)


def semis(x, st):
    """Сдвиг на st полутонов вариспидом (длина меняется). ±1–3 — вариации повторов."""
    return speed(x, 2**(st/12))


def vary(x, st=1.0, gain_db=1.5, seed=None):
    """Случайная вариация для повторяющегося звука: высота ±st, громкость ±gain_db."""
    r = np.random.default_rng(seed)
    return gain(semis(x, r.uniform(-st, st)), r.uniform(-gain_db, gain_db))


# ── эквалайзер (биквады RBJ) ────────────────────────────────────────────────
def biquad(kind, f, g=0.0, q=0.707, sr=None):
    """Одна секция SOS (RBJ, те же формулы, что у Web Audio). kind: lp, hp, bp, notch, peak, low (шельф), high (шельф). g в дБ.
    Частота выше Найквиста прижимается к нему."""
    sr = sr or SR; A = 10**(g/40); w = 2*np.pi*min(f, sr/2 - 1)/sr; c, s = np.cos(w), np.sin(w); al = s/(2*q)
    if kind == 'lp':    b = [(1-c)/2, 1-c, (1-c)/2]; a = [1+al, -2*c, 1-al]
    elif kind == 'hp':  b = [(1+c)/2, -(1+c), (1+c)/2]; a = [1+al, -2*c, 1-al]
    elif kind == 'bp':  b = [al, 0, -al]; a = [1+al, -2*c, 1-al]
    elif kind == 'notch': b = [1, -2*c, 1]; a = [1+al, -2*c, 1-al]
    elif kind == 'peak': b = [1+al*A, -2*c, 1-al*A]; a = [1+al/A, -2*c, 1-al/A]
    elif kind == 'low':
        k = 2*np.sqrt(A)*al
        b = [A*((A+1)-(A-1)*c+k), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-k)]
        a = [(A+1)+(A-1)*c+k, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-k]
    elif kind == 'high':
        k = 2*np.sqrt(A)*al
        b = [A*((A+1)+(A-1)*c+k), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-k)]
        a = [(A+1)-(A-1)*c+k, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-k]
    else: raise ValueError(kind)
    return np.r_[np.array(b)/a[0], np.array(a)/a[0]]


def q_db(q):
    """Добротность Web Audio у lowpass и highpass задана в дБ: −3 дБ ≈ 0,707 (Баттерворт)."""
    return 10**(q/20)


def biquad_sweep(x, kind, f, q=0.707, sr=None, block=32):
    """Биквад с частотой, меняющейся во времени (f — массив по отсчётам): коэффициенты в начале каждого блока, прошлые
    вход и выход переходят в следующий блок (прямая форма I, как у Web Audio и cuelume). f числом — обычный фильтр."""
    if np.ndim(f) == 0:
        s = biquad(kind, float(f), q=q, sr=sr); return sg.lfilter(s[:3], s[3:], x)
    y = np.zeros(len(x)); xs, ys = [0.0, 0.0], [0.0, 0.0]
    for i in range(0, len(x), block):
        s = biquad(kind, float(f[i]), q=q, sr=sr); b, a = s[:3], s[3:]
        yb, _ = sg.lfilter(b, a, x[i:i + block], zi=sg.lfiltic(b, a, ys, xs)); y[i:i + block] = yb
        seg = np.concatenate([[xs[1], xs[0]], x[i:i + block]]); out = np.concatenate([[ys[1], ys[0]], yb])
        xs, ys = [seg[-1], seg[-2]], [out[-1], out[-2]]
    return y


def soft_clip(x, knee=0.7):
    """Мягкий клип выхода (как у cuelume): до колена — без изменений, выше — плавное плечо к 1, без жёсткого среза."""
    over = np.abs(x) - knee; shoulder = 1 - knee
    return np.where(over <= 0, x, np.sign(x)*(knee + over - over**2/(2*shoulder)))


def eq(x, *bands):
    """bands: ('hp', 80) ('lp', 9000) ('hp24', 80) ('lp24', 9000) ('peak', f, dB, Q) ('low', f, dB) ('high', f, dB)
    ('notch', f, 0, Q) ('bp', f, 0, Q). hp/lp — 12 дБ/окт, hp24/lp24 — 24 дБ/окт (Баттерворт 4-го порядка)."""
    rows = []
    for b in bands:
        kind, f, *r = b
        if kind in ('hp24', 'lp24'):
            rows += list(sg.butter(4, f, 'high' if kind == 'hp24' else 'low', fs=SR, output='sos'))
        else:
            g = r[0] if r else 0.0
            q = r[1] if len(r) > 1 else (0.707 if kind in ('lp', 'hp', 'low', 'high') else 1.0)
            rows.append(biquad(kind, f, g, q))
    return sg.sosfilt(np.array(rows), x, axis=0) if rows else x


def response(*bands, freqs=(31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)):
    """АЧХ цепочки eq() в дБ на заданных частотах — проверить, что кривая та, что задумана."""
    imp = np.zeros(N(0.5)); imp[0] = 1; h = np.fft.rfft(eq(imp, *bands)); f = np.fft.rfftfreq(len(imp), 1/SR)
    return {fr: round(float(db(np.interp(fr, f, np.abs(h)))), 1) for fr in freqs}


# ── динамика ────────────────────────────────────────────────────────────────
def _smooth(t, rise, fall):
    """Однополюсное сглаживание кривой в дБ: rise — постоянная при росте, fall — при падении (сек)."""
    cr, cf = np.exp(-1/max(rise*SR, 1)), np.exp(-1/max(fall*SR, 1))
    out = np.empty(len(t)); g = float(t[0]) if len(t) else 0.0
    for i, v in enumerate(t.tolist()):
        c = cr if v > g else cf
        g = c*g + (1-c)*v; out[i] = g
    return out


def _gr(level, thr, ratio, knee):
    """Статическая кривая компрессора: сколько дБ срезать при данном уровне."""
    o = level - thr; knee = max(knee, 1e-6); s = 1/ratio - 1
    return np.where(o <= -knee/2, 0.0, np.where(o >= knee/2, s*o, s*(o+knee/2)**2/(2*knee)))


def comp(x, thr=-18.0, ratio=4.0, attack=10.0, release=80.0, knee=6.0, makeup=0.0, rms_ms=0.0, mix=1.0, sidechain=None):
    """Компрессор. attack/release в мс. rms_ms>0 — детектор по RMS (мягче), иначе по пику.
    mix<1 — параллельная компрессия. sidechain — сигнал-ключ той же длины (дакинг)."""
    s = mono(x if sidechain is None else sidechain)
    lvl = db(env(s, rms_ms)) if rms_ms else db(s)
    g = amp(_smooth(_gr(lvl, thr, ratio, knee), rise=release/1000, fall=attack/1000) + makeup)
    return x*(1-mix) + x*_col(g, x)*mix


def duck(bed, key, depth=6.0, attack=8.0, release=250.0):
    """Приглушить подложку (музыку) на depth дБ, пока звучит key (SFX). Длины выравниваются по bed."""
    k = pad(mono(key), len(bed))[:len(bed)]
    on = np.clip((db(env(k, 10)) - (db(peak(k)) - 30))/12, 0, 1)   # 0 — тишина, 1 — звук
    g = amp(_smooth(-depth*on, rise=release/1000, fall=attack/1000))
    return bed*_col(g, bed)


def limit(x, ceiling=-1.0, release=60.0, look=2.0):
    """Лимитер с упреждением: пик не выше ceiling dBFS (по сэмплам; true peak проверяй info())."""
    m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x)
    need = np.minimum(0, ceiling - db(m)); k = N(look/1000)
    need = minimum_filter1d(need, 2*k+1)
    g = np.minimum(_smooth(need, rise=release/1000, fall=look/1000/3), need)
    return x*_col(amp(g), x)


def gate(x, thr=-45.0, floor=-30.0, attack=1.0, release=60.0):
    """Экспандер-гейт: ниже thr (относительно пика) приглушает на floor дБ. Чистит шум между ударами."""
    lvl = db(env(x, 5)) - db(peak(x))
    g = np.where(lvl < thr, floor, 0.0)
    return x*_col(amp(_smooth(g, rise=attack/1000, fall=release/1000)), x)


def transient(x, attack=6.0, sustain=0.0):
    """Транзиент-шейпер: attack дБ к атаке, sustain дБ к хвосту. Без порога, от уровня не зависит."""
    l = db(mono(x)); fast = _smooth(l, 0.0005, 0.02); slow = _smooth(l, 0.02, 0.2)
    d = fast - slow
    g = attack*np.clip(d/12, 0, 1) + sustain*np.clip(-d/12, 0, 1)
    return x*_col(amp(g), x)


# ── сатурация ───────────────────────────────────────────────────────────────
SAT = {
    'tanh': np.tanh,                                                  # мягкий симметричный: нечётные гармоники
    'soft': lambda v: np.where(np.abs(v) < 1, 1.5*(v - v**3/3), np.sign(v)),   # кубический, мягче tanh
    'hard': lambda v: np.clip(v, -1, 1),                              # жёсткий клип: грязно, много верха
    'tube': lambda v: np.tanh(v + 0.3) - np.tanh(0.3),                # асимметрия: чётные гармоники, «тепло»
    'fold': np.sin,                                                   # вейвфолдер: металлический, синтовый
}


def saturate(x, drive=6.0, kind='tanh', mix=1.0, os=4):
    """Сатурация с передискретизацией ×os (без алиасинга) и выравниванием громкости по RMS."""
    g = amp(drive)
    up = sg.resample_poly(x, os, 1, axis=0)
    y = sg.resample_poly(SAT[kind](up*g), 1, os, axis=0)[:len(x)]
    y = sg.sosfilt(sg.butter(1, 10, 'high', fs=SR, output='sos'), y, axis=0)   # убрать DC от асимметрии
    # Асимметрия даёт не только DC: постоянная составляющая идёт за огибающей, и на коротком звуке это гул до 200–300 Гц
    # (замер: поп 888 Гц, tube 0,8 дБ — низ −37 → −15 дБ к RMS). Из продуктов искажения убирается всё ниже 0,7 от
    # нижней границы самого звука (ниже неё 1 % его энергии): гармоники остаются, низ самого звука не трогается.
    m = mono(x)[:N(0.5)]; P = np.abs(np.fft.rfft(m))**2; cf = np.cumsum(P)/max(float(P.sum()), 1e-20)
    floor = float(np.fft.rfftfreq(len(m), 1/SR)[min(len(cf) - 1, np.searchsorted(cf, 0.01))])
    k = float(np.sum(y*x)/max(np.sum(x*x), 1e-12)); r = y - k*x
    y = y - sg.sosfiltfilt(sg.butter(4, float(np.clip(0.7*floor, 80, 1000)), 'low', fs=SR, output='sos'), r, axis=0)   # без сдвига фазы — иначе гул не вычитается
    y *= rms(x)/rms(y)
    return x*(1-mix) + y*mix


def tape(x, drive=4.0, hf=14000, bump=2.0, wow_amt=1.0, hiss_db=None):
    """Лента: предыскажение → насыщение → коррекция, завал верха, подъём низа у головки, детонация, шипение."""
    y = eq(x, ('high', 3000, 5))
    y = saturate(y, drive, 'tanh')
    y = eq(y, ('high', 3000, -5), ('lp', hf), ('peak', 90, bump, 1.0), ('hp', 25))
    if wow_amt: y = wow(y, depth_ms=0.6*wow_amt, flutter_ms=0.04*wow_amt)
    if hiss_db is not None: y = y + _like(y, hiss(len(y)/SR, hiss_db))
    return y


def exciter(x, f=3500, drive=12.0, amount=-14.0):
    """Эксайтер: верх выше f насыщается и подмешивается, добавляя гармоник без простого подъёма EQ."""
    h = saturate(eq(x, ('hp24', f)), drive, 'tanh')
    return x + gain(eq(h, ('hp', f)), amount)


def bass_harmonics(x, f=150, drive=10.0, amount=-8.0):
    """Гармоники для низа: на динамиках телефона саб не слышен, а его обертоны — слышны (эффект недостающей основной)."""
    lo = eq(x, ('lp24', f))
    h = eq(saturate(lo, drive, 'tube'), ('hp', f), ('lp', 1200))
    return x + gain(h, amount)


# ── шумы ────────────────────────────────────────────────────────────────────
def noise(dur, slope=0.0, seed=None):
    """Шум с наклоном спектра slope дБ/окт: 0 белый, -3 розовый, -6 коричневый, +3 голубой. Пик = 1."""
    r = np.random.default_rng(seed) if seed is not None else rng
    n = N(dur); X = np.fft.rfft(r.standard_normal(n)); f = np.fft.rfftfreq(n, 1/SR); f[0] = f[1]
    X *= (f/1000)**(slope/6.0206); X[f < 15] = 0          # без DC и инфразвука
    y = np.fft.irfft(X, n)
    return y/peak(y)


def hiss(dur, level=-50.0):
    """Шипение ленты: белый шум с завалом низа и верха, на уровне level dBFS RMS."""
    y = eq(noise(dur), ('hp', 1500), ('lp', 12000))
    return y*amp(level)/rms(y)


def hum(dur, f0=50.0, level=-50.0, buzz=0.3):
    """Фон сети: f0 (50 Гц в России и Европе, 60 в США) с гармониками; buzz добавляет «жужжание»."""
    t = T(dur); y = sum(a*np.sin(2*np.pi*f0*k*t + k) for k, a in [(1, 1), (2, .6), (3, .35), (4, .2)])
    y = y + buzz*np.tanh(8*np.sin(2*np.pi*f0*2*t))*0.2
    return y*amp(level)/rms(y)


def crackle(dur, rate=6.0, level=-36.0, seed=None):
    """Треск винила: пуассоновский поток коротких щелчков с тяжёлым хвостом амплитуд."""
    r = np.random.default_rng(seed) if seed is not None else rng
    n = N(dur); y = np.zeros(n); t = r.exponential(1/rate)
    while t < dur:
        i = N(t); L = N(r.uniform(0.0003, 0.002))
        burst = r.standard_normal(L)*np.exp(-np.arange(L)/max(L/4, 1))*min(r.pareto(2.5)+0.2, 4)*r.choice([-1, 1])
        y[i:i+L] += burst[:n-i]; t += r.exponential(1/rate)
    y = eq(y, ('hp', 1200), ('lp', 9000))
    return y*amp(level)/max(peak(y), 1e-9)


def vinyl(dur, level=-40.0):
    """Пластинка: треск + редкие крупные щелчки + шипение + рокот вращения."""
    rumble = eq(noise(dur, -6), ('lp24', 40))*amp(level-6)
    return crackle(dur, 7, level) + crackle(dur, 0.6, level+8) + hiss(dur, level-8) + rumble


def room_tone(dur, level=-60.0):
    """Фон комнаты: тихий розовый шум без верха. «Тишина» под роликом звучит мертво, фон её оживляет."""
    y = eq(noise(dur, -3), ('hp', 40), ('lp', 5000))
    return y*amp(level)/rms(y)


# ── пространство ────────────────────────────────────────────────────────────
def ir(rt60=1.2, pre=0.012, damp=0.5, early=True, width=1.0, seed=1):
    """Синтетическая импульсная характеристика (стерео): затухающий шум, верх гаснет быстрее (damp 0…0,9),
    плавная плотность в первые мс, ранние отражения. RT60 — время спада на 60 дБ."""
    r = np.random.default_rng(seed); L = N(rt60*1.3); t = np.arange(L)/SR
    bands = [(sg.butter(2, 400, 'low', fs=SR, output='sos'), rt60*1.15),
             (sg.butter(2, [400, 4000], 'band', fs=SR, output='sos'), rt60),
             (sg.butter(2, 4000, 'high', fs=SR, output='sos'), max(rt60*(1-damp), 0.05))]
    chans = []
    for _ in range(2):
        n = r.standard_normal(L)
        y = sum(sg.sosfilt(s, n)*np.exp(-6.908*t/rt) for s, rt in bands)
        y *= 1 - np.exp(-t/0.004)                                     # нарастание плотности
        if early:
            for _k in range(10):
                i = N(r.uniform(0.003, min(0.06, rt60/3))); y[i] += r.choice([-1, 1])*r.uniform(0.3, 1)*np.sqrt(L)/40
        chans.append(np.concatenate([np.zeros(N(pre)), y]))
    h = np.stack(chans, 1); m, s = h.mean(1), (h[:, 0]-h[:, 1])/2*width
    h = np.stack([m+s, m-s], 1)
    return h/np.sqrt((h**2).sum()/2)


def reverb(x, rt60=1.2, wet=-12.0, pre=0.012, damp=0.5, hp=250, lp=9000, width=1.0, dry=True, h=None):
    """Реверберация свёрткой. wet — уровень эффекта в дБ. hp/lp режут возврат, чтобы не мутить низ и не шипеть.
    Результат длиннее входа на хвост. dry=False — только эффект (для хвостов и свеллов)."""
    h = ir(rt60, pre, damp, width=width) if h is None else h
    src = mono(x)
    w = np.stack([sg.fftconvolve(src if x.ndim == 1 else x[:, c], h[:, c]) for c in range(2)], 1)
    w = eq(w, ('hp', hp), ('lp', lp))*amp(wet)
    return w + pad(stereo(x), len(w)) if dry else w


def swell(x, rt60=1.5, wet=-6.0, **k):
    """Реверс-реверб: эффект нарастает к атаке и обрывается на ней. Возвращает (звук, сдвиг атаки в сек)."""
    w = reverb(reverse(x), rt60, wet, dry=False, **k)[::-1]
    at = len(w) - len(x)
    g = np.ones(len(w)); k2 = N(0.03); g[at:at+k2] = np.linspace(1, 0, min(k2, len(w)-at)); g[at+k2:] = 0
    out = w*g[:, None]; out[at:at+len(x)] += stereo(x)
    return out, at/SR


def tail(x, rt60=2.0, wet=-10.0, **k):
    """Хвост: звук как есть + длинное эхо пространства, которое переживает конец звука и склейку."""
    return reverb(x, rt60, wet, **k)


def delay(x, time=0.25, feedback=0.35, wet=-10.0, lp=5000, pingpong=True, repeats=8):
    """Эхо с фильтром в петле: каждый повтор тише и темнее. time в сек (по темпу: 60/BPM)."""
    y = stereo(x); out = pad(y.copy(), len(y)+N(time*repeats)); cur = y
    for k in range(1, repeats+1):
        cur = eq(cur, ('lp', lp))*feedback
        tap = cur.copy()
        if pingpong: tap[:, (k+1) % 2] *= 0.15
        i = N(time*k); out[i:i+len(tap)] += tap*amp(wet)/max(feedback, 1e-9)   # 1-й повтор на уровне wet
    return out


def pan(x, p=0.0):
    """Панорама −1…+1 с законом равной мощности; в центре оба канала равны исходнику."""
    th = (np.clip(p, -1, 1)+1)*np.pi/4; m = mono(x)
    return np.stack([m*np.cos(th), m*np.sin(th)], 1)*np.sqrt(2)


def pan_move(x, p0=-0.6, p1=0.6):
    """Панорама по времени (пролёт слева направо)."""
    p = np.linspace(p0, p1, len(x)); return pan(x, p)


def width(x, w=1.5):
    """Ширина через M/S: 0 — моно, 1 — как было, >1 — шире (проверяй в моно)."""
    x = stereo(x); m, s = x.mean(1), (x[:, 0]-x[:, 1])/2*w
    return np.stack([m+s, m-s], 1)


def haas(x, ms=12.0):
    """Эффект Хааса: задержка одного канала на 5–30 мс делает моно широким. В моно даёт гребёнку."""
    m = mono(x); k = N(ms/1000)
    return np.stack([pad(m, len(m)+k), np.concatenate([np.zeros(k), m])], 1)


# ── лоу-фай ─────────────────────────────────────────────────────────────────
def bitcrush(x, bits=8): q = 2**(bits-1); return np.round(x*q)/q


def downsample(x, rate=8000, aa=False):
    """Понижение частоты дискретизации удержанием сэмпла. aa=False — с алиасингом, специально грязно."""
    if aa: x = eq(x, ('lp24', rate*0.45))
    hold = SR/rate; idx = np.minimum((np.floor(np.arange(len(x))/hold)*hold).astype(int), len(x)-1)
    return x[idx]


def wow(x, rate=0.7, depth_ms=0.8, flutter_rate=9.0, flutter_ms=0.05, seed=3):
    """Детонация: медленное «плавание» высоты (wow, 0,5–2 Гц) и быстрое дрожание (flutter, 5–15 Гц)."""
    r = np.random.default_rng(seed); n = len(x); t = np.arange(n)/SR
    drift = np.interp(t, np.linspace(0, t[-1] if n > 1 else 1, 8), r.uniform(-0.5, 0.5, 8))
    d = (depth_ms*(0.5+0.5*np.sin(2*np.pi*rate*t)+0.3*drift) + flutter_ms*np.sin(2*np.pi*flutter_rate*t))*SR/1000
    idx = np.clip(np.arange(n) - d - depth_ms*SR/1000, 0, n-1)
    return per_ch(lambda c: np.interp(idx, np.arange(n), c), x)


def lofi(x, preset='cassette'):
    """Готовые цепочки: phone, radio, cassette, sampler (12 бит, 26 кГц), toy (8 бит, 11 кГц)."""
    if preset == 'phone':    return saturate(eq(x, ('hp24', 300), ('lp24', 3400), ('peak', 1500, 4, 1)), 8, 'hard', 0.6)
    if preset == 'radio':    y = saturate(eq(x, ('hp24', 500), ('lp24', 4000), ('peak', 1800, 3, 0.8)), 10, 'tanh'); return y + _like(y, hiss(len(y)/SR, -38))
    if preset == 'cassette': y = tape(x, 6, hf=9000, bump=2.5, wow_amt=2.0); return y + _like(y, hiss(len(y)/SR, -44))
    if preset == 'sampler':  return eq(bitcrush(downsample(x, 26000, aa=True), 12), ('lp', 11000))
    if preset == 'toy':      return eq(bitcrush(downsample(x, 11025), 8), ('hp', 200))
    raise ValueError(preset)


def _like(y, n):
    """Шум той же формы, что y (моно → в оба канала)."""
    n = pad(n, len(y))[:len(y)]
    return np.stack([n, n], 1) if y.ndim == 2 else n


# ── простые генераторы (инструменты — в synth.py) ───────────────────────────
def decay(dur, attack=0.001, tau=0.1):
    """Огибающая: линейная атака и экспоненциальный спад с постоянной tau."""
    t = T(dur); e = np.exp(-t/tau); k = max(1, N(attack)); e[:k] *= np.linspace(0, 1, k); return e


def tone(f, dur, shape='sine'):
    """Осциллятор; f — число или массив (глиссандо). shape: sine, tri, saw, square."""
    f = np.broadcast_to(np.asarray(f, float), (N(dur),)); ph = 2*np.pi*np.cumsum(f)/SR
    if shape == 'sine': return np.sin(ph)
    p = (ph/(2*np.pi)) % 1
    return {'tri': 4*np.abs(p-0.5)-1, 'saw': 2*p-1, 'square': np.sign(np.sin(ph))}[shape]


def glide(f0, f1, dur, tau=0.03):
    """Кривая высоты: экспоненциальный переход f0 → f1 с постоянной tau (питч-дроп импакта, «блуп»)."""
    t = T(dur); return f1 + (f0-f1)*np.exp(-t/tau)


def sweep(x, f_from, f_to, q=2.0, curve=1.0):
    """Плывущий полосовой фильтр (через STFT): центр идёт f_from → f_to экспоненциально."""
    def one(c):
        f, t, Z = sg.stft(c, SR, nperseg=1024, noverlap=896)
        p = np.clip(t/(len(c)/SR), 0, 1)**curve; fc = f_from*(f_to/f_from)**p; bw = fc/q
        H = np.exp(-0.5*((f[:, None]-fc[None, :])/(bw[None, :]/2))**2)
        return sg.istft(Z*H, SR, nperseg=1024, noverlap=896)[1][:len(c)]
    return per_ch(one, x)


# ── громкость и анализ (ITU-R BS.1770 / EBU R128) ────────────────────────────
_K = np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, 0.73248077421585],
               [1.0, -2.0, 1.0, 1, -1.99004745483398, 0.99007225036621]])   # K-фильтр для 48 кГц


def _blocks(x, win=0.4, hop=0.1):
    z = sg.sosfilt(_K, x, axis=0)**2; ms = z if z.ndim == 1 else z.sum(1)
    w, h = N(win), N(hop)
    if len(ms) < w: return np.array([ms.mean() if len(ms) else 1e-12])
    c = np.concatenate([[0], np.cumsum(ms)]); i = np.arange(0, len(ms)-w+1, h)
    return (c[i+w]-c[i])/w


def _L(e): return -0.691 + 10*np.log10(np.maximum(e, 1e-12))


def lufs(x):
    """Интегральная громкость с гейтингом (−70 LUFS и −10 LU). Короче 0,4 с — по всему файлу."""
    e = _blocks(x); l = _L(e); e = e[l > -70]
    if not len(e): return -70.0
    e2 = e[_L(e) > _L(e.mean()) - 10]
    return float(_L(e2.mean()))


def lufs_m(x):
    """Максимальная моментальная громкость (окно 0,4 с): для коротких SFX честнее интегральной."""
    return float(_L(_blocks(x)).max())


def true_peak(x):
    """Пик между сэмплами (передискретизация ×4), dBTP."""
    return float(db(peak(sg.resample_poly(x, 4, 1, axis=0))))


def centroid(x):
    """Спектральный центроид, Гц: «яркость» звука."""
    m = mono(x); S = np.abs(np.fft.rfft(m*np.hanning(len(m)))); f = np.fft.rfftfreq(len(m), 1/SR)
    return float((S*f).sum()/(S.sum()+1e-12))


def normalize(x, lufs=None, peak_db=None, tp=-1.0, mode='m'):
    """Громкость к цели: lufs (mode 'm' — моментальная макс., 'i' — интегральная) или peak_db.
    Если true peak выше tp: лимитер срезает не больше max_lim дБ (иначе портит атаку), остальное — гейном.
    Тогда громкость выйдет ниже цели: это честнее, чем раздавленный транзиент."""
    max_lim = 3.0
    if lufs is not None:
        cur = lufs_m(x) if mode == 'm' else globals()['lufs'](x); x = gain(x, lufs - cur)
    elif peak_db is not None:
        x = gain(x, peak_db - db(peak(x)))
    if tp is not None and true_peak(x) > tp:
        over = true_peak(x) - tp
        if over > max_lim: x = gain(x, -(over - max_lim))
        x = limit(x, tp - 0.3)
        for _ in range(3):                                   # добрать пики между сэмплами
            r = true_peak(x) - tp
            if r <= 0: break
            x = gain(x, -r - 0.05)
    return x


def info(x):
    return dict(dur=round(len(x)/SR, 3), ch=1 if x.ndim == 1 else x.shape[1], peak=round(float(db(peak(x))), 1),
                tp=round(true_peak(x), 1), lufs_i=round(lufs(x), 1), lufs_m=round(lufs_m(x), 1),
                onset_ms=round(onset(x)*1000, 1), bright_hz=int(centroid(x)), dc=round(float(np.mean(mono(x))), 4))


def onsets(x, thr=-35.0, gap=0.12, jump=8.0):
    """Атаки: быстрая огибающая обгоняет медленную на jump дБ и выше порога (от пика). Время в сек."""
    f = db(env(x, 2)); s = _smooth(f, 0.05, 0.05); ref = db(peak(x)) + thr
    hit = np.where((f - s > jump) & (f > ref))[0]; out = []
    for i in hit:
        if not out or i - out[-1] > N(gap): out.append(i)
    return [i/SR for i in out]


# ── CLI ─────────────────────────────────────────────────────────────────────
def _opt(a, k, d=None, cast=str):
    return cast(a[a.index(k)+1]) if k in a else d


def _cli_info(files):
    print(f"{'файл':42} {'сек':>6} {'кан':>3} {'пик':>6} {'TP':>6} {'LUFS-I':>7} {'LUFS-M':>7} {'старт мс':>8} {'ярк Гц':>7}")
    for p in files:
        i = info(load(p))
        print(f"{os.path.basename(p)[:42]:42} {i['dur']:6.2f} {i['ch']:3} {i['peak']:6.1f} {i['tp']:6.1f} {i['lufs_i']:7.1f} "
              f"{i['lufs_m']:7.1f} {i['onset_ms']:8.1f} {i['bright_hz']:7}")


def _cli_prep(a):
    src, dst = a[0], a[1]; x = load(src)
    if '--mono' in a: x = mono(x)
    x = cut(x, _opt(a, '--start', 0.0, float), _opt(a, '--end', None, float))
    if '--trim' in a: x = trim_silence(x, _opt(a, '--trim', -45.0, float))
    if '--hp' in a: x = eq(x, ('hp', _opt(a, '--hp', 40.0, float)))
    fi, fo = map(float, _opt(a, '--fade', '0.5,10').split(','))
    x = fade(x, fi, fo)
    x = normalize(x, lufs=_opt(a, '--lufs', None, float), tp=_opt(a, '--tp', -1.0, float),
                  peak_db=None if '--lufs' in a else -1.0)
    save(dst, x); i = info(x)
    print(f"→ {dst}: {i['dur']} с, LUFS-M {i['lufs_m']}, TP {i['tp']} dBTP, старт {i['onset_ms']} мс")


def _cli_slice(a):
    src, out = a[0], a[1]; x = load(src)
    on = onsets(x, _opt(a, '--thr', -35.0, float), _opt(a, '--gap', 0.12, float))
    base = os.path.splitext(os.path.basename(src))[0][:24].strip()
    for k, t0 in enumerate(on):
        t1 = on[k+1] if k+1 < len(on) else len(x)/SR
        seg = trim_silence(cut(x, max(0, t0-0.003), t1-0.003), -50, 0.003, 0.04)
        if len(seg) > N(0.01): save(os.path.join(out, f'{base}_{k+1:02d}.wav'), normalize(seg, peak_db=-1))
    print(f'{len(on)} атак → {out}: ' + ', '.join(f'{t:.2f}' for t in on))


def _cli_demo(a):
    """Примеры обработки на одном звуке (--src обязателен): фейды, EQ, динамика, сатурация, шумы, пространство, лоу-фай."""
    out = a[0]; src = _opt(a, '--src')
    if not src: print('нужен исходник: demo <папка> --src <файл>'); return
    s = lambda name, x: save(os.path.join(out, name+'.wav'), normalize(x, peak_db=-3, tp=-1))
    base = trim_silence(mono(load(src)))
    b = noise(0.5, -3)*0.5; raw = b[:N(0.25)]
    s('01_cut_no_fade_click', np.concatenate([raw, np.zeros(N(0.2)), raw]))
    s('01_cut_with_2ms_fade', np.concatenate([fade(raw, 2, 2), np.zeros(N(0.2)), fade(raw, 2, 2)]))
    for c in ('lin', 'exp', 'log', 'db'): s(f'01_fadeout_{c}', fade(noise(1.2, -3), 0, 1100, curve_out=c))
    s('02_eq_src', base); s('02_eq_thin_hp300', eq(base, ('hp24', 300)))
    s('02_eq_warm', eq(base, ('low', 200, 4), ('high', 6000, -6)))
    s('02_eq_bright_attack', eq(base, ('hp', 120), ('peak', 4000, 5, 1.0), ('high', 10000, 3)))
    rep = mix([(base, i*max(0.3, len(base)/SR*1.1), -2*i) for i in range(4)])
    s('03_comp_src', rep); s('03_comp_glue', comp(rep, -20, 2, 30, 150, makeup=4)); s('03_comp_squash', comp(rep, -30, 8, 0.5, 60, makeup=12))
    s('03_transient_more_attack', transient(rep, 9, -4)); s('03_transient_more_body', transient(rep, -6, 6))
    sine = tone(110, 1.0)*decay(1.0, 0.01, 0.4)
    for k in SAT: s(f'04_sat_{k}', saturate(sine, 14, k))
    s('04_tape', tape(base, 6)); s('04_exciter', exciter(base, 3000, 14, -10))
    for k, sl in (('white', 0), ('pink', -3), ('brown', -6)): s(f'05_noise_{k}', noise(2, sl)*0.5)
    s('05_hiss', hiss(2, -30)); s('05_hum50', hum(2, 50, -24)); s('05_vinyl', vinyl(3, -24)); s('05_room_tone', room_tone(2, -30))
    s('06_dry', base); s('06_room_short', reverb(base, 0.35, -14, damp=0.6)); s('06_hall', reverb(base, 2.4, -10, pre=0.03))
    s('06_reverse_swell', swell(base, 1.6)[0]); s('06_long_tail', tail(base, 3.5, -8))
    s('06_delay_pingpong', delay(base, 0.18, 0.45)); s('06_haas_wide', haas(base, 14))
    for p in ('phone', 'radio', 'cassette', 'sampler', 'toy'): s(f'07_lofi_{p}', lofi(stereo(base) if p == 'radio' else base, p))
    s('07_bitcrush_6bit', bitcrush(base, 6)); s('07_wow_flutter', wow(tone(440, 2)*0.5, 0.8, 3, 9, 0.2))
    print('demo →', out, len([f for f in os.listdir(out) if f.endswith('.wav')]), 'файлов')


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['help']
    {'info': _cli_info, 'prep': _cli_prep, 'slice': _cli_slice, 'demo': _cli_demo}.get(
        cmd, lambda *_: print(__doc__))(a)
