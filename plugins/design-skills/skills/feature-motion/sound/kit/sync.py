#!/usr/bin/env python3
"""sync.py — ролик и музыка вместе: разбор трека, ключевые кадры анимации, план синхрона, применение.

Разбор трека: темп, доли, полудоли, размер и сильные доли (такты), акценты, части трека, дропы и провалы,
кривая энергии. Ключевые кадры: из звуковых меток кита (*.cues.json), своих маркеров (keys.json) или из самого
видео (склейки, начало и остановка движения). У каждого кадра вес и класс: accent (удар, успех, смена мира),
action (тап, поп), move (переход), texture (набор текста — не притягивается).

Два режима:
  анимация под музыку  — план warp: ключевые кадры встают на сильные доли, доли и дропы; скорость каждого участка
                         в пределах --speed; глобально лучший вариант (динамическое программирование, а не жадный).
                         Сцена не переписывается — меняется только время (снипет §7.3 скилла, warp.json).
  музыка под анимацию  — fit-music: сдвиг трека, при котором больше всего ключевых кадров совпадает с долями,
                         а главный удар — с дропом или сильной долей; обрезка по такту, повтор тактов, фейд.

Всё правится: --pin (кадр → дроп, такт, доля, время, «свободно», «как есть»), --speed, --snap, --lock (участок
без растяжения), --offset (откуда в треке начинается ролик), веса в keys.json, ручная правка sync.json.

    python3 sync.py analyze track.wav music.json [--bpm 90 | --range 60-120] [--meter 3] [--downbeat 1.24]
    python3 sync.py keys keys.json [--cues out/preview.cues.json] [--markers marks.json] [--video out/preview.mp4]
    python3 sync.py plan music.json keys.json sync.json [--speed 0.82,1.22] [--snap beat|half|bar] [--offset auto|0|12.5]
                    [--pin hit=drop --pin 3=bar:9 --pin success=beat:40 --pin 5.2=free] [--lock 7.0-9.5] [--fit-end]
                    [--track track.wav]                       → sync.json, warp.json, sync.js (+ track_cut.wav)
    python3 sync.py grid music.json sync.json <длина сцены> [--offset 12.5]   сетка без деформации: строить на долях
    python3 sync.py report sync.json
    python3 sync.py fit-music track.wav music.json keys.json out.wav [--dur 15.0]
    python3 sync.py retime-video in.mp4 sync.json out.mp4 [--audio track_cut.wav]
"""
import json, os, re, subprocess, sys
import numpy as np
from scipy import signal as sg
from scipy.ndimage import uniform_filter1d, maximum_filter1d
import sfx as S

ASR = 22050; HOP = 512; FPS = ASR/HOP
LAT = (1024 + HOP/2)/ASR      # кадр анализа → время: центр окна 2048 и середина шага разности (58 мс)


# ── разбор трека ────────────────────────────────────────────────────────────
def _bands(n_fft=2048, n=48, fmin=30.0, fmax=11000.0):
    f = np.fft.rfftfreq(n_fft, 1/ASR); edges = np.geomspace(fmin, fmax, n + 2); W = np.zeros((n, len(f)))
    for i in range(n):
        lo, c, hi = edges[i], edges[i+1], edges[i+2]
        W[i] = np.clip(np.minimum((f - lo)/(c - lo), (hi - f)/(hi - c)), 0, None)
    return W, edges[1:-1]


def _features(y):
    f, t, Z = sg.stft(y, ASR, nperseg=2048, noverlap=2048 - HOP, boundary=None, padded=False)
    M = np.abs(Z); W, cf = _bands(); B = np.log1p(100*np.einsum('ij,jk->ik', W, M))   # einsum: без ложных предупреждений BLAS на macOS
    d = np.maximum(np.diff(B, axis=1, prepend=B[:, :1]), 0)
    env = d.sum(0); low = d[cf < 200].sum(0)
    env = np.maximum(env - uniform_filter1d(env, int(FPS*0.5)), 0); low = np.maximum(low - uniform_filter1d(low, int(FPS*0.5)), 0)
    return env/(env.std() + 1e-9), low/(low.std() + 1e-9), B, M


