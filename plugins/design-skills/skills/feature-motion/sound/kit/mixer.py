#!/usr/bin/env python3
"""mixer.py — сборка слоёв в один звук, таймлайн ролика и мастер.

stack()    — собрать 2–5 звуков в один: у каждого слоя роль и своя полоса, атаки сведены в одну,
             низ выровнен по фазе, общая склейка, общее пространство, контроль низа.
Session    — дорожки и клипы по времени или кадрам, автоматизация, посылы на общие шины,
             дакинг, импорт меток кита (cues.json), мастер, сведение с видео.
master()   — контроль низа, верха, склейка, громкость по LUFS и true peak, отчёт.

Рецепты хранятся в JSON и пересобираются одной командой:
    python3 mixer.py stack   recipe.json out.wav [--sheet out.png]
    python3 mixer.py session session.json out.wav [--video in.mp4 --mux out.mp4]
    python3 mixer.py pack    sfx [--character calm|fun|strict] [--set tap=ui_click_warm_01 ...]   звуки под метки кита
"""
import json, os, subprocess, sys
import numpy as np
from scipy import signal as sg
import sfx as S
import dsp as D
import morph as M

SR = S.SR
_cache = {}


_hits = {}


def _module_call(mod, expr):
    return eval(expr, {'__builtins__': {}}, {k: getattr(mod, k) for k in dir(mod) if not k.startswith('_')})


def load(src):
    """Источник: массив; путь к файлу; код из библиотеки; 'recipe:имя' — рецепт stack из sfx-library/recipes;
    'synth:boom(note="A0")' — инструмент synth.py; 'resynth:grain_riser("ui_ding_bright_02", 2)' — синтез из записи;
    'soft:cuelume.default.tap' — эталон мягкого интерфейса из soft.py (bencho.<имя> или cuelume.<тема>.<сигнал>)."""
    if isinstance(src, np.ndarray): return src
    if src not in _cache:
        if src.startswith('synth:'):
            import synth
            _cache[src] = _module_call(synth, src[6:])
        elif src.startswith('resynth:'):
            import resynth
            _cache[src] = _module_call(resynth, src[8:])
        elif src.startswith('soft:'):
            import soft
            _cache[src] = soft.render(src[5:])
        elif src.startswith('recipe:'):
            import library as L
            d = json.load(open(os.path.join(L.ROOT, 'recipes', src[7:] + '.json'))); layers = d.pop('layers')
            y, info = stack(layers, info=True, **{k: (tuple(v) if k == 'space' and v else v) for k, v in d.items() if not k.startswith('_')})
            _cache[src] = y; _hits[src] = info['hit']
        elif os.path.exists(src): _cache[src] = S.load(src)
        else:
            import library as L
            _cache[src] = L.get(src)
    return _cache[src].copy()


# ── полосы ──────────────────────────────────────────────────────────────────
def split(x, freqs=(120, 2500)):
    """Разделить на полосы кроссоверами Линквица — Райли 24 дБ/окт. Сумма полос даёт исходную АЧХ."""
    out = []; rest = x
    for f in freqs:
        lo = sg.butter(2, f, 'low', fs=SR, output='sos'); hi = sg.butter(2, f, 'high', fs=SR, output='sos')
        out.append(sg.sosfilt(lo, sg.sosfilt(lo, rest, axis=0), axis=0))
        rest = sg.sosfilt(hi, sg.sosfilt(hi, rest, axis=0), axis=0)
    return out + [rest]


def band(x, lo=None, hi=None):
    """Оставить полосу lo…hi Гц (24 дБ/окт). None — без ограничения с этой стороны."""
    b = ([('hp24', lo)] if lo else []) + ([('lp24', hi)] if hi else [])
    return S.eq(x, *b) if b else x


def low_control(x, mono_below=120.0, hp=28.0, tame=0.0):
    """Контроль низа: инфразвук ниже hp срезан (он съедает запас громкости и не слышен), всё ниже mono_below
    сведено в моно (в стерео низ гасит сам себя на одном динамике), tame дБ — компрессия низа."""
    x = S.eq(x, ('hp24', hp)) if hp else x
    if x.ndim == 1 and not tame: return x
    lo, rest = split(x, (mono_below,))
    if x.ndim == 2: m = lo.mean(1); lo = np.stack([m, m], 1)
    if tame:
        p = S.db(S.env(lo, 20).max()); lo = S.comp(lo, p - 2*tame, 3, 15, 180, knee=6, rms_ms=20)
    return lo + rest


