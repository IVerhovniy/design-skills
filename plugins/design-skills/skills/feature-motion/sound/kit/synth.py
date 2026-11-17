#!/usr/bin/env python3
"""synth.py — инструменты: синтезаторы, ударные, импакты, райзеры, свиши, модальные удары, звуки интерфейса.

Каждый инструмент — функция от ноты и длительности, возвращает float-массив 48 кГц (моно или (n, 2)).
Ноты: 'A1', 'C#3', 'Eb2' или Гц. Тональные слои настраивай в одну ноту, тогда они не бьются друг о друга.

Синтез — сырьё для слоёв, а не готовый звук. Сильнее всего он работает поверх записей из библиотеки
(mixer.stack): записи дают реализм и шум материала, синтез — точный низ, тон и форму.

    python3 synth.py demo <папка>      все инструменты, с листом спектрограмм demo.png
"""
import os, sys
import numpy as np
import sfx as S
import dsp as D
from dsp import hz, env, adsr, lfo, SR


def _fin(x, peak=-1.0, hp=18):
    """Чистовая: убрать DC и инфразвук, нормировать пик."""
    x = S.eq(x, ('hp', hp)) if hp else x
    return S.normalize(x, peak_db=peak, tp=peak)


def pink(dur, seed=None): return S.noise(dur, -3, seed)
def white(dur, seed=None): return S.noise(dur, 0, seed)


# ── общий голос ─────────────────────────────────────────────────────────────
def voice(note, dur, wave='saw', unison=1, detune=18.0, sub=0.0, noise=0.0,
          cutoff=900.0, res=0.25, env_amt=3.0, filt='ladder', drive=1.5,
          amp=(0.005, 0.3, 0.7, 0.4), fenv=(0.003, 0.35, 0.2, 0.4),
          pitch_env=(0.0, 0.05), vibrato=(5.5, 0.0), glide_to=None, dcw=None, fm_ratio=2.0, fm_index=None):
    """Субтрактивный голос: осциллятор(ы) → фильтр с огибающей → усилитель с огибающей.
    wave: saw, square, tri, sine, pd_saw, pd_square, pd_reso, fm. unison>1 — суперсо (стерео).
    env_amt — на сколько октав огибающая открывает фильтр. pitch_env=(полутоны, время) — удар высоты в начале.
    glide_to — нота, к которой высота плывёт за всю длину. dcw — огибающая/число для pd_*, fm_index — для fm."""
    n = S.N(dur); f0 = hz(note); t = np.arange(n)/SR
    f = np.full(n, float(f0))
    if glide_to is not None: f = f0*(hz(glide_to)/f0)**(t/max(dur, 1e-9))
    if pitch_env[0]: f = f*D.st_ratio(pitch_env[0]*np.exp(-t/max(pitch_env[1], 1e-4)))
    if vibrato[1]: f = f*D.cents_ratio(lfo(dur, vibrato[0], 'sine', vibrato[1]))
    if wave.startswith('pd_'):
        sh = {'pd_saw': 'saw', 'pd_square': 'square', 'pd_reso': 'reso_saw'}[wave]
        x = D.pd(f, dur, adsr(dur, *fenv) if dcw is None else dcw, sh)
    elif wave == 'fm':
        x = D.fm(f, dur, fm_ratio, adsr(dur, *fenv)*4 if fm_index is None else fm_index)
    elif unison > 1:
        x = D.unison(f, dur, wave, unison, detune)
    else:
        x = D.osc(f, dur, wave)
    if sub: x = x + sub*(D.osc(f/2, dur, 'square')[:, None] if x.ndim == 2 else D.osc(f/2, dur, 'square'))
    if noise: x = x + noise*(np.stack([white(dur), white(dur)], 1) if x.ndim == 2 else white(dur))
    if filt:
        fc = cutoff*2**(env_amt*adsr(dur, *fenv))
        x = D.ladder(x, fc, res, drive) if filt == 'ladder' else D.svf(x, fc, res, filt, drive*0.3)
    a = adsr(dur, *amp)
    return x*(a[:, None] if x.ndim == 2 else a)