def _tempo(env, lo=60, hi=200, center=120.0, width=0.9):
    ac = np.correlate(env, env, 'full')[len(env)-1:]; ac /= ac[0] + 1e-9
    lags = np.arange(len(ac)); bpm = 60*FPS/np.maximum(lags, 1)
    w = np.exp(-0.5*(np.log2(bpm/center)/width)**2)*((bpm >= lo) & (bpm <= hi))
    k = int(np.argmax(ac*w))
    if 1 <= k < len(ac) - 1:
        a, b, c = ac[k-1], ac[k], ac[k+1]; k = k + 0.5*(a - c)/(a - 2*b + c + 1e-12)
    return 60*FPS/k


def _track(env, bpm, tight=100.0):
    """Доли динамическим программированием (Ellis 2007): сила атаки против ровности шага."""
    p = 60*FPS/bpm; n = len(env); C = env.copy(); prev = -np.ones(n, int)
    lo, hi = int(round(p/2)), int(round(2*p))
    for t in range(lo, n):
        a = max(0, t - hi); b = t - lo
        if b <= a: continue
        tau = np.arange(a, b); sc = C[tau] - tight*(np.log((t - tau)/p))**2
        k = int(np.argmax(sc)); C[t] = env[t] + sc[k]; prev[t] = tau[k]
    t = int(np.argmax(C[-int(p):])) + n - int(p); beats = []
    while t >= 0: beats.append(t); t = prev[t]
    return np.array(beats[::-1])


def analyze(path_or_x, meter=None, bpm=None, bpm_range=None, first_downbeat=None):
    """Разбор трека → словарь (секунды от начала файла). Подсказки, если автомат ошибся:
    bpm — ожидаемый темп (решает двойной или половинный темп), bpm_range — (от, до), meter — 3 или 4,
    first_downbeat — время любой сильной доли (выбирает фазу такта)."""
    x = S.load(path_or_x) if isinstance(path_or_x, str) else path_or_x
    y = sg.resample_poly(S.mono(x), 147, 320); dur = len(y)/ASR
    env, low, B, M = _features(y)
    lo, hi = bpm_range or (60, 200)
    bpm = float(_tempo(env, lo, hi, bpm or float(np.sqrt(lo*hi)) if bpm_range else (bpm or 120.0), 0.15 if bpm else 0.9))
    beats_f = _track(env, bpm)
    beats = beats_f/FPS + LAT
    if len(beats) > 3: bpm = float(60/np.median(np.diff(beats)))
    # размер и сильная доля: бочка и смена гармонии чаще на сильной доле
    chg = np.r_[0, np.linalg.norm(np.diff(B, axis=1), axis=0)]; chg /= chg.std() + 1e-9
    acc = lambda bf: low[np.clip(bf, 0, len(low)-1)] + 0.5*chg[np.clip(bf, 0, len(chg)-1)]
    best = None
    for m in ([meter] if meter else [4, 3]):
        for k in range(m):
            sc = acc(beats_f[k::m]).mean() - acc(np.delete(beats_f, np.arange(k, len(beats_f), m))).mean()
            sc = sc*(1.0 if m == 4 else 0.8)                          # 4/4 по умолчанию, 3/4 — только если явно лучше
            if best is None or sc > best[0]: best = (sc, m, k)
    _, meter_, phase = best
    if first_downbeat is not None:                                    # фаза такта по подсказке
        meter_ = meter or meter_; phase = int(np.argmin(np.abs(beats_f/FPS + LAT - first_downbeat))) % meter_
    down = beats[phase::meter_]
    half = (beats[:-1] + beats[1:])/2
    # энергия: RMS в окнах 50 мс, дБ
    hop = int(0.05*ASR); fr = len(y)//hop
    rms = np.sqrt(np.mean(y[:fr*hop].reshape(fr, hop)**2, 1) + 1e-12); edb = 20*np.log10(rms)
    lo_, hi_ = np.percentile(edb, 5), np.percentile(edb, 97)
    en = np.clip((edb - lo_)/(hi_ - lo_ + 1e-9), 0, 1)
    # части трека, дропы и провалы — по тактам, по нескольким признакам сразу
    bars = [(float(a), float(b)) for a, b in zip(down, np.r_[down[1:], dur])]
    def span(arr, rate, a, b):
        i = int(a*rate); j = max(i + 1, int(b*rate)); return float(np.mean(arr[i:j])) if i < len(arr) else float(arr[-1])
    cen = (np.arange(B.shape[0])[:, None]*B).sum(0)/(B.sum(0) + 1e-9)
    F = np.array([[span(edb, 20, a - LAT*0, b), span(low, FPS, a - LAT, b - LAT), span(env, FPS, a - LAT, b - LAT),
                   span(cen, FPS, a - LAT, b - LAT)] for a, b in bars]) if bars else np.zeros((0, 4))
    Z_ = (F - F.mean(0))/(F.std(0) + 1e-9) if len(F) else F
    nov = np.zeros(len(bars))
    for i in range(2, len(bars) - 1):
        nov[i] = np.linalg.norm(Z_[i:i+2].mean(0) - Z_[max(0, i-2):i].mean(0))
    thr = nov.mean() + 1.0*nov.std() if len(nov) else 0
    starts = [0] + [i for i in range(2, len(bars) - 1) if nov[i] > thr and nov[i] >= nov[max(0, i-2):i+3].max()]
    sections = []
    for a, b in zip(starts, starts[1:] + [len(bars)]):
        sections.append(dict(start=round(bars[a][0], 3), end=round(bars[b-1][1], 3), bars=b - a, db=round(float(F[a:b, 0].mean()), 1),
                             low=round(float(F[a:b, 1].mean()), 2)))
    q = np.percentile([s['db'] + 3*s['low'] for s in sections], [33, 66]) if sections else [0, 0]
    for s in sections:
        v = s['db'] + 3*s['low']; s['level'] = 'low' if v < q[0] else 'high' if v > q[1] else 'mid'
    drops, breaks = [], []; lmax = max([s['low'] for s in sections] + [1e-6])
    for s1, s2 in zip(sections, sections[1:]):
        de, dl = s2['db'] - s1['db'], (s2['low'] - s1['low'])/lmax       # бочка — относительно самой ударной части
        if s2['db'] < -45: continue                                       # уход в тишину в конце — не провал
        if de >= 4.0 or (de >= 1.5 and dl >= 0.4): drops.append(s2['start'])           # громче и появилась бочка
        elif de <= -4.0 or (de <= -1.5 and dl <= -0.4): breaks.append(s2['start'])
    pk = sg.find_peaks(env, height=env.mean() + 2.5*env.std(), distance=int(FPS*0.1))[0]
    accents = [dict(t=round(float(i/FPS), 3), strength=round(float(env[i]), 2)) for i in pk]
    r3 = lambda a: [round(float(v), 3) for v in a]
    return dict(dur=round(dur, 3), bpm=round(bpm, 2), beat=round(60/bpm, 4), meter=int(meter_), beats=r3(beats), half=r3(half),
                downbeats=r3(down), sections=sections, drops=r3(drops), breaks=r3(breaks), accents=accents,
                energy_dt=0.05, energy=[round(float(v), 3) for v in en])