def top_control(x, harsh=(2500.0, 6000.0), thr=-7.0, amount=0.6, lp=18000.0):
    """Контроль верха: полоса резкости harsh приглушается только в те моменты, когда она выпирает над общим
    уровнем больше, чем на thr дБ (динамический эквалайзер). lp срезает ультразвуковой мусор."""
    lo, mid, hi = split(x, harsh)
    over = S.db(S.env(mid, 8)) - S.db(S.env(x, 8)) - thr
    gr = S._smooth(-np.clip(over, 0, 24)*amount, rise=0.08, fall=0.003)
    y = lo + mid*S._col(S.amp(gr), x) + hi
    return S.eq(y, ('lp', lp)) if lp else y


def glue(x, gr=2.0, ratio=2.0, attack=30.0, release=150.0):
    """Склейка шины: мягкая компрессия, которая на самом громком месте срезает gr дБ. Слои начинают двигаться вместе."""
    if gr <= 0: return x
    p = float(S.db(S.env(x, 10).max())); thr = p - gr/(1 - 1/ratio)
    return S.comp(x, thr, ratio, attack, release, knee=6, rms_ms=10, makeup=gr*0.5)


def report(x):
    import see
    r = see.bands(x); r['lufs_i'] = round(S.lufs(x), 1); r['dur'] = round(len(x)/SR, 2)
    return r


def master(x, lufs=-14.0, tp=-1.0, mono_below=120.0, hp=28.0, deharsh=True, glue_db=1.5, mode='i'):
    """Мастер: контроль низа → контроль верха → склейка → громкость до lufs → лимитер до tp. → (звук, отчёт)."""
    y = low_control(S.stereo(x), mono_below, hp)
    if deharsh: y = top_control(y)
    y = glue(y, glue_db)
    y = S.normalize(y, lufs=lufs, tp=tp, mode=mode)
    return y, report(y)


# ── преобразование одного источника по описанию ─────────────────────────────
def shape(x, sp):
    """Применить описание слоя или клипа (словарь) к звуку. Ключи, в порядке применения:
    start, end (с) · hpss ('tone' | 'hit') · reverse · speed (вариспид, полутоны) · glide (пт, глиссандо в атаке) · stretch (×) · pitch (полутоны,
    длина та же) · formant (bool) · tune (нота) · smear (×) · eq [[тип, f, дБ, Q], …] · hp, lp (Гц) ·
    tilt (дБ: + ярче, − темнее; полка 2,5 кГц на дБ и 300 Гц на −дБ/2) · air (дБ, полка 9 кГц) · harm (дБ гармоник низа) ·
    transient [атака дБ, хвост дБ] · sat (дБ) · width · fade [in мс, out мс]."""
    if 'start' in sp or 'end' in sp: x = S.cut(x, sp.get('start', 0), sp.get('end'))
    if sp.get('hpss'): tone, hit = M.hpss(x); x = tone if sp['hpss'] == 'tone' else hit
    if sp.get('reverse'): x = S.reverse(x)
    if sp.get('speed'): x = M.varispeed(x, sp['speed'])
    if sp.get('glide'):                                    # глиссандо в атаке: от ±glide пт к своей высоте за 120 мс
        g = float(sp['glide']); ng = S.N(sp.get('glide_ms', 120)/1000)
        x = M.speed_curve(x, np.r_[np.linspace(2**(-g/12), 1.0, ng), np.ones(len(x) + ng)])
    if sp.get('stretch', 1) != 1: x = M.stretch(x, sp['stretch'], sp.get('protect', 0.04))
    if sp.get('pitch'): x = M.pitch(x, sp['pitch'], sp.get('formant', False))
    if sp.get('tune'): x, _ = M.tune(x, sp['tune'])
    if sp.get('smear'): x = M.smear(x, sp['smear'])
    if sp.get('eq'): x = S.eq(x, *[tuple(b) for b in sp['eq']])
    if sp.get('harm') is not None: x = S.bass_harmonics(x, 150, 10.0, sp['harm'])   # низ слышен на телефоне (до среза полосы)
    if sp.get('hp') or sp.get('lp'): x = band(x, sp.get('hp'), sp.get('lp'))
    if sp.get('tilt'): x = S.eq(x, ('low', 300, -sp['tilt']/2), ('high', 2500, sp['tilt']))
    if sp.get('air'): x = S.eq(x, ('high', 9000, sp['air']))
    if sp.get('transient'): x = S.transient(x, *sp['transient'])
    if sp.get('sat'): x = S.saturate(x, sp['sat'], sp.get('sat_kind', 'tube'))
    if 'width' in sp and x.ndim == 2: x = S.width(x, sp['width'])
    if sp.get('fade'): x = S.fade(x, *sp['fade'])
    return x