# ── низ ─────────────────────────────────────────────────────────────────────
def sub_drop(note='A0', dur=1.6, start=4.0, drop=0.25, decay=1.0, harm=0.35, drive=4.0):
    """Саб-дроп: синус падает с note·start до note за ~drop с, затем звенит decay с.
    harm — доля 2-й и 3-й гармоник: без них саб не слышен на телефоне. Тянуть в тональность трека."""
    n = S.N(dur); t = np.arange(n)/SR; f1 = hz(note)
    f = f1 + (f1*start - f1)*np.exp(-t/(drop/4))
    x = np.sin(np.cumsum(f)/SR*D.TAU)
    a = env([(0.003, 1, 0), (decay, 0.0, -4.5)], dur=dur)
    x = D.harmonics(x, (1, harm*0.7, harm*0.45)) if harm else x
    x = S.saturate(x, drive, 'tanh') if drive else x
    return _fin(x*a, hp=20)


def kick(note='G1', dur=0.9, punch=7.0, tau=0.018, click=0.5, decay=0.45, drive=6.0):
    """Кик/удар тела: синус с быстрым питч-дропом (×punch → note за ~4·tau) + щелчок контакта."""
    n = S.N(dur); t = np.arange(n)/SR; f1 = hz(note)
    f = f1*(1 + (punch - 1)*np.exp(-t/tau))
    body = np.sin(np.cumsum(f)/SR*D.TAU)*env([(0.001, 1, 0), (decay, 0, -5)], dur=dur)
    ck = D.svf(white(dur), 4500, 0.3, 'bpn')*np.exp(-t/0.0025) + 0.6*np.sin(D.TAU*1700*t)*np.exp(-t/0.004)
    x = S.saturate(body + click*ck, drive, 'tanh')
    return _fin(x, hp=25)


def boom(note='A0', dur=4.5, size=1.0, crack=0.5, debris=0.25, tail=-5.0, seed=3):
    """Взрыв/бум из четырёх слоёв: саб-дроп (сухой), тело — розовый шум через лестничный фильтр,
    закрывающийся с 3 кГц до 90 Гц, щелчок-трещина и осыпь. Пространство только на теле и щелчке. → стерео."""
    n = S.N(dur); t = np.arange(n)/SR; r = np.random.default_rng(seed)
    sub = sub_drop(note, dur, 3.0, 0.3, 1.7*size, 0.3, 3)
    nz = np.stack([pink(dur, seed), pink(dur, seed+1)], 1)
    fc = 90 + 2900*env([(0.6*size, 0, -4.5)], start=1.0, dur=dur)
    body = D.ladder(nz, fc, 0.22, 2.0)*env([(0.0015, 1, 0), (1.5*size, 0, -4)], dur=dur)[:, None]
    rumble = S.eq(np.stack([S.noise(dur, -6, seed+7), S.noise(dur, -6, seed+8)], 1), ('lp24', 160), ('hp', 28))
    rumble = rumble*env([(0.05, 1, -2), (2.6*size, 0, -3)], dur=dur)[:, None]
    body = S.saturate(body, 8, 'tube')
    ck = D.allpass_chain(D.svf(white(dur, seed+2), 2500, 0.1, 'hp')*np.exp(-t/0.006), 6, -0.5)
    deb = S.crackle(dur, 40, -10, seed)*env([(1.6*size, 0, -3)], start=1.0, dur=dur)
    deb = S.eq(deb, ('hp', 700), ('lp', 7000))
    wet = S.reverb(body*0.8 + crack*S.stereo(ck), 3.4*size, tail, damp=0.55, hp=160, lp=7000, dry=False)
    x = S.mix([(S.stereo(sub), 0, 0), (body, 0, -2), (S.width(rumble, 0.6), 0, -9), (S.stereo(ck), 0, -14 + 10*crack), (S.pan(deb, 0.2), 0.02, -22 + 12*debris),
               (wet, 0, 0)], dur)
    return _fin(x)


