#!/usr/bin/env python3
"""resynth.py — синтез новых звуков из записей: любая запись становится инструментом.

    sampler      ноты, аккорды и мелодии любым звуком (вариспид — живее, pitch — длина та же)
    grain_pad    пэд-облако из гранул, высоты гранул выбираются из аккорда
    grain_riser  райзер из гранул: плотность, высота, яркость и ширина растут к удару
    grain_whoosh пролёт: проход по записи гранулами, полоса светлеет к середине, точный Доплер
    shatter      звук рассыпается на осколки: атака остаётся, следом осыпь коротких гранул
    grain_freeze заморозка гранулами: момент записи тянется и мерцает
    wavetable    волновая таблица из записи: кадры записи — циклы осциллятора, сканирование меняет тембр
    reso_chord   резонаторы в аккорд: шум, удар или механика начинают звучать аккордом
    spectral_pad заморозка спектра, разложенная по нотам аккорда
    blend        перетекание одного звука в другой по спектру

Источник — код библиотеки, путь, массив или 'synth:...'. Ноты — 'A2', 'C#4'; аккорды — ('C3', 'E3', 'G3')
или имя: 'Cmaj', 'Am', 'Fmaj7', 'Dm7', 'Gsus4', 'C5' (квинта).

    python3 resynth.py demo <папка>      22 новых звука из библиотеки, с листом спектрограмм
"""
import os, re, sys
import numpy as np
import sfx as S
import dsp as D
import morph as M
from dsp import SR

_NOTE_RE = re.compile(r'^[A-G][#b]?\d$')
_CHORDS = {'maj': (0, 4, 7), 'm': (0, 3, 7), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), '7': (0, 4, 7, 10),
           'sus2': (0, 2, 7), 'sus4': (0, 5, 7), '5': (0, 7, 12), 'dim': (0, 3, 6), 'add9': (0, 4, 7, 14)}


def load(src):
    import mixer as X
    return X.load(src)


def chord(c, octave=3):
    """'Am' → частоты A3, C4, E4; кортеж нот ('C3', 'E3') или Гц → частоты."""
    if not isinstance(c, str): return tuple(D.hz(v) for v in c)
    if _NOTE_RE.match(c): return (D.hz(c),)
    root = c[:2] if len(c) > 1 and c[1] in '#b' else c[:1]
    q = c[len(root):] or 'maj'
    base = D.midi(D.hz(f'{root}{octave}'))
    return tuple(440*2**((base + s - 69)/12) for s in _CHORDS[q])


def root_of(src, x=None, default='C4'):
    """Нота записи: из каталога, иначе по YIN, иначе default (для шума и ударов)."""
    import library as L
    if isinstance(src, str) and not src.startswith('synth:') and not os.path.exists(src):
        e = L.load_catalog().get(src)
        if e and e.get('note'):
            nm, c = e['note'].split(); return D.hz(nm)*2**(int(c.rstrip('c'))/1200)
    x = load(src) if x is None else x
    f0, ap = L.yin(S.mono(x))
    return f0 if ap < 0.2 else D.hz(default)


def _st(note, root): return float(D.midi(D.hz(note)) - D.midi(root))


def active(x, thr=-40.0):
    """Только звучащая часть записи: тишина и шумовой пол по краям срезаются (порог от пика).
    Без этого гранулы читают фон, а нормализация поднимает его на десятки децибел."""
    y = S.trim_silence(S.mono(x), thr, 0.002, 0.02)
    return y if len(y) > S.N(0.02) else S.mono(x)


def _env(n, a, r):
    e = np.ones(n); ka, kr = min(n, S.N(a)), min(n, S.N(r))
    if ka: e[:ka] = np.linspace(0, 1, ka)**0.5
    if kr: e[n-kr:] *= np.linspace(1, 0, kr)**2
    return e


def _fin(x, hp=30, peak=-1.0):
    return S.normalize(S.eq(S.stereo(x), ('hp', hp)), peak_db=peak, tp=peak)