def tail_level(x):
    """Уровень незадолго до конца (окно −110…−60 мс) относительно пика, дБ. Выше −35 — звук оборван."""
    if len(x) < S.N(0.2): return -120.0
    return float(S.db(S.env(x[-S.N(0.11):-S.N(0.06)], 5).max()) - S.db(S.peak(x)))


def close_tail(x, floor=-50.0):
    """Закрыть конец слоя: оборванный звук (см. tail_level) — длинным фейдом до 0,7 с или 35 % длины,
    остальной — коротким (15 % длины, до 0,25 с), чтобы на тихом хвосте не было ступеньки."""
    if tail_level(x) >= floor: return S.fade(x, 0, min(700, len(x)/SR*350))
    return S.fade(x, 0, min(250, len(x)/SR*150))


def save_sound(path, y, hit=0.0, meta=None):
    """Сохранить собранный звук и рядом — <файл>.json с точкой удара (hit, секунды от начала файла).
    Session привязывает такой звук к кадру по этой точке: anchor='hit'."""
    S.save(path, y); json.dump(dict(hit=round(float(hit), 4), **(meta or {})), open(path + '.json', 'w'), ensure_ascii=False, indent=1)
    return path


def anchor_offset(x, mode='onset', src=None):
    """Сколько секунд от начала файла до точки привязки: onset — атака, peak — максимум огибающей,
    end — конец (райзеры и свеллы, которые должны закончиться в событии), start — начало файла."""
    if isinstance(mode, (int, float)): return float(mode)
    if mode == 'hit' and isinstance(src, str) and src in _hits: return _hits[src]
    if mode == 'hit':
        side = (src + '.json') if isinstance(src, str) else None
        if side and os.path.exists(side): return json.load(open(side))['hit']
        mode = 'onset'
    if mode == 'start': return 0.0
    if mode == 'end': return len(x)/SR
    if mode == 'peak': return float(np.argmax(S.env(x, 5)))/SR
    return S.onset(x, -35)


# ── stack: несколько звуков в один ──────────────────────────────────────────
ROLES = {  # роль → полоса по умолчанию и поведение
    'sub':    dict(lo=None, hi=110,  space=False, mono=True),    # один слой владеет сабом; сухой и в моно
    'body':   dict(lo=90,   hi=1600, space=True),                # вес и характер
    'attack': dict(lo=1500, hi=None, space=False, transient=(6, -6), cut=0.3),   # щелчок контакта, короткий
    'tail':   dict(lo=220,  hi=9000, space=True),                # хвост, осыпь, эхо
    'air':    dict(lo=5000, hi=None, space=True),                # блеск и воздух
    'full':   dict(lo=None, hi=None, space=True),                # без ограничений
}