def braam(note='C1', dur=3.5, voices=7, bright=1.0, grit=9.0, drop_st=-1.0, seed=2):
    """Браам: низкая медная стена. Суперсо на note + октава выше, лестничный фильтр раскрывается на атаке,
    тяжёлая ламповая сатурация, рычание 7 Гц, к концу высота сползает на drop_st. → стерео."""
    n = S.N(dur); t = np.arange(n)/SR; f = hz(note)
    pitch = f*D.st_ratio(drop_st*np.clip((t - dur*0.45)/(dur*0.55), 0, 1)**2)
    low = D.unison(pitch, dur, 'saw', voices, 14, 0.6, seed=seed)
    oct_ = D.unison(pitch*2, dur, 'saw', max(3, voices-2), 20, 0.9, seed=seed+5)*0.55
    sq = D.osc(pitch, dur, 'square')*0.35
    x = low + oct_ + sq[:, None]
    fc = 140 + bright*2200*env([(0.12, 1, -1.5), (0.9, 0.35, -3), (dur, 0.2, 0)], dur=dur)
    x = D.ladder(x, fc*(1 + 0.08*lfo(dur, 7, 'sine')), 0.38, 2.2)
    x = S.saturate(x, grit, 'tube')
    a = env([(0.06, 1, -2), (dur - 1.2, 0.85, 0), (1.1, 0, -3)], dur=dur)*(1 + 0.12*lfo(dur, 7, 'sine'))
    x = x*a[:, None]
    x = S.eq(x, ('hp', 30), ('peak', 3200, -3, 1.2), ('low', 120, 2))
    return _fin(S.reverb(x, 2.2, -12, pre=0.02, damp=0.6, hp=200)[:n + S.N(1.0)])


# ── напряжение и движение ───────────────────────────────────────────────────
def shepard(dur=8.0, up=True, base='C2', octaves=7, per_oct=3.0, spread=0.0):
    """Глиссандо Шепарда — Риссе: бесконечно поднимающийся (или опускающийся) тон. Компоненты в октавах,
    громкость каждой — колокол по лог. частоте, поэтому края не слышны. per_oct — секунд на октаву."""
    n = S.N(dur); t = np.arange(n)/SR; f0 = hz(base); x = np.zeros(n)
    move = (t/per_oct)*(1 if up else -1)
    for k in range(octaves):
        pos = (k + move) % octaves                                   # положение компоненты в октавах 0…octaves
        f = f0*2**pos
        w = np.exp(-0.5*((pos - octaves/2)/(octaves/5))**2)          # колокол по октавам
        ph = np.cumsum(f)/SR*D.TAU
        x += w*np.sin(ph)
    x = S.stereo(x) if not spread else D.mod_delay(S.stereo(x), 0.004 + 0.002*lfo(dur, 0.2, 'sine'), mix=0.5)
    return _fin(x)


def riser(dur=4.0, note='A2', octaves=1.0, kind='combo', seed=4):
    """Райзер: тон поднимается на octaves, фильтр раскрывается, тремоло ускоряется (2→18 Гц),
    шум со свипом полосы, громкость нарастает к концу и обрывается — сразу за ним должен быть удар. → стерео."""
    n = S.N(dur); t = np.arange(n)/SR; p = t/dur
    parts = []
    if kind in ('synth', 'combo'):
        f = hz(note)*2**(octaves*p**1.6)
        s = D.unison(f, dur, 'saw', 5, 22, 0.8, seed=seed)
        s = S.eq(D.ladder(s, 200*40**(p**1.8), 0.45, 1.8), ('hp24', 170))*0.6
        trem = 1 - 0.45*(0.5 + 0.5*lfo(dur, 2 + 16*p**2, 'sine'))
        parts.append(s*trem[:, None])
    if kind in ('noise', 'combo'):
        nz = np.stack([white(dur, seed), white(dur, seed+1)], 1)
        nz = D.svf(nz, 350*30**(p**1.5), 0.55 + 0.35*p, 'bpn')
        low = S.eq(np.stack([S.noise(dur, -6, seed+2), S.noise(dur, -6, seed+3)], 1), ('lp24', 140), ('hp', 30))
        parts.append(nz*1.0 + 0.8*low*(p**2)[:, None])
    x = sum(parts)
    x = x*(env([(dur*0.98, 1, 3.2), (dur*0.02, 0.9, 0)], start=0.02, dur=dur))[:, None]
    return _fin(S.fade(x, 0, 6, curve_out='lin'))