# ── сэмплер ─────────────────────────────────────────────────────────────────
def sampler(src, notes, root=None, mode='speed', attack=0.003, release=0.08, spread=0.3, space=None):
    """Сыграть записью ноты. notes — список (нота или аккорд, время, длительность или None, громкость дБ).
    mode 'speed' — вариспид (выше = короче, как настоящий сэмплер), 'pitch' — длина сохраняется.
    root — нота исходника (по умолчанию из каталога или по высоте тона)."""
    x = active(load(src), -50); root = D.hz(root) if root else root_of(src, x)
    items = []; r = np.random.default_rng(1)
    for k, ev in enumerate(notes):
        nt, at = ev[0], ev[1]; dur = ev[2] if len(ev) > 2 else None; g = ev[3] if len(ev) > 3 else 0.0
        group = chord(nt) if isinstance(nt, str) and not _NOTE_RE.match(nt) else (nt if isinstance(nt, (tuple, list)) else (nt,))
        for j, f in enumerate(group):
            st = _st(f, root)
            y = M.varispeed(x, st) if mode == 'speed' else M.pitch(x, st)
            if dur: y = y[:S.N(dur)]
            y = y*_env(len(y), attack, min(release, len(y)/SR/2))
            items.append((S.pan(y, r.uniform(-spread, spread)), at, g - 3*(len(group) > 1)))
    y = S.mix(items)
    if space: y = S.reverb(y, space[0], space[1], damp=0.5)
    return _fin(y)


# ── гранулы ─────────────────────────────────────────────────────────────────
def grain_pad(src, chord_=('C3', 'E3', 'G3'), dur=6.0, root=None, pos=(0.15, 0.6), grain=0.14, density=70,
              tonal=None, bright=0.6, seed=1):
    """Пэд из гранул: каждая гранула берёт ноту аккорда относительно ноты записи.
    tonal=True — после гранул банк резонаторов в аккорд (для шумовых источников: тон берётся из резонаторов);
    по умолчанию включается сам, если запись шумовая."""
    x = active(load(src)); root = D.hz(root) if root else root_of(src, x)
    notes = chord(chord_); sts = [_st(f, root) for f in notes]
    y = M.granulate(x, dur, grain, density, pos, 0.02, 0.0, 0.08, 0.9, 0.0, 'hann', 0.3, pitch_set=sts, seed=seed,
                    scatter=0.5, equal=True)
    if tonal is None: tonal = M.noisiness(x) > 0.25
    if tonal: y = reso_chord(y, notes, fb=0.993, damp=0.35, mix=0.8, raw=True)
    y = S.eq(y, ('lp', 1500 + 9000*bright), ('hp', 60))
    y = y*_env(len(y), dur*0.3, dur*0.35)[:, None]
    return _fin(D.mod_delay(y, 0.01 + 0.003*D.lfo(dur, 0.25, 'sine'), mix=0.3))


def grain_riser(src, dur=3.0, up=12.0, pos=(0.1, 0.9), seed=2):
    """Райзер из записи: гранулы короче (0,12 → 0,02 с), чаще (14 → 160 в секунду), выше на up полутонов,
    шире по панораме; полоса светлеет, громкость растёт, конец обрывается — сразу за ним удар.
    Гранулы выровнены по громкости и идут почти равномерно: затухание источника не гасит рост."""
    x = active(load(src)); n = S.N(dur); p = np.linspace(0, 1, n)
    y = M.granulate(x, dur, 0.12*(0.02/0.12)**p, 14*(160/14)**p, pos, 0.01, up*p**1.5, 0.3 + 0.7*p, 0.2 + 0.8*p,
                    seed=seed, scatter=0.3, equal=True)
    y = D.svf(y, 80*(2500/80)**p**1.3, 0.2, 'hp')
    y = y*(0.08 + 0.92*p**2.2)[:, None]
    return _fin(S.fade(y, 30, 8, 'scurve', 'lin'))