def _align_low(ref, x, fc=160, max_ms=8.0):
    """Подобрать сдвиг (в пределах ±max_ms) и полярность x, при которых его низ складывается с низом ref,
    а не вычитается. → (сдвиг в сэмплах, полярность ±1, выигрыш в дБ)."""
    n = min(len(ref), len(x), S.N(0.6)); a = S.eq(S.mono(ref)[:n], ('lp24', fc)); b = S.eq(S.mono(x)[:n], ('lp24', fc))
    if S.rms(b) < 1e-5 or S.rms(a) < 1e-5: return 0, 1, 0.0
    k = S.N(max_ms/1000); c = sg.correlate(a, b, 'full')[n-1-k:n+k]
    i = int(np.argmax(np.abs(c))); lag = i - k; pol = 1 if c[i] > 0 else -1
    before = S.rms(a + b); bb = np.roll(b, lag)*pol; after = S.rms(a + bb)
    return lag, pol, float(S.db(after) - S.db(before))


def room(x, spec):
    """Эффект пространства (только «мокрый» сигнал) по описанию: (RT60, дБ) | 'пресет' | 'ir:…' | ['пресет', дБ]
    | ['пресет', дБ, {параметры}] — например {'decay_scale': 0.7} или {'pre': 0.03}.
    Низ возврата срезан на 220 Гц: реверберация на басу мутит микс."""
    import space as P
    if isinstance(spec, (list, tuple)) and len(spec) in (2, 3) and isinstance(spec[0], str):
        w = P.space(x, spec[0], wet=spec[1], dry=False, **(spec[2] if len(spec) == 3 else {}))
    elif isinstance(spec, str):
        w = P.space(x, spec, dry=False)
    else:
        w = S.reverb(x, spec[0], spec[1], damp=0.6, hp=220, lp=8000, dry=False)
    return S.eq(w, ('hp', 220))


def stack(layers, key=None, drive=3.0, glue_db=2.0, space=(1.6, -15.0), mono_below=120.0, peak=-1.0, lufs=None,
          tail_fade=None, info=False):
    """Собрать один звук из слоёв. layers — список словарей:
        src    — код из библиотеки, путь, массив или 'synth:kick("G1")'
        role   — sub | body | attack | tail | air | full: задаёт полосу и поведение (ROLES)
        gain   — дБ; at — сдвиг от общей атаки, с (хвост +0,03…0,1; предудар −0,02); pan −1…1
        anchor — чем слой привязан к общей атаке: onset (по умолчанию), peak, end, start
        tune   — true: подтянуть к key; и любые ключи shape(): pitch, speed, stretch, reverse, hpss, eq, sat…
        lo, hi — своя полоса вместо полосы роли
    key — нота (например 'A'): тональные слои с tune подтягиваются к ней, чтобы не было биений.
    drive — общая ламповая сатурация (дБ), склеивает гармониками; glue_db — компрессия шины;
    space — общее пространство для всех слоёв, кроме сухих: (RT60, уровень дБ) — простая синтетическая реверберация;
    имя пресета space.py ('hall_80s', 'plate_bright', 'shimmer_octave', 'spring_vintage', …) или 'ir:<код или слова>' —
    настоящее помещение; [пресет, уровень дБ] — то же с уровнем; None — без пространства.
    Возвращает звук (стерео), при info=True — ещё и отчёт: слои, замеры и hit — точка общей атаки в файле (с)."""
    prepared = []; rows = []
    for sp in layers:
        role = ROLES[sp.get('role', 'full')]; x = load(sp['src'])
        q = dict(sp)
        if q.get('tune') is True: q['tune'] = key
        x = close_tail(shape(x, q))
        off = anchor_offset(x, sp.get('anchor', 'onset'), sp['src'])
        x = band(x, sp.get('lo', role['lo']), sp.get('hi', role['hi']))
        if role.get('transient') and 'transient' not in sp: x = S.transient(x, *role['transient'])
        if role.get('cut'): x = S.fade(x[:S.N(off + role['cut'])], 0, role['cut']*600)
        if role.get('mono'): x = S.mono(x)
        x = S.stereo(x) if x.ndim == 1 and not sp.get('pan') else (S.pan(x, sp['pan']) if sp.get('pan') else x)
        prepared.append(dict(x=x*S.amp(sp.get('gain', 0)), t=sp.get('at', 0.0) - off, role=sp.get('role', 'full'),
                             space=sp.get('space', role['space']), name=sp['src'] if isinstance(sp['src'], str) else 'array'))
    t0 = min(p['t'] for p in prepared)
    for p in prepared: p['i'] = S.N(p['t'] - t0)
    # выравнивание низа по фазе относительно слоя-якоря (sub, иначе самый низкий)
    ref = next((p for p in prepared if p['role'] == 'sub'), None) or min(prepared, key=lambda p: S.centroid(p['x']))
    n = max(p['i'] + len(p['x']) for p in prepared)
    def placed(p):
        y = np.zeros((n, 2)); y[p['i']:p['i']+len(p['x'])] = p['x']; return y
    R = placed(ref)
    for p in prepared:
        lag = pol = 0; gain_db = 0.0
        if p is not ref and p['role'] not in ('attack', 'air'):
            lag, pol, gain_db = _align_low(R, placed(p))
            if gain_db > 0.5:
                p['x'] = p['x']*pol; p['i'] = max(0, p['i'] + lag)
            else: lag = 0; pol = 1; gain_db = 0.0
        rows.append(dict(src=p['name'], role=p['role'], at_ms=round((p['i']/SR + t0)*1000, 1),
                         lag_ms=round(lag/SR*1000, 2), polarity=pol or 1, low_gain_db=round(gain_db, 1)))
    n = max(p['i'] + len(p['x']) for p in prepared)
    dry = np.zeros((n, 2)); wetsrc = np.zeros((n, 2))
    for p in prepared:
        (wetsrc if p['space'] else dry)[p['i']:p['i']+len(p['x'])] += p['x']
    y = dry + wetsrc
    if drive: y = S.saturate(y, drive, 'tube', mix=0.6)
    y = glue(y, glue_db)
    if space:
        w = room(wetsrc, space)
        y = S.pad(y, len(w)) + w
    y = low_control(y, mono_below)
    y = S.fade(y, 0, tail_fade if tail_fade is not None else min(400, len(y)/SR*200))
    y = S.normalize(y, lufs=lufs, tp=peak) if lufs is not None else S.normalize(y, peak_db=peak, tp=peak)
    if not info: return y
    return y, dict(layers=rows, out=report(y), hit=round(-t0, 4))