def whoosh(dur=1.2, peak=0.55, f_lo=250.0, f_hi=3200.0, speed=30.0, dist=2.0, tone=None, seed=5):
    """Свиш-пролёт: розовый шум с полосой, которая светлеет при приближении, плюс точный Доплер
    (задержка, громкость 1/d, поглощение воздуха, панорама). tone='A3' добавляет резонанс-тон. → стерео."""
    n = S.N(dur); t = np.arange(n)/SR
    e = np.where(t < peak*dur, (t/(peak*dur))**2.2, ((dur - t)/((1 - peak)*dur))**1.6)
    x = D.svf(pink(dur, seed), f_lo*(f_hi/f_lo)**e, 0.35, 'bpn') + 0.35*D.svf(white(dur, seed+1), 6000, 0.1, 'hp')*e**2
    x = x + 0.9*S.eq(S.noise(dur, -6, seed+2), ('lp24', 420), ('hp', 35))*e**1.3
    if tone: x = x + 0.5*D.resonator(x*0.3, tone, 0.97, 0.3)
    st = -speed*peak*dur
    y = D.doppler(x, dur + 0.05, speed, dist, st)
    return _fin(y[:n]*np.clip(e*1.5, 0, 1)[:, None]**0.5)


def zap(f0=5000.0, f1=180.0, dur=0.45, fb=0.8, disp=0.5):
    """Лазер/«пью»: FM-свип вниз с обратной связью + дисперсия импульса через цепочку all-pass."""
    t = np.arange(S.N(dur))/SR
    f = f1 + (f0 - f1)*np.exp(-t/(dur/5))
    x = D.fm(f, dur, 1.5, 2.0*np.exp(-t/(dur/3)), fb)*env([(0.001, 1, 0), (dur, 0, -3)], dur=dur)
    imp = np.zeros(len(t)); imp[0] = 1.0
    chirp = D.allpass_chain(imp, 96, 0.82)
    chirp = chirp/(S.peak(chirp) + 1e-9)
    return _fin(x + disp*chirp)


# ── модальные удары (физика предмета) ───────────────────────────────────────
def _plate(n=24, aspect=1.37):
    r = sorted({(m*m + (k*k)*aspect*aspect) for m in range(1, 7) for k in range(1, 7)})
    r = np.array(r[:n], float); return r/r[0]


MODES = {  # отношения частот мод
    'bar':      [1, 2.756, 5.404, 8.933, 13.344, 18.638],                         # свободный брусок: ксилофон, металлофон
    'membrane': [1, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.600, 3.652, 4.060, 4.154],  # круглая мембрана: том, бочка
    'bell':     [0.5, 1, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166, 5.433, 6.796, 8.215],  # колокол: hum, prime, терция…
    'glass':    [1, 2.32, 4.25, 6.63, 9.38, 12.9],                                # бокал, чаша
    'plate':    list(_plate()),                                                   # лист металла, тарелка
}
MATERIALS = {  # (моды, затухание основной, рост затухания с частотой alpha, жёсткость удара Гц)
    'wood':     ('bar', 0.12, 1.1, 3000), 'plastic': ('bar', 0.05, 1.0, 5000), 'glass': ('glass', 1.3, 0.55, 9000),
    'ceramic':  ('bar', 0.45, 0.8, 8000), 'metal': ('plate', 2.2, 0.35, 7000), 'bell': ('bell', 5.0, 0.45, 6000),
    'drum':     ('membrane', 0.35, 0.9, 2500), 'tube': ('bar', 3.0, 0.3, 5000), 'glock': ('bar', 1.8, 0.6, 8000),
}