def grain_whoosh(src, dur=1.3, peak=0.55, speed=28.0, seed=3):
    """Свиш из записи: гранулы идут по записи, их плотность и яркость растут к моменту пролёта,
    затем всё уходит; Доплер даёт сдвиг высоты и пролёт по панораме."""
    x = active(load(src)); n = S.N(dur); t = np.arange(n)/SR
    e = np.where(t < peak*dur, (t/(peak*dur))**2, ((dur - t)/((1 - peak)*dur))**1.5)
    g = S.mono(M.granulate(x, dur, 0.08, 45 + 140*e, (0, 1), 0.02, 0.0, 0.5, 0.0, seed=seed))
    g = D.svf(g, 300*(6000/300)**e, 0.3, 'bpn') + 0.3*g
    y = D.doppler(g*e**0.7, dur + 0.05, speed, 2.5, -speed*peak*dur)[:n]
    return _fin(y)


def shatter(src, dur=2.5, density=180, decay=0.35, pitch_up=5.0, seed=4):
    """Звук рассыпается: атака записи остаётся целой, следом осыпь коротких гранул из её начала,
    редеющая по экспоненте; мелкие осколки выше по тону, каждый в своём месте панорамы."""
    x = S.mono(load(src)); n = S.N(dur); t = np.arange(n)/SR
    on = S.onset(x); head = x[S.N(max(0, on - 0.002)):S.N(on + 0.25)]
    dens = density*np.exp(-t/decay) + 2
    shards = M.granulate(head, dur, 0.012 + 0.03*np.exp(-t/decay), dens, (0.0, 0.6), 0.01, pitch_up, 4.0, 1.0,
                         0.0, 'perc', 0.7, seed=seed)
    shards = S.eq(shards, ('hp', 700))
    hit = S.stereo(S.fade(x[S.N(max(0, on - 0.002)):S.N(on + 1.0)], 0, 600))
    y = S.mix([(hit, 0, 0), (shards, 0.012, -4)], dur)
    return _fin(S.reverb(y, 1.4, -14, damp=0.4, hp=500)[:n + S.N(0.6)])


def grain_freeze(src, at=0.2, dur=5.0, drift=0.04, shimmer=0.12, seed=5):
    """Заморозка гранулами: момент at тянется dur секунд, место чтения медленно плывёт (drift, доля записи),
    высота гранул слегка дрожит (shimmer, полутоны) — живой хор из одного мгновения."""
    x = active(load(src)); n = S.N(dur); L = len(x)/SR
    pos = np.clip(at/L + drift*D.lfo(dur, 0.15, 'smooth', 1, seed=seed), 0, 1)
    y = M.granulate(x, dur, 0.18, 30, pos, 0.015, 0.0, shimmer, 0.8, 0.1, 'hann', 0.2, seed=seed)
    return _fin(y*_env(n, 0.4, 1.2)[:, None])


# ── волновая таблица из записи ──────────────────────────────────────────────
def _tables(x, frames, size, f, f0=None):
    """Кадры записи → таблицы одного цикла, ограниченные по гармоникам для частоты f (без алиасинга).
    f0 известна (тональная запись) — из каждого места берётся ровно один период тона от перехода через ноль:
    гармоники таблицы = гармоники записи. f0 нет (шум, удар) — кусок в size сэмплов считается циклом."""
    s = active(x, -45); kmax = max(1, int(SR/2/f*0.9)); out = []
    P = SR/f0 if f0 else size
    starts = np.linspace(0, max(0, len(s) - P*2 - 2), frames)
    for a in starts:
        a = int(a)
        if f0:
            z = np.where((s[a:a+int(P)+2][:-1] <= 0) & (s[a:a+int(P)+2][1:] > 0))[0]
            a = a + (int(z[0]) if len(z) else 0)
            c = D.read(s, a + np.arange(size)*P/size)                     # один период, растянутый в size точек
        else:
            c = S.pad(s[a:a+size], size)
        X = np.fft.rfft(c); X[kmax+1:] = 0; X[0] = 0
        c = np.fft.irfft(X, size); out.append(c/(np.abs(c).max() + 1e-9))
    return np.array(out)