# ── набор звуков под метки кита feature-motion ──────────────────────────────
CUES = ('tap', 'pop', 'type', 'whoosh', 'swoosh', 'coins', 'riser', 'success', 'hit', 'tear')
PACKS = {  # характер движения из брифа (§1.1 скилла) → источник для каждой метки кита
    'calm': dict(tap='ui_tap_bright_01', pop='toon_pop_warm_01', type='ui_knock_bright_01', whoosh='none',
                 swoosh='none', coins='toon_sparkle_bright_01', riser='resynth:grain_riser("ui_ding_bright_02", 2.0, 12)',
                 success='recipe:ui_success_chime', hit='cine_hit_warm_02'),
    'fun': dict(tap='ui_click_warm_01', pop='toon_pop_warm_02', type='ui_knock_bright_02', whoosh='toon_whoosh_warm_02',
                swoosh='toon_whoosh_warm_01', coins='toon_sparkle_bright_01', riser='resynth:grain_riser("toon_pop_warm_01", 2.0, 12)',
                success='toon_success_low_01', hit='recipe:imp_toon_bonk'),
    'strict': dict(tap='mech_assembly_bright_18', pop='ui_ding_warm_01', type='mech_assembly_bright_04', whoosh='none',
                   swoosh='none', coins='ui_ding_bright_01', riser='resynth:grain_riser("mech_assembly_bright_07", 2.0, 7)',
                   success='recipe:ui_success_chime', hit='recipe:mech_heavy_lock'),
}