def modal(note='A4', dur=None, material='glass', hardness=1.0, decay=1.0, pos=0.31, seed=7, inharm=0.0):
    """Удар по предмету: сумма затухающих мод с физическими соотношениями частот.
    hardness — жёсткость молотка (больше — ярче), decay — множитель длины звона,
    pos — точка удара (гасит моды с узлом в этой точке), inharm — разброс частот мод (ржавый металл)."""
    kind, tau0, alpha, fh = MATERIALS[material]
    rat = np.array(MODES[kind], float); f0 = hz(note); r = np.random.default_rng(seed)
    rat = rat*(1 + inharm*r.uniform(-0.03, 0.03, len(rat)))
    fr = f0*rat; keep = fr < SR*0.45; fr, rat = fr[keep], rat[keep]
    taus = tau0*decay/rat**alpha
    dur = dur or float(min(8.0, taus.max()*5 + 0.05)); t = np.arange(S.N(dur))/SR
    amps = 1/np.sqrt(1 + (fr/(fh*hardness))**4) * np.abs(np.sin(np.pi*(np.arange(len(fr)) + 1)*pos) + 0.15)
    x = np.zeros(len(t))
    for f, tau, a in zip(fr, taus, amps):
        x += a*np.sin(D.TAU*f*t + r.uniform(0, D.TAU))*np.exp(-t/tau)
    contact = D.svf(white(dur, seed), min(fh*hardness, 16000), 0.2, 'bpn')*np.exp(-t/(0.0008/hardness))
    x = x/(S.peak(x) + 1e-9) + 0.25*contact
    return _fin(S.fade(x, 0.3, 5), hp=40)


def pluck(note='A3', dur=1.5, bright=0.6, decay=0.996, seed=8):
    """Щипок (Карплус — Стронг): шумовой импульс в резонаторе. bright — яркость атаки и звона."""
    burst = white(0.02, seed)*np.hanning(S.N(0.02))
    burst = D.onepole(burst, 600 + 12000*bright)
    x = D.resonator(S.pad(burst, S.N(dur)), note, decay, 0.6 - 0.5*bright)
    return _fin(S.fade(x, 0, 30))


def fm_bell(note='E5', dur=3.0, ratio=3.5, index=5.0, decay=1.4):
    """FM-колокол (классика DX7): несущая и модулятор в негармоническом отношении, индекс гаснет быстрее громкости."""
    t = np.arange(S.N(dur))/SR
    x = D.fm(note, dur, ratio, index*np.exp(-t/(decay*0.35)))*np.exp(-t/decay)
    x = x + 0.3*D.fm(hz(note)*2.01, dur, ratio*1.002, index*0.5*np.exp(-t/(decay*0.2)))*np.exp(-t/(decay*0.6))
    return _fin(S.fade(x, 0.5, 20))


def fm_metal(note='A2', dur=2.0, ratio=1.414, index=6.0, fb=0.6, decay=0.8):
    """Металлический лязг: FM с иррациональным отношением и обратной связью, плюс сдвиг частоты для «ржавчины»."""
    t = np.arange(S.N(dur))/SR
    x = D.fm(note, dur, ratio, index*np.exp(-t/(decay*0.3)), fb)*np.exp(-t/decay)
    x = x + 0.5*D.freq_shift(x, 37)
    return _fin(S.fade(x, 0.3, 30))


def pd_voice(note='A2', dur=1.5, shape='reso_saw', dcw_from=0.9, dcw_to=0.1, dcw_time=0.5, amp=(0.003, 0.4, 0.5, 0.4)):
    """Голос на фазовых искажениях: DCW-огибающая открывает и закрывает «фильтр» без фильтра —
    резонансный, стеклянный характер Casio CZ."""
    d = env([(dcw_time, dcw_to, -3)], start=dcw_from, dur=dur)
    x = D.pd(note, dur, d, shape)*adsr(dur, *amp)
    return _fin(x)