def wavetable(src, note='A2', dur=2.0, frames=48, scan=(0.0, 1.0), size=2048, unison=3, detune=12.0,
              cutoff=2500.0, res=0.2, amp=(0.01, 0.3, 0.8, 0.4), seed=6):
    """Синтезатор, тембр которого — запись: из frames мест записи берётся по одному циклу осциллятора
    (у тональной записи — ровно один период её тона, поэтому гармоники и характер голоса сохраняются).
    scan — где в записи читать по ходу ноты: (0, 1) — тембр «проходит» через всю запись, число — стоит на месте.
    Унисон с расстройкой, лестничный фильтр, ADSR."""
    x = load(src); n = S.N(dur); f = D.hz(note)
    import library as L
    f0, ap = L.yin(active(x))
    tb = _tables(x, frames, size, f*D.cents_ratio(detune), f0 if ap < 0.25 else None)
    sc = np.clip(M._par(scan, n), 0, 1)*(frames - 1); i0 = np.floor(sc).astype(int); fr = sc - i0; i1 = np.minimum(i0 + 1, frames - 1)
    out = np.zeros((n, 2)); offs = np.linspace(-1, 1, unison) if unison > 1 else [0.0]
    for v, o in enumerate(offs):
        t, _ = D.phasor(f*D.cents_ratio(o*detune + D.drift(n, 2.0, 0.3, seed=seed + v)), n, np.random.default_rng(seed + v).random())
        p = t*size; j0 = np.floor(p).astype(int) % size; j1 = (j0 + 1) % size; pf = p - np.floor(p)
        a = tb[i0, j0]*(1 - pf) + tb[i0, j1]*pf; b = tb[i1, j0]*(1 - pf) + tb[i1, j1]*pf
        y = a*(1 - fr) + b*fr; th = (o*0.7 + 1)*np.pi/4
        out[:, 0] += y*np.cos(th); out[:, 1] += y*np.sin(th)
    out = D.ladder(out, cutoff*2**(2*D.adsr(dur, 0.005, 0.4, 0.3, 0.4)), res, 1.3)
    return _fin(out*D.adsr(dur, *amp)[:, None])


# ── резонаторы и спектр ─────────────────────────────────────────────────────
def reso_chord(src, chord_=('C3', 'E3', 'G3'), fb=0.996, damp=0.3, mix=0.85, octaves=(0, 1), raw=False):
    """Банк резонаторов, настроенных в аккорд (каждая нота ещё и на октаву выше): шум, удар, механика,
    дыхание начинают звучать аккордом, сохраняя ритм и фактуру исходника. fb — длина звона (0,99–0,999)."""
    x = load(src) if not isinstance(src, np.ndarray) else src
    notes = chord(chord_); y = 0
    for f in notes:
        for o in octaves:
            y = y + D.resonator(S.eq(x, ('hp', 60)), f*2**o, fb, damp)*(0.6 if o else 1.0)
    y = y/len(notes)/len(octaves)
    y = y*(S.rms(x)/(S.rms(y) + 1e-12))
    out = x*(1 - mix) + y*mix
    return out if raw else _fin(out)


def spectral_pad(src, chord_='Am', at=None, dur=6.0, root=None, seed=7):
    """Спектральный пэд: заморозка спектра в момент at, копии транспонированы по нотам аккорда."""
    x = active(load(src)); root = D.hz(root) if root else root_of(src, x, default='A3')
    at = S.onset(x) + 0.04 if at is None else at
    items = []
    for k, f in enumerate(chord(chord_)):
        st = _st(f, root); ratio = float(D.st_ratio(st))
        fz = M.freeze(x, at, dur*ratio + 0.2, seed=seed + k)
        items.append((M.varispeed(fz, st)[:S.N(dur)], 0, -1.5*k))
    y = S.mix(items, dur)
    y = S.eq(y, ('hp', 70), ('lp', 9000))
    return _fin(y*_env(S.N(dur), dur*0.25, dur*0.35)[:, None])


def blend(a, b, dur=3.0, curve=None):
    """Перетекание звука a в звук b: оба растягиваются до dur, затем спектр плавно переходит от одного к другому."""
    xa, xb = active(load(a)), active(load(b))
    xa = M.stretch(xa, dur/(len(xa)/SR), protect=0); xb = M.stretch(xb, dur/(len(xb)/SR), protect=0)
    return _fin(M.morph(xa, xb, curve))