def pack(out_dir, character='calm', overrides=None, lufs=-18.0):
    """Папка <метка>.wav под метки кита (tap, pop, type, whoosh, swoosh, coins, riser, success, hit) из записей и рецептов.
    Атака каждого звука — в начале файла (кит ставит метку на момент события), громкость выровнена (LUFS-M), пик ≤ −1 dBTP.
    'none' — метка молчит: файл удаляется, кит пропускает метку (по умолчанию так у переходов в calm и strict).
    tear (бумажный разрыв) в библиотеке нет: метка остаётся за заглушкой make_sfx.py. → {метка: источник}."""
    m = dict(PACKS[character]); m.update(overrides or {}); os.makedirs(out_dir, exist_ok=True); done = {}
    for cue, src in m.items():
        f = os.path.join(out_dir, cue + '.wav')
        if src == 'none':
            if os.path.exists(f): os.remove(f)
            done[cue] = 'none'; continue
        x = load(src)
        a = _hits[src] if src in _hits else S.onset(x, -40)
        x = close_tail(S.fade(x[max(0, S.N(a - 0.002)):], 0.5, 0))
        S.save(f, S.normalize(x, lufs=lufs, tp=-1)); done[cue] = src
    return done


# ── Session: таймлайн ───────────────────────────────────────────────────────
class Session:
    """Таймлайн ролика. Время — секунды или кадры строкой 'f123' (по fps сессии).

        ses = Session(dur=20, fps=60)
        ses.track('ui', gain=-3, send={'room': -18})
        ses.track('hits', send={'hall': -12})
        ses.track('music', gain=-6)
        ses.bus('room', rt60=0.35); ses.bus('hall', rt60=2.2, pre=0.03)
        ses.clip('ui', 'ui_tap_bright_01', 'f120', vary=1)             # атака встанет в кадр 120
        ses.clip('hits', big_impact, 6.5)
        ses.clip('hits', 'cine_riser_sub_01', 6.5, anchor='end')        # райзер закончится на ударе
        ses.clip('music', 'music.wav', 0, anchor='start')
        ses.auto('music', 'gain', [(0, -60), (1.5, 0), (18, 0), (20, -60)])
        ses.duck('music', 'hits', depth=5)
        y, rep = ses.render(lufs=-14); ses.save('mix.wav', video='preview.mp4')
    """

    def __init__(self, dur, fps=60):
        self.dur, self.fps = float(dur), fps
        self.tracks, self.buses, self.order = {}, {}, []

    def t(self, at):
        return int(at[1:])/self.fps if isinstance(at, str) and at.startswith('f') else float(at)

    def track(self, name, gain=0.0, pan=0.0, send=None, fx=None, mute=False):
        """Дорожка. send — {'шина': уровень дБ}; fx — описание обработки всей дорожки (ключи shape())."""
        self.tracks[name] = dict(gain=gain, pan=pan, send=send or {}, fx=fx or {}, clips=[], auto={}, duck=[], mute=mute)
        self.order.append(name); return self

    def bus(self, name, rt60=0.4, pre=0.01, damp=0.55, hp=250, lp=8000, gain=0.0, preset=None, opts=None):
        """Общая шина реверберации: одна комната на все звуки, которые в неё посланы. preset — пресет space.py
        или 'ir:<место>' (тогда rt60, pre, damp не нужны), opts — его параметры, например {'decay_scale': 0.7}."""
        self.buses[name] = dict(rt60=rt60, pre=pre, damp=damp, hp=hp, lp=lp, gain=gain, preset=preset, opts=opts or {}); return self

    def clip(self, track, src, at, gain=0.0, pan=None, anchor='hit', vary=0.0, seed=None, send=None, **shape_keys):
        """Клип. at — момент, в который должна прийтись точка привязки anchor: hit (точка удара из stack, иначе атака),
        onset (атака), peak (пик), end (конец), start (начало) или число секунд от начала файла.
        vary — случайная вариация высоты (± полутоны) и громкости для повторяющихся звуков.
        send — {'шина': дБ}: поправка посыла этого клипа к посылу дорожки (повтор глубже или суше в пространстве)."""
        self.tracks[track]['clips'].append(dict(src=src, at=self.t(at), gain=gain, pan=pan, anchor=anchor,
                                                vary=vary, seed=seed, send=send or {}, shape=shape_keys)); return self

    def auto(self, track, param, points):
        """Автоматизация дорожки: param — gain (дБ), pan (−1…1), lp, hp (Гц). points — [(время, значение), …]."""
        self.tracks[track]['auto'][param] = [(self.t(a), v) for a, v in points]; return self

    def duck(self, track, by, depth=6.0, attack=8.0, release=250.0):
        """Приглушать дорожку track на depth дБ, пока звучит дорожка by."""
        self.tracks[track]['duck'].append(dict(by=by, depth=depth, attack=attack, release=release)); return self

    def from_cues(self, path, track, mapping=None, gain_db=0.0, vary=0.0):
        """Импорт меток кита (cues.json: [{name, at, gain}]). mapping — {имя метки: код библиотеки или путь};
        метки без соответствия пропускаются и возвращаются списком."""
        cues = json.load(open(path)); missed = set(); mapping = mapping or {}
        for i, c in enumerate(cues):
            src = mapping.get(c['name'])
            if src is None: missed.add(c['name']); continue
            self.clip(track, src, c['at'], gain=float(S.db(max(c.get('gain', 1), 1e-4))) + gain_db, vary=vary, seed=i)
        return sorted(missed)

    def _curve(self, pts, n):
        tt = np.arange(n)/SR; return np.interp(tt, [p[0] for p in pts], [p[1] for p in pts])

    def _render_track(self, name):
        tr = self.tracks[name]; n = S.N(self.dur); y = np.zeros((n, 2)); log = []
        own = sorted({b for c in tr['clips'] for b in c.get('send', {}) if b in tr['send']})   # шины с посылом по клипам
        ys = {b: np.zeros((n, 2)) for b in own}
        for c in tr['clips']:
            x = shape(load(c['src']), c['shape'])
            if c['vary']: x = S.vary(x, c['vary'], 1.0, c['seed'])
            off = anchor_offset(x, c['anchor'], c['src']); i = S.N(c['at'] - off)
            x = S.pan(x, c['pan']) if c['pan'] is not None else S.stereo(x)
            x = x*S.amp(c['gain'])
            a, b = max(0, i), min(n, i + len(x))
            if b > a:
                y[a:b] += x[a - i:b - i]
                for bus in own: ys[bus][a:b] += x[a - i:b - i]*S.amp(c.get('send', {}).get(bus, 0.0))
            log.append(dict(track=name, src=c['src'] if isinstance(c['src'], str) else 'array', at=round(c['at'], 4),
                            frame=round(c['at']*self.fps, 2), clipped_start=i < 0))
        au = tr['auto']
        def chain(y):
            if tr['fx']: y = shape(y, tr['fx'])[:n]
            if 'hp' in au: y = D.svf(y, self._curve(au['hp'], n), 0.1, 'hp')
            if 'lp' in au: y = D.svf(y, self._curve(au['lp'], n), 0.1, 'lp')
            g = self._curve(au['gain'], n) if 'gain' in au else 0.0
            y = y*S.amp(g + tr['gain'])[:, None] if 'gain' in au else y*S.amp(tr['gain'])
            if 'pan' in au or tr['pan']:
                p = self._curve(au['pan'], n) if 'pan' in au else np.full(n, tr['pan'])
                th = (np.clip(p, -1, 1) + 1)*np.pi/4
                y = np.stack([y[:, 0]*np.cos(th), y[:, 1]*np.sin(th)], 1)*np.sqrt(2)
            return y
        self._sends[name] = {bus: chain(v) for bus, v in ys.items()}
        return chain(y), log

    def render(self, master_on=True, lufs=-14.0, tp=-1.0, **mk):
        """Свести. → (стерео, отчёт): отчёт содержит мастер-замеры, уровни дорожек и список клипов с кадрами."""
        n = S.N(self.dur); stems = {}; log = []; self._sends = {}
        for name in self.order:
            if self.tracks[name]['mute']: continue
            stems[name], lg = self._render_track(name); log += lg
        for name, tr in self.tracks.items():
            for d in tr['duck']:
                if name in stems and d['by'] in stems:
                    key = stems[d['by']]
                    stems[name] = S.duck(stems[name], key, d['depth'], d['attack'], d['release'])
                    for bus, v in self._sends.get(name, {}).items():
                        self._sends[name][bus] = S.duck(v, key, d['depth'], d['attack'], d['release'])
        mix = sum(stems.values()) if stems else np.zeros((n, 2))
        for bname, b in self.buses.items():
            feed = sum((self._sends.get(t, {}).get(bname, stems[t])*S.amp(tr['send'][bname])
                        for t, tr in self.tracks.items() if t in stems and bname in tr['send']), np.zeros((n, 2)))
            if S.peak(feed) > 0:
                if b.get('preset'): w = S.pad(room(feed, [b['preset'], b['gain'], b.get('opts', {})]), n)
                else: w = S.reverb(feed, b['rt60'], b['gain'], b['pre'], b['damp'], b['hp'], b['lp'], dry=False)
                mix = mix + w[:n]
        rep = dict(tracks={k: dict(lufs_i=round(S.lufs(v), 1), peak=round(float(S.db(S.peak(v))), 1)) for k, v in stems.items()}, clips=log)
        if master_on: mix, rep['master'] = master(mix, lufs, tp, **mk)
        else: rep['master'] = report(mix)
        self.out, self.stems, self.rep = mix, stems, rep
        return mix, rep

    def save(self, path, video=None, mux_out=None, stems_dir=None):
        """Сохранить микс (WAV 24 бита). video — подложить звук под ролик (видео копируется без перекодирования)."""
        S.save(path, self.out)
        if stems_dir:
            for k, v in self.stems.items(): S.save(os.path.join(stems_dir, k + '.wav'), v)
        if video: mux(video, path, mux_out or os.path.splitext(video)[0] + '_sound.mp4')
        return path

    def from_config(self, cfg):
        """Шины 'ui' и 'hero' из sound_config.json (brief.py apply): пространство и длина хвоста по жанру и темпу."""
        for name, (preset, gain, opts) in cfg['buses'].items(): self.bus(name, preset=preset, gain=gain, opts=opts)
        return self

    @classmethod
    def from_json(cls, d):
        """Сессия из словаря: {dur, fps, buses: {имя: {...}}, tracks: [{name, gain, send, clips: [{src, at, ...}],
        auto: {gain: [[t, v], …]}, duck: [{by, depth}]}]}."""
        s = cls(d['dur'], d.get('fps', 60))
        for k, b in d.get('buses', {}).items(): s.bus(k, **b)
        for tr in d['tracks']:
            s.track(tr['name'], tr.get('gain', 0), tr.get('pan', 0), tr.get('send'), tr.get('fx'), tr.get('mute', False))
            for c in tr.get('clips', []):
                c = dict(c); s.clip(tr['name'], c.pop('src'), c.pop('at'), **c)
            for p, pts in tr.get('auto', {}).items(): s.auto(tr['name'], p, pts)
            for dk in tr.get('duck', []): s.duck(tr['name'], **dk)
        return s