def soft(name='pop', seed=3):
    """Мягкая интерфейсная палитра кита (как make_sfx.py): чистые тональные звуки — основа игрового и «милого» жанров.
    tap — стеклянный щелчок с крошечным телом; pop — «блуп» 520→680 Гц; type — тик; whoosh — воздушный свиш 0,5 с;
    swoosh — короткий; coins — россыпь колокольчиков 2,6–4,6 кГц; riser — тональный подъём 400→900 Гц;
    success — две ноты маримбы (A5, E6); hit — мягкий низкий тук 130→70 Гц; tear — бумажный разрыв."""
    r = np.random.default_rng(seed + sum(map(ord, name))); tt = lambda d: np.arange(int(SR*d))/SR
    def e_(n, a, d):
        e = np.exp(-np.arange(n)/SR/d); k = max(1, int(SR*a)); e[:k] *= np.linspace(0, 1, k); return e
    bp = lambda x, lo, hi: S.eq(x, ('hp', lo), ('lp', hi))
    if name == 'tap':
        T = tt(0.06); n = len(T); y = bp(r.normal(size=n), 2500, 7000)*e_(n, .0003, .0025)*.9 + np.sin(2*np.pi*190*T)*e_(n, .001, .012)*.5; pk = .45
    elif name == 'pop':
        T = tt(0.12); n = len(T); ph = 2*np.pi*np.cumsum(520 + 160*(1 - np.exp(-T/0.02)))/SR
        y = S.eq((np.sin(ph) + .18*np.sin(2*ph))*e_(n, .004, .035), ('lp', 3500)); pk = .38
    elif name == 'type':
        T = tt(0.03); n = len(T); y = bp(r.normal(size=n), 3000, 8000)*e_(n, .0002, .003); pk = .25
    elif name == 'whoosh':
        T = tt(0.5); n = len(T); y = np.zeros(n); seg = 2048
        for i in range(0, n, seg):
            fc = 500 + 2200*(i/n); m = min(seg, n - i); y[i:i + m] = bp(r.normal(size=m), fc*.6, fc*1.6)
        y = S.eq(y*np.sin(np.pi*T/T[-1])**2, ('lp', 6000)); pk = .35
    elif name == 'swoosh':
        T = tt(0.26); y = bp(r.normal(size=len(T)), 1200, 6000)*np.sin(np.pi*T/T[-1])**2; pk = .22
    elif name == 'coins':
        y = np.zeros(SR)
        for _ in range(18):
            st = int(r.uniform(0, .75)*SR); T = tt(.18); fr = r.uniform(2600, 4600)
            seg = (np.sin(2*np.pi*fr*T) + .35*np.sin(2*np.pi*fr*2.41*T))*e_(len(T), .001, .05)*r.uniform(.3, 1); y[st:st + len(seg)] += seg[:SR - st]
        pk = .35
    elif name == 'riser':
        T = tt(0.7); y = np.sin(2*np.pi*np.cumsum(400 + 500*T/T[-1])/SR)*(T/T[-1])**2; pk = .2
    elif name == 'success':
        T = tt(0.6); y = np.zeros(len(T))
        for fr, d in ((880, 0), (1318.5, .09)):
            k = int(d*SR); T2 = T[:len(T) - k]; y[k:] += (np.sin(2*np.pi*fr*T2) + .25*np.sin(2*np.pi*fr*4*T2))*e_(len(T2), .002, .12)
        pk = .35
    elif name == 'hit':
        T = tt(0.35); y = S.eq(np.sin(2*np.pi*np.cumsum(70 + 60*np.exp(-T/0.03))/SR)*e_(len(T), .002, .09), ('lp', 800)); pk = .5
    elif name == 'tear':
        T = tt(0.24); n = len(T); y = np.zeros(n)
        for g in np.sort(r.uniform(0, .19, 70)):
            st = int(g*SR); L = int(SR*.004); y[st:st + L] += (r.normal(size=L)*np.exp(-np.arange(L)/SR/.0008)*r.uniform(.4, 1))[:n - st]
        y = S.eq(bp(y + r.normal(size=n)*np.clip(np.sin(np.pi*np.clip(T/.2, 0, 1)), 0, 1)*.25, 1500, 9000), ('hp', 900))*e_(n, .002, .12); pk = .5
    else:
        raise ValueError(name)
    k = int(SR*0.004); y[-k:] *= np.linspace(1, 0, k)
    return y/(np.abs(y).max() + 1e-9)*pk