# ── демо ────────────────────────────────────────────────────────────────────
def demo(out):
    os.makedirs(out, exist_ok=True)
    melody = [('C5', 0.00, 0.18), ('E5', 0.11, 0.18), ('G5', 0.22, 0.2), ('C6', 0.33, 0.5)]
    items = {
        # сэмплер: ноты и аккорды записью
        '01_сэмплер_пузырь_мелодия_успеха': sampler('toon_pop_warm_01', melody, space=(0.5, -16)),
        '02_сэмплер_колокольчик_арпеджио_Am': sampler('toon_bell_warm_01', [(nt, i*0.16, 0.9) for i, nt in enumerate(['A4', 'C5', 'E5', 'A5', 'E5', 'C5'])], space=(1.2, -14)),
        '03_сэмплер_нос_клоуна_аккорд_Cmaj7': sampler('toon_voice_warm_03', [('Cmaj7', 0.0)], mode='pitch', space=(0.8, -14)),
        '04_сэмплер_затвор_как_перкуссия': sampler('mech_bolt_bright_02', [(nt, i*0.14, None, -2*(i % 2)) for i, nt in enumerate(['C4', 'C4', 'G3', 'C4', 'D#4', 'C4'])], root='C4'),
        # гранулы
        '05_гранулы_пэд_из_колокольчика_Fmaj7': grain_pad('toon_bell_warm_01', ('F4', 'A4', 'C5', 'E5'), 6),
        '06_гранулы_пэд_из_рога_Dm': grain_pad('dark_horn_warm_01', 'Dm', 6, root='D3', pos=(0.2, 0.7)),
        '07_гранулы_пэд_из_механики_тонально_Am': grain_pad('mech_assembly_bright_13', 'Am', 6, pos=(0.0, 0.3), tonal=True),
        '08_гранулярный_райзер_из_пинга': grain_riser('ui_ding_bright_02', 3.0, 12),
        '09_гранулярный_райзер_из_сборки': grain_riser('mech_assembly_bright_07', 3.0, 7),
        '10_гранулярный_свиш_из_огненного_шара': grain_whoosh('cine_whoosh_sub_02', 1.4),
        '11_осколки_из_удара': shatter('cine_hit_bright_02'),
        '12_осколки_из_диня': shatter('ui_ding_bright_01', 2.0, 220, 0.25, 9),
        '13_заморозка_смеха_хор': grain_freeze('toon_voice_warm_07', 0.6, 5),
        '14_заморозка_тёмного_колокола': grain_freeze('dark_bell_warm_01', 0.5, 5),
        # волновые таблицы
        '15_волнотабл_вой_волка_бас_A1': wavetable('toon_voice_warm_05', 'A1', 2.0, scan=(0.0, 1.0), cutoff=900),
        '16_волнотабл_робот_лид_E4': wavetable('toon_voice_bright_03', 'E4', 2.0, scan=(0.2, 0.9), cutoff=3500),
        '17_волнотабл_рог_аккорд_Dm': S.normalize(sum(wavetable('dark_horn_warm_01', f, 3.0, scan=(0.1, 0.6), cutoff=1600, amp=(0.4, 0.5, 0.8, 1.2)) for f in chord('Dm', 3)), peak_db=-1, tp=-1),
        # резонаторы и спектр
        '18_резонаторы_сборка_в_аккорд_Em': reso_chord('mech_assembly_bright_07', 'Em'),
        '19_резонаторы_свиш_в_аккорд_Cmaj': reso_chord('cine_whoosh_mid_01', ('C3', 'G3', 'E4'), fb=0.997),
        '20_спектральный_пэд_из_удара_Am': spectral_pad('cine_hit_low_04', 'Am', dur=6),
        '21_перетекание_сердце_в_бум': blend('dark_pulse_low_01', 'cine_boom_sub_06', 3.0),
        '22_перетекание_мяу_в_рог': blend('toon_voice_bright_01', 'dark_horn_warm_01', 3.0),
    }
    for k, v in items.items(): S.save(os.path.join(out, k + '.wav'), v)
    return items


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'demo':
        it = demo(sys.argv[2]); print('→', sys.argv[2], len(it), 'звуков')
    else:
        print(__doc__)