def mux(video, wav, out, bitrate='320k'):
    """Подложить звук под видео: видеопоток копируется, звук кодируется в AAC."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', wav, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', bitrate, '-shortest', '-movflags', '+faststart', out], check=True)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'stack':
        d = json.load(open(a[1])); layers = d.pop('layers')
        y, info = stack(layers, info=True, **{k: (tuple(v) if k == 'space' and v else v) for k, v in d.items() if not k.startswith('_')})
        save_sound(a[2], y, info['hit'], dict(recipe=os.path.basename(a[1]))); print(json.dumps(info, ensure_ascii=False, indent=1))
        if '--sheet' in a:
            import see; see.sheet([a[2]], a[a.index('--sheet')+1])
    elif len(a) >= 2 and a[0] == 'pack':
        ch = a[a.index('--character')+1] if '--character' in a else 'calm'
        ov = dict(v.split('=', 1) for i, v in enumerate(a) if i and a[i-1] == '--set')
        for cue, src in pack(a[1], ch, ov).items(): print(f'{cue:8} ← {src}')
    elif len(a) >= 3 and a[0] == 'session':
        ses = Session.from_json(json.load(open(a[1]))); y, rep = ses.render()
        ses.save(a[2], video=a[a.index('--video')+1] if '--video' in a else None, mux_out=a[a.index('--mux')+1] if '--mux' in a else None)
        print(json.dumps({k: rep[k] for k in ('master', 'tracks')}, ensure_ascii=False, indent=1))
    else:
        print(__doc__)