def room_tone(dur=10.0, kind='air', seed=1):
    """Комнатный тон для подложки светлых жанров (это и есть шум, синтез тут честен). Стерео: каналы — разные шумы.
    air — воздух светлой комнаты (розовый шум 180–7000 Гц, медленное дыхание ±2 дБ); hum — комната с техникой
    (60–2500 Гц, наклон −4,5 дБ/окт); tape — плёнка (шипение, редкий треск, рокот вращения)."""
    n = S.N(dur)
    if kind == 'tape':
        ch = [S.hiss(dur, -40) + S.crackle(dur, 4.0, -40, seed + c) + S.eq(S.noise(dur, -6, seed + 9 + c), ('lp24', 60))*S.amp(-38) for c in (0, 1)]
    else:
        slope, lo, hi = (-3.0, 180, 7000) if kind == 'air' else (-4.5, 60, 2500)
        ch = [S.eq(S.noise(dur, slope, seed + c), ('hp24', lo), ('lp24', hi)) for c in (0, 1)]
    y = np.stack(ch, 1)
    if kind != 'tape': y *= S.amp(2.0*D.lfo(dur, 0.06, 'smooth', 1, seed=seed))[:n, None]
    return y/max(S.peak(y), 1e-9)*S.amp(-6)


def drone(note='D1', dur=8.0, bright=0.4, motion=0.15, seed=9):
    """Дрон: пила и синус в унисоне, медленный фейзер, сдвинутые по частоте копии дают биения, шумовая подложка."""
    n = S.N(dur)
    base = D.unison(note, dur, 'saw', 5, 9, 0.7, 2.0, seed)
    base = D.ladder(base, 220 + 900*bright*(1 + 0.4*lfo(dur, motion, 'smooth', 1, seed=seed)), 0.3, 1.5)
    s = D.osc(note, dur, 'sine')*0.6
    x = base + s[:, None] + 0.25*D.freq_shift(base, 0.7)
    x = D.phaser(x, 0.07, 0.6, 600, 6, 0.4, 0.4)
    nz = S.eq(np.stack([pink(dur, seed), pink(dur, seed+1)], 1), ('lp', 1500))*0.05
    x = (x + nz)*env([(dur*0.3, 1, -1), (dur*0.4, 1, 0), (dur*0.3, 0, -1)], dur=dur)[:, None]
    return _fin(x)


def pad(notes=('C3', 'G3', 'E4'), dur=6.0, wave='saw', bright=0.35):
    """Пэд-аккорд: суперсо на каждую ноту, мягкий фильтр, медленная атака, хорус."""
    x = sum(D.unison(nt, dur, wave, 5, 12, 0.9, 3.0, seed=i) for i, nt in enumerate(notes))
    x = D.ladder(x, 300 + 2500*bright, 0.15, 1.2)
    x = x*adsr(dur, 1.2, 1.0, 0.8, 1.8)[:, None]
    x = D.mod_delay(x, 0.012 + 0.003*lfo(dur, 0.3, 'sine'), mix=0.35)
    return _fin(x)