# ── ключевые кадры ──────────────────────────────────────────────────────────
CUE_WEIGHT = {'hit': 1.0, 'success': 0.9, 'coins': 0.8, 'tear': 0.7, 'pop': 0.6, 'tap': 0.6, 'riser': 0.3,
              'whoosh': 0.45, 'swoosh': 0.45, 'type': 0.05}


def klass(w, name=''):
    if name in ('whoosh', 'swoosh', 'cut'): return 'move'
    return 'accent' if w >= 0.8 else 'action' if w >= 0.45 else 'texture'


def keys_from_cues(cues, merge=0.06):
    """Метки кита → ключевые кадры. Метки в пределах 60 мс сливаются, вес — максимальный."""
    ev = sorted((float(c['at']), c['name'], CUE_WEIGHT.get(c['name'], 0.5)) for c in cues)
    out = []
    for t, n, w in ev:
        if out and t - out[-1]['t'] <= merge:
            k = out[-1]
            if w > k['weight']: k.update(weight=w, name=n)
            k['names'] = sorted(set(k['names'] + [n]))
        else: out.append(dict(t=round(t, 3), name=n, weight=w, names=[n], source='cue'))
    return out


def video_keys(mp4, fps=30, width=160):
    """Ключевые кадры из самого видео: склейки (вес 1; резкий скачок цветовой гистограммы в одном кадре),
    остановка движения — «приземление» (0,8; последний кадр, где объект ещё сдвинулся),
    начало движения после паузы (0,6), пики движения (0,45)."""
    probe = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                     '-of', 'csv=p=0', mp4]).decode().strip().split(',')
    w0, h0 = int(probe[0]), int(probe[1]); h = int(round(h0*width/w0/2))*2
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'fps={fps},scale={width}:{h}',
                                   '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
    F = np.frombuffer(raw, np.uint8).reshape(-1, h, width, 3)
    d = np.r_[0, np.abs(np.diff(F.astype(np.int16), axis=0)).mean((1, 2, 3))]                    # движение
    q = (F//32).astype(np.int32); idx = q[..., 0]*64 + q[..., 1]*8 + q[..., 2]
    Hh = np.stack([np.bincount(f.ravel(), minlength=512) for f in idx]).astype(float); Hh /= Hh.sum(1, keepdims=True)
    hd = np.r_[0, np.abs(np.diff(Hh, axis=0)).sum(1)]                                            # смена картинки
    keys = []
    loc = maximum_filter1d(hd, 5); med = np.median(hd) + 1e-6
    cut = np.where((hd > 0.5) & (hd >= loc) & (hd > 6*med))[0]
    for i in cut: keys.append(dict(t=round(i/fps, 3), name='cut', weight=1.0, names=['cut'], source='video'))
    dm = d.copy()
    for i in cut: dm[max(0, i-1):i+2] = 0                                                        # склейка — не движение
    thr = max(0.3, np.percentile(dm, 25)*2 + 0.15); still = dm < thr
    hold = int(0.25*fps); run = 0; big = 3*thr
    for i in range(1, len(dm)):
        run = run + 1 if still[i-1] else 0
        if not still[i] and still[i-1] and run >= hold:
            keys.append(dict(t=round(i/fps, 3), name='start', weight=0.6, names=['start'], source='video'))
        if still[i] and not still[i-1] and dm[max(0, i - int(0.2*fps)):i].max() > big:
            keys.append(dict(t=round((i - 1)/fps, 3), name='settle', weight=0.8, names=['settle'], source='video'))
    m = uniform_filter1d(dm, 3)
    for i in sg.find_peaks(m, height=max(big, np.percentile(m, 90)), distance=int(0.2*fps))[0]:
        if not any(abs(k['t'] - i/fps) < 0.1 for k in keys):
            keys.append(dict(t=round(i/fps, 3), name='peak', weight=0.45, names=['peak'], source='video'))
    keys.sort(key=lambda k: k['t'])
    return keys, round(len(F)/fps, 3)


def build_keys(cues=None, markers=None, video=None, dur=None):
    """Собрать ключевые кадры из меток, маркеров (их вес и pin главнее) и видео. → {keys, dur}"""
    keys = []
    if cues: keys += keys_from_cues(json.load(open(cues)) if isinstance(cues, str) else cues)
    if video:
        vk, vd = video_keys(video); dur = dur or vd
        for k in vk:                                                  # видео дополняет метки, не дублирует их
            if not any(abs(k['t'] - c['t']) < 0.08 for c in keys): keys.append(k)
    if markers:
        for m in (json.load(open(markers)) if isinstance(markers, str) else markers):
            k = dict(t=round(float(m['at']), 3), name=m.get('name', 'key'), weight=float(m.get('weight', 1.0)),
                     names=[m.get('name', 'key')], source='marker')
            if 'pin' in m: k['pin'] = m['pin']
            keys = [c for c in keys if abs(c['t'] - k['t']) > 0.06] + [k]
    keys.sort(key=lambda k: k['t'])
    for k in keys: k['class'] = k.get('class') or klass(k['weight'], k['name'])
    return dict(keys=keys, dur=dur or (keys[-1]['t'] + 1.0 if keys else 0))


# ── план синхрона ───────────────────────────────────────────────────────────
PRIO = {'drop': 1.35, 'section': 1.15, 'downbeat': 1.0, 'beat': 0.6, 'half': 0.3}
ALLOW = {'accent': ('drop', 'section', 'downbeat', 'beat'), 'action': ('downbeat', 'beat', 'half'),
         'move': ('downbeat', 'beat', 'half'), 'texture': ()}


def _grid(music, m0, snap):
    """Точки сетки во времени ролика: (время, самый сильный смысл, номер по этому смыслу, все номера {смысл: №})."""
    pts = {}
    def add(ts, kind):
        for i, t in enumerate(ts):
            u = t - m0
            if u > 0.02: pts.setdefault(round(u, 2), [u, {}])[1][kind] = i + 1
    add(music['beats'], 'beat'); add(music['downbeats'], 'downbeat')
    if snap == 'half': add(music['half'], 'half')
    add([s['start'] for s in music['sections'][1:]], 'section'); add(music['drops'], 'drop')
    out = []
    for u, labels in pts.values():
        kind = max(labels, key=lambda k: PRIO[k])
        if snap == 'bar' and kind in ('beat', 'half'): continue
        out.append((round(u, 4), kind, labels[kind], labels))
    return sorted(out, key=lambda g: g[0])


def _parse_pin(p, grid):
    """'drop' | 'drop:2' | 'bar:9' | 'beat:40' | 'half:12' | 'section:3' | '12.5' (сек ролика) | 'free' | 'keep'."""
    if p in ('free', 'keep'): return p
    if re.match(r'^-?\d+([.,]\d+)?$', str(p)): return [('time', float(str(p).replace(',', '.')))]
    kind, _, idx = str(p).partition(':'); kind = {'bar': 'downbeat'}.get(kind, kind)
    cands = [g for g in grid if kind in g[3] and (not idx or g[3][kind] == int(idx))]
    return [('grid', c) for c in cands] or 'free'


def plan(music, keyset, speed=(0.82, 1.22), snap='beat', offset=0.0, pins=None, locks=None, fit_end=False,
         lam=8.0, skip=1.2, window=None):
    """План warp: для каждого ключевого кадра — точка сетки или «свободно»; глобальный минимум стоимости.
    Стоимость: вес кадра × (1,4 − сила точки) + λ·(ln скорости)²·длина участка; кадр без точки — вес × skip."""
    keys = [k for k in keyset['keys'] if k['class'] != 'texture' or k.get('pin')]
    dur = float(keyset['dur']); pins = dict(pins or {})
    offsets = [float(offset)] if offset != 'auto' else sorted({0.0} | {round(d, 3) for d in music['downbeats'] if d < min(music['dur'] - dur, 16 * music['beat'] * 4)})
    best = None
    for m0 in offsets:
        r = _plan_once(music, keys, dur, speed, snap, m0, pins, locks or [], fit_end, lam, skip, window)
        if r and (best is None or r['cost'] < best['cost']): best = r
    if best is None: raise ValueError('нет плана в пределах скорости — расширь --speed или сними --pin')
    return best


def _plan_once(music, keys, dur, speed, snap, m0, pins, locks, fit_end, lam, skip, window):
    grid = _grid(music, m0, snap); beat = music['beat']; smin, smax = speed
    win = window or max(1.5*beat, 0.4)
    def lock_pen(sa, sb, r):
        return sum(1e3*np.log(r)**2 for a, b in locks if sa < b and sb > a)
    def seg(sa, oa, sb, ob):
        if sb - sa <= 1e-6: return None
        r = (ob - oa)/(sb - sa)
        if not (smin - 1e-9 <= r <= smax + 1e-9) or ob - oa < 0.04: return None
        return lam*np.log(r)**2*(sb - sa) + lock_pen(sa, sb, r)
    # кандидаты: (выход, вид, индекс, стоимость точки)
    C = []
    for i, k in enumerate(keys):
        pin = pins.get(k['name']) or pins.get(str(i)) or pins.get(f"{k['t']:g}") or k.get('pin')
        allow = ALLOW[k['class']] if k['class'] != 'texture' else ('downbeat', 'beat', 'half')
        lo, hi = k['t']*smin - win, k['t']*smax + win
        cands = [(u, kind, j, k['weight']*(1.4 - PRIO[kind])) for u, kind, j, _ in grid if kind in allow and lo <= u <= hi
                 and abs(u - k['t']) <= win + 0.25*k['t']]
        if pin:
            pp = _parse_pin(pin, grid)
            if pp == 'free': cands = []
            elif pp == 'keep': cands = [(k['t'], 'keep', 0, 0.0)]
            else: cands = [((g[0], g[1], g[2], -5.0) if t == 'grid' else (g, 'time', 0, -5.0)) for t, g in pp]
        C.append(cands)
    n = len(keys)
    # состояния: (i, c) — кадр i привязан к кандидату c; начало — (−1) в (0 → 0)
    INF = 1e18; cost = {(-1, 0): 0.0}; back = {}
    skipc = [k['weight']*skip if not (k.get('pin') == 'free' or pins.get(k['name']) == 'free') else 0.0 for k in keys]
    pref = np.r_[0, np.cumsum(skipc)]
    anchors = {(-1, 0): (0.0, 0.0)}
    for i in range(n):
        for c, (u, kind, j, pc) in enumerate(C[i]):
            bestc, bp = INF, None
            for (pi, pc_), base in cost.items():
                if pi >= i or pi < i - 10: continue
                sa, oa = anchors[(pi, pc_)]
                s = seg(sa, oa, keys[i]['t'], u)
                if s is None: continue
                tot = base + s + (pref[i] - pref[pi + 1]) + pc
                if tot < bestc: bestc, bp = tot, (pi, pc_)
            if bp is not None:
                cost[(i, c)] = bestc; back[(i, c)] = bp; anchors[(i, c)] = (keys[i]['t'], u)
    # конец: сцена dur → выход (свободно со скоростью 1 или на границу такта)
    endc, endbp, endo = INF, None, None
    for (pi, pc_), base in cost.items():
        sa, oa = anchors[(pi, pc_)]
        outs = [oa + (dur - sa)]
        if fit_end: outs = [u for u, kind, j, _ in grid if kind in ('downbeat', 'section', 'drop') and u > oa] or outs
        for ob in outs:
            s = seg(sa, oa, dur, ob)
            if s is None: continue
            tot = base + s + (pref[n] - pref[pi + 1]) + (0 if not fit_end else 0.2*abs(ob - (oa + dur - sa)))
            if tot < endc: endc, endbp, endo = tot, (pi, pc_), ob
    if endbp is None: return None
    chain = []; st = endbp
    while st != (-1, 0): chain.append(st); st = back[st]
    chain = chain[::-1]
    warp = [(0.0, 0.0)] + [anchors[s] for s in chain] + [(dur, endo)]
    snapped = {s[0]: C[s[0]][s[1]] for s in chain}
    xs, ys = [p[0] for p in warp], [p[1] for p in warp]
    rows = []
    for i, k in enumerate(keys):
        u = float(np.interp(k['t'], xs, ys))
        if i in snapped: _, kind, j, _ = snapped[i]; rows.append(dict(k, out=round(u, 3), snap=kind, index=j))
        else: rows.append(dict(k, out=round(u, 3), snap='free', index=0))
    speeds = [round((b[1] - a[1])/(b[0] - a[0]), 3) for a, b in zip(warp, warp[1:]) if b[0] > a[0]]
    return dict(cost=round(float(endc), 3), music_offset=round(m0, 3), warp=[[round(a, 3), round(b, 3)] for a, b in warp],
                keys=rows, speeds=speeds, out_dur=round(float(endo), 3), scene_dur=dur, speed_limits=list(speed), snap=snap)


def inverse(warp, u):
    xs, ys = [p[0] for p in warp], [p[1] for p in warp]; return float(np.interp(u, ys, xs))


def scene_view(sync, music):
    """Доли, сильные доли и энергия во времени сцены — для анимации на долях (music.js в ките)."""
    m0, W = sync['music_offset'], sync['warp']; end = W[-1][1]
    tob = lambda ts: [round(inverse(W, t - m0), 3) for t in ts if 0 <= t - m0 <= end]
    E = np.array(music['energy']); dt = music['energy_dt']; s = np.arange(0, W[-1][0], dt)
    u = np.interp(s, [p[0] for p in W], [p[1] for p in W]) + m0
    es = np.interp(u, np.arange(len(E))*dt, E)
    return dict(beats_scene=tob(music['beats']), downbeats_scene=tob(music['downbeats']),
                drops_scene=tob(music['drops']), energy_scene=[round(float(v), 3) for v in es], energy_dt=dt)


def write_sync_js(sync, path):
    """window.SYNC для сцены (music.js): warp, доли, сильные доли, дропы и энергия во времени сцены."""
    keep = ('warp', 'music_offset', 'out_dur', 'beats_scene', 'downbeats_scene', 'drops_scene', 'energy_scene', 'energy_dt')
    open(path, 'w').write('window.SYNC = ' + json.dumps({k: sync[k] for k in keep if k in sync}, separators=(',', ':')) + ';\n')
    return path


def grid_only(music, dur, offset=0.0):
    """Без деформации: сетка трека во времени сцены (сцена = ролик), чтобы строить анимацию сразу на долях."""
    sy = dict(cost=0, music_offset=float(offset), warp=[[0.0, 0.0], [float(dur), float(dur)]], keys=[], speeds=[1.0],
              out_dur=float(dur), scene_dur=float(dur), speed_limits=[1, 1], snap='beat')
    sy.update(scene_view(sy, music)); return sy


def music_cut(track, sync, out, fade=1.5):
    """Кусок трека под ролик: с music_offset длиной out_dur, фейд в конце."""
    x = S.stereo(S.load(track)); a = S.N(sync['music_offset']); n = S.N(sync['out_dur'])
    y = S.pad(x[a:a + n], n); S.save(out, S.fade(y, 0, fade*1000, curve_out='scurve')); return out


def report(sync):
    lines = [f"сдвиг трека {sync['music_offset']} с · сцена {sync['scene_dur']} с → ролик {sync['out_dur']} с · скорость участков "
             f"{min(sync['speeds']):.2f}–{max(sync['speeds']):.2f} (предел {sync['speed_limits'][0]}–{sync['speed_limits'][1]})", '',
             f"{'кадр':12} {'класс':8} {'вес':>4} {'сцена':>7} {'ролик':>7}  точка"]
    for k in sync['keys']:
        lines.append(f"{k['name'][:12]:12} {k['class']:8} {k['weight']:4.2f} {k['t']:7.3f} {k['out']:7.3f}  "
                     f"{k['snap']}{(' ' + str(k['index'])) if k['index'] else ''}")
    return '\n'.join(lines)


# ── музыка под анимацию ─────────────────────────────────────────────────────
def fit_music(track, music, keyset, out, dur=None, tol=0.035, fade=1.5):
    """Найти сдвиг трека, при котором ключевые кадры (без изменения анимации) лучше всего ложатся на сетку,
    главный удар — на дроп или сильную долю; обрезать по такту, при нехватке повторить последние 4 такта, фейд."""
    x = S.stereo(S.load(track)); dur = float(dur or keyset['dur']); keys = keyset['keys']
    top = max(keys, key=lambda k: k['weight']) if keys else None
    cands = set(np.round(np.arange(0, max(0.0, music['dur'] - 1), music['beat']/4), 3))
    if top:
        for d in music['drops'] + music['downbeats']: cands.add(round(d - top['t'], 3))
    cands = [c for c in cands if 0 <= c < music['dur'] - 1]
    def score(m0):
        g = _grid(music, m0, 'half'); us = np.array([p[0] for p in g]); sc = 0.0; hits = 0
        for k in keys:
            if k['class'] == 'texture' or not len(us): continue
            j = int(np.argmin(abs(us - k['t']))); e = abs(us[j] - k['t'])
            if e <= tol: sc += k['weight']*PRIO[g[j][1]]; hits += 1
        return sc, hits
    m0 = max(cands, key=lambda c: (score(c)[0], -c)) if cands else 0.0
    sc, hits = score(m0)
    a = S.N(m0); need = S.N(dur + fade); y = x[a:a + need]
    if len(y) < need:                                                 # повтор последних 4 тактов по границе такта
        db = [d for d in music['downbeats'] if d > m0]
        if len(db) >= 5:
            ls, le = S.N(db[-5]), S.N(db[-1]); loop = x[ls:le]
            while len(y) < need: y = S.crossfade(y, loop, 30, 'eqpow')
        y = S.pad(y, need)
    y = S.fade(y[:need], 0, fade*1000, curve_out='scurve')
    S.save(out, y)
    return dict(music_offset=round(float(m0), 3), on_grid=hits, of=sum(1 for k in keys if k['class'] != 'texture'), out=out)


# ── готовое видео: переритмовка ─────────────────────────────────────────────
def retime_video(mp4, sync, out, audio=None, fps=None):
    """Пересобрать готовое видео по warp: кадр ролика u берётся из времени сцены W⁻¹(u), между кадрами — смешивание.
    Нужен для видео без сцены кита; для сцены кита лучше снипет §7.3 (рендер прямо в нужное время)."""
    info = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                    'stream=width,height,r_frame_rate', '-of', 'csv=p=0', mp4]).decode().strip().split(',')
    w, h = int(info[0]), int(info[1]); num, den = map(int, info[2].split('/')); src_fps = num/den; fps = fps or src_fps
    W = sync['warp']; n_out = int(round(W[-1][1]*fps)); fsz = w*h*3
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', mp4, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    tmp = out + '.video.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                            '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                            '-color_trc', 'bt709', tmp], stdin=subprocess.PIPE)
    buf = {}; nxt = 0
    def frame(i):
        nonlocal nxt
        while nxt <= i:
            b = dec.stdout.read(fsz)
            if len(b) < fsz: break
            buf[nxt] = np.frombuffer(b, np.uint8).reshape(h, w, 3); nxt += 1
            for k in [k for k in buf if k < nxt - 3]: del buf[k]
        return buf.get(min(i, nxt - 1))
    for f in range(n_out):
        s = inverse(W, f/fps)*src_fps; i = int(np.floor(s)); a = s - i
        f0, f1 = frame(i), frame(i + 1)
        img = f0 if (f1 is None or a < 1e-3) else (f0*(1 - a) + f1*a).astype(np.uint8)
        enc.stdin.write(img.tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    if audio:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', out], check=True); os.remove(tmp)
    else: os.replace(tmp, out)
    return out


# ── CLI ─────────────────────────────────────────────────────────────────────
def _opt(a, k, d=None): return a[a.index(k) + 1] if k in a else d


def _multi(a, k): return [a[i + 1] for i, v in enumerate(a) if v == k and i + 1 < len(a)]


if __name__ == '__main__':
    a = sys.argv[1:]; cmd = a[0] if a else ''
    if cmd == 'analyze' and len(a) >= 3:
        rng_ = tuple(float(v) for v in _opt(a, '--range').split('-')) if '--range' in a else None
        m = analyze(a[1], int(_opt(a, '--meter')) if '--meter' in a else None, float(_opt(a, '--bpm')) if '--bpm' in a else None,
                    rng_, float(_opt(a, '--downbeat')) if '--downbeat' in a else None)
        json.dump(m, open(a[2], 'w'), ensure_ascii=False)
        print(f"{m['bpm']} BPM, размер {m['meter']}/4, долей {len(m['beats'])}, тактов {len(m['downbeats'])}, частей {len(m['sections'])}, "
              f"дропы {m['drops']}, провалы {m['breaks']}, длина {m['dur']} с")
    elif cmd == 'keys' and len(a) >= 2:
        ks = build_keys(_opt(a, '--cues'), _opt(a, '--markers'), _opt(a, '--video'), float(_opt(a, '--dur')) if '--dur' in a else None)
        json.dump(ks, open(a[1], 'w'), ensure_ascii=False, indent=1)
        from collections import Counter
        print(f"{len(ks['keys'])} кадров, сцена {ks['dur']} с: " + ', '.join(f'{k} {v}' for k, v in Counter(k['class'] for k in ks['keys']).items()))
    elif cmd == 'plan' and len(a) >= 4:
        music, ks = json.load(open(a[1])), json.load(open(a[2])); os.makedirs(os.path.dirname(os.path.abspath(a[3])), exist_ok=True)
        sp = tuple(float(v) for v in _opt(a, '--speed', '0.82,1.22').split(','))
        off = _opt(a, '--offset', '0'); off = off if off == 'auto' else float(off)
        pins = dict(p.split('=', 1) for p in _multi(a, '--pin'))
        locks = [tuple(float(v) for v in l.split('-')) for l in _multi(a, '--lock')]
        sy = plan(music, ks, sp, _opt(a, '--snap', 'beat'), off, pins, locks, '--fit-end' in a)
        sy.update(scene_view(sy, music)); json.dump(sy, open(a[3], 'w'), ensure_ascii=False, indent=1)
        d = os.path.dirname(os.path.abspath(a[3])); json.dump(sy['warp'], open(os.path.join(d, 'warp.json'), 'w'))
        write_sync_js(sy, os.path.join(d, 'sync.js'))
        if '--track' in a: music_cut(_opt(a, '--track'), sy, os.path.join(d, 'track_cut.wav'))
        print(report(sy)); print('\n→', a[3], '+ warp.json, sync.js' + (', track_cut.wav' if '--track' in a else ''))
    elif cmd == 'grid' and len(a) >= 4:
        music = json.load(open(a[1])); sy = grid_only(music, float(a[3]), float(_opt(a, '--offset', '0')))
        json.dump(sy, open(a[2], 'w'), ensure_ascii=False); write_sync_js(sy, os.path.join(os.path.dirname(os.path.abspath(a[2])), 'sync.js'))
        print(f"сетка: {len(sy['beats_scene'])} долей, {len(sy['downbeats_scene'])} тактов в {a[3]} с сцены → sync.js")
    elif cmd == 'report' and len(a) >= 2: print(report(json.load(open(a[1]))))
    elif cmd == 'fit-music' and len(a) >= 5:
        r = fit_music(a[1], json.load(open(a[2])), json.load(open(a[3])), a[4], float(_opt(a, '--dur')) if '--dur' in a else None)
        print(f"трек с {r['music_offset']} с: на долях {r['on_grid']} из {r['of']} ключевых кадров → {r['out']}")
    elif cmd == 'retime-video' and len(a) >= 4:
        print('→', retime_video(a[1], json.load(open(a[2])), a[3], _opt(a, '--audio')))
    else: print(__doc__)