# ── интерфейс ───────────────────────────────────────────────────────────────
def ui_tap(note='E6', material='glass', hardness=1.2):
    """Тап: короткий модальный удар, низ срезан, 30–60 мс."""
    x = modal(note, 0.08, material, hardness, 0.06 if material != 'plastic' else 0.5)
    return _fin(S.fade(S.eq(x, ('hp', 300)), 0, 15))


def ui_pop(note='A5', up=7.0, dur=0.11):
    """Поп появления: синус с быстрым подъёмом высоты на up полутонов и PD-резонансом в атаке."""
    t = np.arange(S.N(dur))/SR; f = hz(note)*D.st_ratio(up*(1 - np.exp(-t/0.012)) - up*0.3)
    x = np.sin(np.cumsum(f)/SR*D.TAU) + 0.25*D.pd(f, dur, np.exp(-t/0.01)*0.8, 'reso_tri')
    x = x*env([(0.003, 1, -1), (dur - 0.003, 0, -4)], dur=dur)
    return _fin(S.eq(x, ('hp', 200)))


def ui_toggle(on=True, note='C6', material='plastic'):
    """Переключатель: «вкл» на 2 полутона выше «выкл», два микро-удара (ход и упор)."""
    f = hz(note)*D.st_ratio(2 if on else -2)
    a = ui_tap(f, material); b = ui_tap(f*D.st_ratio(5 if on else -5), material)
    return _fin(S.mix([(a, 0, -4), (b, 0.028, 0)]))


def ui_confirm(note='C5', interval=(0, 4, 7), material='glock', gap=0.07):
    """Подтверждение: восходящее арпеджио из модальных ударов (мажор по умолчанию)."""
    items = [(modal(hz(note)*D.st_ratio(s), 0.8, material, 1.0, 0.5), i*gap, -2*i) for i, s in enumerate(interval)]
    return _fin(S.fade(S.mix(items), 0, 80))


def ui_error(note='E3', material='wood'):
    """Ошибка: два низких глухих удара с малой секундой вниз."""
    a = modal(note, 0.25, material, 0.7, 1.5); b = modal(hz(note)*D.st_ratio(-1), 0.3, material, 0.7, 1.5)
    return _fin(S.mix([(a, 0, 0), (b, 0.11, -1)]))


# ── демо ────────────────────────────────────────────────────────────────────
def demo(out):
    import see
    os.makedirs(out, exist_ok=True)
    items = {
        'sub_drop_A0': sub_drop('A0'), 'kick_G1': kick('G1'), 'boom_A0': boom('A0'), 'braam_C1': braam('C1'),
        'shepard_up': shepard(8), 'riser_combo': riser(4), 'whoosh_doppler': whoosh(1.2), 'whoosh_tone_A3': whoosh(1.4, tone='A3'),
        'zap': zap(), 'modal_glass_E5': modal('E5', material='glass'), 'modal_metal_A3': modal('A3', material='metal'),
        'modal_bell_C4': modal('C4', material='bell'), 'modal_drum_A2': modal('A2', material='drum'),
        'modal_wood_A4': modal('A4', material='wood'), 'pluck_A3': pluck('A3'), 'fm_bell_E5': fm_bell('E5'),
        'fm_metal_A2': fm_metal('A2'), 'pd_reso_A2': pd_voice('A2'), 'pd_saw_bass_A1': pd_voice('A1', 1.2, 'saw', 0.95, 0.2, 0.3),
        'voice_saw_A2': voice('A2', 1.5, 'saw', 5), 'drone_D1': drone('D1', 8), 'pad_Cmaj': pad(),
        'ui_tap_glass': ui_tap(), 'ui_pop': ui_pop(), 'ui_toggle_on': ui_toggle(True), 'ui_toggle_off': ui_toggle(False),
        'ui_confirm': ui_confirm(), 'ui_error': ui_error(),
    }
    for k, v in items.items(): S.save(os.path.join(out, k + '.wav'), v)
    return items


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'demo':
        it = demo(sys.argv[2]); print('→', sys.argv[2], len(it), 'файлов')
    else:
        print(__doc__)
