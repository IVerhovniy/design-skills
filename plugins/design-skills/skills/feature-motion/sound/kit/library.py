#!/usr/bin/env python3
"""library.py — библиотека звуков: замер, теги, кодовые имена, поиск.

Исходники кладутся в sfx-library/_inbox. scan замеряет каждый файл, даёт ему кодовое имя
<жанр>_<роль>_<тембр>_<NN> и теги, пишет готовый WAV в sfx-library/lib/<жанр>/, переносит
оригинал в sfx-library/_src/ и обновляет каталог (catalog.json и CATALOG.md).

    python3 library.py scan  [--dry]                   разобрать _inbox
    python3 library.py find  <слова...> [--play] [-n 12]   поиск по кодам, тегам, русским словам
    python3 library.py play  <код|путь>                послушать (afplay)
    python3 library.py show  <код>                     все замеры звука
    python3 library.py roles [жанр]                    кандидаты из библиотеки на каждую роль слоя в импакте

Модуль:  import library as L;  x = L.get('cine_boom_low_02');  L.find('удар низкий длинный')
"""
import json, os, re, shutil, subprocess, sys, unicodedata
import numpy as np
from scipy import signal as sg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx as S

# Библиотека: переменная SFX_LIBRARY или папка sfx-library рядом с kit/. В скилле библиотека лежит в папке плагина
# и при обновлении перезаписывается: свои звуки добавляй в копию (cp -r sfx-library ~/проект/) и укажи SFX_LIBRARY.
ROOT = os.path.normpath(os.environ.get('SFX_LIBRARY') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sfx-library'))
INBOX, SRC, LIB = (os.path.join(ROOT, d) for d in ('_inbox', '_src', 'lib'))
CATALOG = os.path.join(ROOT, 'catalog.json')
AUDIO = ('.wav', '.mp3', '.aif', '.aiff', '.flac', '.ogg', '.m4a')

NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
def hz_note(f):
    m = 69 + 12*np.log2(f/440); k = int(round(m)); return f'{NOTES[k % 12]}{k//12-1}', round(float((m-k)*100))


# ── замер ───────────────────────────────────────────────────────────────────
def yin(m, fmin=50, fmax=2000, win=4096):
    """Высота основного тона (YIN) в самом громком месте после атаки. → (Гц, апериодичность 0…1)."""
    e = S.env(m, 20); i = int(np.argmax(e)) + S.N(0.03)
    seg = m[max(0, min(i, len(m)-win-S.N(1/fmin)-1)):]
    tmax = int(S.SR/fmin); tmin = int(S.SR/fmax)
    if len(seg) < win + tmax: seg = S.pad(seg, win + tmax)
    x = seg[:win+tmax]
    r = sg.fftconvolve(x, x[:win][::-1])[win-1:win-1+tmax]                  # r(τ) = Σ x_j x_{j+τ}
    c = np.concatenate([[0], np.cumsum(x**2)])
    d = c[win] + (c[win+np.arange(tmax)] - c[np.arange(tmax)]) - 2*r       # разностная функция
    d[0] = 0; cm = d*np.arange(tmax)/np.maximum(np.cumsum(d), 1e-12); cm[0] = 1
    cand = np.where(cm[tmin:] < 0.2)[0]
    if not len(cand): t = tmin + int(np.argmin(cm[tmin:]))
    else:
        t = tmin + cand[0]
        while t+1 < tmax and cm[t+1] < cm[t]: t += 1
    if 1 <= t < tmax-1:
        a, b, g = cm[t-1], cm[t], cm[t+1]; dt = 0.5*(a-g)/(a-2*b+g) if a-2*b+g else 0
    else: dt = 0
    return S.SR/(t+dt), float(cm[t])


def features(x):
    m = S.mono(x); dur = len(m)/S.SR
    on = S.onset(m, -40); e = S.env(m, 5); ipk = int(np.argmax(e))
    attack = max(0.0, (ipk - S.N(on))/S.SR)
    ed = S.db(e[ipk:]); below = np.where(ed < ed[0] - 30)[0]
    decay = (below[0] if len(below) else len(ed))/S.SR
    f, P = sg.welch(m, S.SR, nperseg=min(4096, max(256, len(m)//2*2)))
    tot = P.sum() + 1e-20
    band = lambda lo, hi: float(P[(f >= lo) & (f < hi)].sum()/tot)
    bands = dict(sub=band(0, 80), low=band(80, 300), mid=band(300, 2000), high=band(2000, 8000), air=band(8000, 24000))
    sel = (f > 100) & (f < 10000); Ps = P[sel] + 1e-20
    flat = float(np.exp(np.mean(np.log(Ps)))/np.mean(Ps))
    f0, ap = yin(m)
    width = 0.0
    if x.ndim == 2:
        mid, side = (x[:, 0]+x[:, 1])/2, (x[:, 0]-x[:, 1])/2
        width = float(S.rms(side)/S.rms(mid))
    return dict(dur=round(dur, 3), ch=1 if x.ndim == 1 else x.shape[1], lufs_m=round(S.lufs_m(x), 1),
                tp=round(S.true_peak(x), 1), onset_ms=round(on*1000, 1), attack_ms=round(attack*1000, 1),
                decay_s=round(decay, 2), centroid=int(S.centroid(m)), flat=round(flat, 3),
                f0=round(f0, 1), aperiod=round(ap, 3), width=round(width, 2),
                hits=len(S.onsets(m, -30, 0.15)), bands={k: round(v, 3) for k, v in bands.items()})


# ── теги ────────────────────────────────────────────────────────────────────
GENRES = {
    'ui':   'интерфейс: клики, тапы, пинги, поп',
    'toon': 'мультяшное и игровое: пружины, бульки, голоса, смешные удары',
    'cine': 'кино и трейлер: удары, бумы, взрывы, райзеры, свеллы, пролёты',
    'dark': 'хоррор и саспенс: тёмные удары, фоны, сердцебиение',
    'mech': 'механика и оружие: затворы, сборка, металл',
    'soft': 'эталон мягкого интерфейса: Bencho и cuelume, синтез, исходный уровень (SOUND_DIRECTION.md §7)',
}
ROLES = {  # роль → русское слово для каталога
    'hit': 'удар', 'boom': 'бум, взрыв', 'thump': 'глухой удар', 'knock': 'стук', 'tap': 'тап', 'click': 'клик',
    'pop': 'поп', 'snap': 'щелчок', 'ding': 'динь, колокольчик', 'chime': 'перезвон', 'drop': 'падение',
    'whoosh': 'свиш, пролёт', 'riser': 'райзер, нарастание', 'swell': 'свелл, накат', 'sweep': 'протяжка',
    'stutter': 'заикание, ретриггер', 'glitch': 'глитч', 'drone': 'фон, гул', 'pulse': 'пульс, сердце',
    'voice': 'голос', 'spring': 'пружина, боинг', 'splat': 'шлепок', 'whistle': 'свисток', 'bell': 'колокол',
    'horn': 'рог', 'jingle': 'джингл', 'fail': 'неудача', 'success': 'успех', 'alert': 'сигнал',
    'bolt': 'затвор', 'assembly': 'сборка, механизм', 'spin': 'вращение', 'swipe': 'свайп', 'sparkle': 'блеск',
    'tension': 'напряжение', 'echo': 'эхо', 'shock': 'ударная волна',
}
# (регулярка по имени файла, жанр или None, роль, доп. теги) — первое совпадение побеждает
RULES = [
    (r'затвор|оружие готово', 'mech', 'bolt', ['metal']),
    (r'сборка', 'mech', 'assembly', ['metal']),
    (r'сердц|heartbeat-ambience', 'dark', 'pulse', []), (r'heartbeat', 'dark', 'pulse', ['hit']),
    (r'свайп', 'ui', 'swipe', []),
    (r'вращени', 'cine', 'spin', []),
    (r'огненн', 'cine', 'whoosh', ['fire']),
    (r'пролёт|пролет', 'cine', 'whoosh', []),
    (r'glass-hit', 'cine', 'hit', ['glass']),
    (r'suspense-ambience', 'dark', 'drone', []), (r'war-horn', 'dark', 'horn', []),
    (r'horror-bell', 'dark', 'bell', []), (r'horror', 'dark', 'hit', []),
    (r'glitch', 'cine', 'glitch', ['scifi']), (r'stutter', 'cine', 'stutter', []),
    (r'riser', 'cine', 'riser', []), (r'swell', 'cine', 'swell', []), (r'sweep', 'dark', 'sweep', []),
    (r'woosh|swoosh|whoosh', 'cine', 'whoosh', []),
    (r'clarinet|cartoon.*suspense', 'toon', 'tension', []),
    (r'laugh|sneeze|gasp|kiss|meow|howl|critter|creature|voice|robot|clown', 'toon', 'voice', []),
    (r'boing', 'toon', 'spring', ['hit']), (r'spring', 'toon', 'spring', []), (r'splat|mud|gore', 'toon', 'splat', []),
    (r'whistle', 'toon', 'whistle', []), (r'bubble', 'toon', 'pop', ['water']),
    (r'cartoon.*bell|bell', 'toon', 'bell', []), (r'glitter|dazzle|fairy', 'toon', 'sparkle', ['magic']),
    (r'failure|game-over', 'toon', 'fail', []), (r'positive|success', 'toon', 'success', []),
    (r'alert', 'toon', 'alert', []), (r'slide', 'toon', 'whoosh', ['game']), (r'rope', 'toon', 'whoosh', []),
    (r'cartoon.*punch', 'toon', 'hit', ['punch']), (r'punch', None, 'hit', ['punch']),
    (r'electric-pop', 'ui', 'pop', ['electric']), (r'pop-click|hard-pop', 'ui', 'click', []), (r'blood-pop', 'toon', 'pop', ['game']),
    (r'drum|logo|trailer|cinematic|movie', 'cine', 'hit', []),
    (r'explosion|boom', None, 'boom', []), (r'shockwave', None, 'shock', []), (r'crash|collision|smash|slam', None, 'hit', ['crash']),
    (r'hit|strike|impact|whack', None, 'hit', []),
    (r'thud|thump', None, 'thump', []), (r'knock', None, 'knock', []), (r'nudge|jerk', None, 'knock', ['soft']),
    (r'sound_of_a_tap', 'ui', 'tap', []), (r'snap|crack', None, 'snap', []),
    (r'ding|ping', 'ui', 'ding', []), (r'chirp', 'ui', 'ding', ['bird']), (r'jingle', 'ui', 'jingle', []),
    (r'drop', None, 'drop', []),
    (r'resonance|reverberation|echo', None, 'echo', []), (r'atmosphere|effect', None, None, []),
]
TAG_RU = {
    'micro': 'до 0,15 с', 'short': 'до 0,6 с', 'medium': 'до 2 с', 'long': 'до 6 с', 'xlong': 'длиннее 6 с',
    'sub': 'саб', 'low': 'низкий', 'warm': 'тёплый', 'bright': 'яркий', 'air': 'воздух',
    'sharp': 'резкая атака', 'swell': 'плавный вход', 'tail': 'длинный хвост', 'dry': 'сухой',
    'tonal': 'тональный', 'noisy': 'шумовой', 'multi': 'несколько ударов', 'wide': 'широкое стерео',
    'metal': 'металл', 'fire': 'огонь', 'water': 'вода', 'magic': 'волшебство', 'game': 'игровой',
    'scifi': 'фантастика', 'crash': 'разрушение', 'punch': 'кулак', 'soft': 'мягкий', 'bird': 'птичка',
    'electric': 'электрический', 'slice': 'нарезка', 'glass': 'стекло', 'hit': 'с ударом',
    'cut': 'хвост обрезан в исходнике',
}
ALIASES = {  # русские слова для поиска → теги
    'удар': 'hit', 'импакт': 'hit', 'бум': 'boom', 'взрыв': 'boom', 'стук': 'knock', 'клик': 'click',
    'щелчок': 'snap', 'тап': 'tap', 'нажатие': 'tap', 'поп': 'pop', 'динь': 'ding', 'колокол': 'bell',
    'свиш': 'whoosh', 'пролёт': 'whoosh', 'переход': 'whoosh', 'райзер': 'riser', 'нарастание': 'riser',
    'свелл': 'swell', 'голос': 'voice', 'смех': 'voice', 'пружина': 'spring', 'фон': 'drone',
    'мульт': 'toon', 'мультяшный': 'toon', 'кино': 'cine', 'трейлер': 'cine', 'интерфейс': 'ui', 'хоррор': 'dark',
    'страшный': 'dark', 'механика': 'mech', 'оружие': 'mech', 'затвор': 'bolt', 'низкий': 'low', 'саб': 'sub',
    'яркий': 'bright', 'короткий': 'short', 'длинный': 'long', 'хвост': 'tail', 'тон': 'tonal', 'шум': 'noisy',
    'резкий': 'sharp', 'мягкий': 'soft', 'металл': 'metal', 'успех': 'success', 'ошибка': 'fail', 'сердце': 'pulse',
}


def auto_tags(name, ft):
    n = unicodedata.normalize('NFC', name).lower(); genre = role = None; extra = []
    for pat, g, r, t in RULES:
        if re.search(pat, n):
            genre, role, extra = g, r, list(t); break
    d, b = ft['dur'], ft['bands']
    t = ['micro' if d < 0.15 else 'short' if d < 0.6 else 'medium' if d < 2 else 'long' if d < 6 else 'xlong']
    lowsum = b['sub'] + b['low']
    if b['sub'] > 0.35: t.append('sub')
    if lowsum > 0.5: t.append('low')
    elif b['mid'] > 0.5: t.append('warm')
    if b['high'] + b['air'] > 0.4: t.append('bright')
    if b['air'] > 0.15: t.append('air')
    if ft['attack_ms'] < 8: t.append('sharp')
    elif ft['attack_ms'] > 150: t.append('swell')
    if ft['decay_s'] > 0.8: t.append('tail')
    elif ft['decay_s'] < 0.12: t.append('dry')
    tonal = ft['aperiod'] < 0.15 and ft['flat'] < 0.2
    if tonal: t.append('tonal')
    elif ft['flat'] > 0.3: t.append('noisy')
    if ft['hits'] >= 4: t.append('multi')
    if ft['width'] > 0.35: t.append('wide')
    if role is None:   # роль по замерам
        role = ('riser' if 'swell' in t and d > 1.5 else 'drone' if d > 4 and ft['hits'] < 3 else
                'boom' if 'low' in t and 'tail' in t else 'hit' if 'sharp' in t else 'echo' if 'tail' in t else 'hit')
    if genre is None:  # жанр по замерам
        genre = 'ui' if d < 0.7 and 'low' not in t and 'tail' not in t else 'cine'
    timbre = next((k for k in ('sub', 'low', 'bright', 'warm') if k in t), 'mid')
    return genre, role, timbre, sorted(set(t + extra)), (hz_note(ft['f0']) if tonal else None)


# ── каталог ─────────────────────────────────────────────────────────────────
def load_catalog():
    return json.load(open(CATALOG)) if os.path.exists(CATALOG) else {}


def save_catalog(cat):
    json.dump(cat, open(CATALOG, 'w'), ensure_ascii=False, indent=1, sort_keys=True)
    write_md(cat)


def license_of(fname):
    """Права на звук. Пользователь подтвердил (17.11.2026): все звуки из бесплатных источников, раздавать можно.
    Если появится звук с ограничениями, поменяй license у него в catalog.json на 'restricted'."""
    src = 'mixkit' if fname.startswith('mixkit-') else 'user' if re.search('[а-яё]', unicodedata.normalize('NFC', fname).lower()) else 'stock'
    return 'free', f'бесплатный источник ({src}), раздавать можно'


def prepare(x):
    """Готовый звук библиотеки: 48 кГц, моно если стерео почти моно, атака в начале, хвост с фейдом, LUFS-M −18, TP ≤ −1."""
    if x.ndim == 2:
        mid, side = (x[:, 0]+x[:, 1])/2, (x[:, 0]-x[:, 1])/2
        if S.rms(side) < 0.08*S.rms(mid): x = mid
    x = S.trim_silence(x, -55, 0.002, 0.05)
    x = S.eq(x, ('hp', 20))
    return S.normalize(x, lufs=-18, tp=-1)


def code_for(cat, genre, role, timbre):
    base = f'{genre}_{role}_{timbre}'; k = 1
    while f'{base}_{k:02d}' in cat: k += 1
    return f'{base}_{k:02d}'


def fingerprint(x):
    """Огибающая 100 Гц — для поиска дублей."""
    e = S.env(S.mono(x), 10)[::480]; return e/(np.linalg.norm(e)+1e-12)


def scan(dry=False, src_dir=INBOX, extra_tags=()):
    cat = load_catalog(); known = {unicodedata.normalize('NFC', v['source']) for v in cat.values()}
    files = sorted(f for f in os.listdir(src_dir) if f.lower().endswith(AUDIO))
    prints = {k: np.array(v['fp']) for k, v in cat.items() if 'fp' in v}
    rows = []
    for fn in files:
        if unicodedata.normalize('NFC', fn) in known: print('  = уже в каталоге:', fn); continue
        x = S.load(os.path.join(src_dir, fn)); y = prepare(x); ft = features(y)
        ft['src_dur'], ft['src_tp'] = round(len(x)/S.SR, 3), round(S.true_peak(x), 1)
        genre, role, timbre, tags, note = auto_tags(fn, ft)
        fp = fingerprint(y)
        dup = None
        for k, p in prints.items():
            L = min(len(p), len(fp))
            if abs(len(p)-len(fp)) <= max(3, 0.03*len(fp)) and float(np.dot(p[:L], fp[:L])) > 0.985: dup = k; break
        code = code_for(cat, genre, role, timbre)
        lic, lic_note = license_of(fn)
        fn_nfc = unicodedata.normalize('NFC', fn)
        entry = dict(source=fn_nfc, genre=genre, role=role, tags=sorted(set(tags) | set(extra_tags)), note=note and f'{note[0]} {note[1]:+d}c',
                     file=f'lib/{genre}/{code}.wav', license=lic, license_note=lic_note, dup_of=dup, **ft)
        rows.append((code, entry))
        if dry: continue
        out = os.path.join(ROOT, entry['file']); S.save(out, y)
        entry['fp'] = [round(float(v), 5) for v in fp]
        cat[code] = entry; prints[code] = fp
        os.makedirs(SRC, exist_ok=True)
        if src_dir == INBOX: shutil.move(os.path.join(src_dir, fn), os.path.join(SRC, fn))
        print(f'  + {code:28} ← {fn}' + (f'   (дубль {dup})' if dup else ''))
    if dry:
        for code, e in rows:
            print(f"{code:28} {e['dur']:6.2f}s {e['centroid']:6}Гц ap {e['aperiod']:.2f} fl {e['flat']:.2f} "
                  f"atk {e['attack_ms']:6.1f} dec {e['decay_s']:5.2f} {','.join(e['tags']):45} {e['note'] or '':9} ← {e['source']}")
    else:
        save_catalog(cat)
    return rows


# ── кандидаты на роли в импакте ─────────────────────────────────────────────
ROLE_RULES = {  # роль слоя в mixer.stack → (условие по замерам, оценка «чем больше, тем лучше»)
    'sub':    (lambda e: e['bands']['sub'] > 0.5 and e['dur'] > 0.6 and e['attack_ms'] < 200,
               lambda e: e['bands']['sub'] - e['attack_ms']/2000),
    'body':   (lambda e: e['bands']['low'] + e['bands']['mid'] > 0.5 and e['attack_ms'] < 60 and e['dur'] > 0.3,
               lambda e: e['bands']['low'] + e['bands']['mid'] - e['attack_ms']/200),
    'attack': (lambda e: e['bands']['high'] + e['bands']['air'] > 0.45 and e['attack_ms'] < 25,
               lambda e: e['bands']['high'] + e['bands']['air'] - e['attack_ms']/50),
    'tail':   (lambda e: e['decay_s'] > 0.6 and e['bands']['mid'] + e['bands']['high'] > 0.3,
               lambda e: e['decay_s'] + e['bands']['high']),
    'air':    (lambda e: e['bands']['high'] + e['bands']['air'] > 0.5 and e['dur'] > 0.5,
               lambda e: e['bands']['air']*2 + e['bands']['high']),
    'pre':    (lambda e: e['role'] in ('riser', 'swell', 'whoosh', 'sweep') or 'swell' in e['tags'],
               lambda e: e['attack_ms']/1000),
}


def roles(genre=None, n=8, cat=None):
    """Для каждой роли слоя — n лучших кандидатов из библиотеки (без дублей и обрезанных хвостов).
    genre ограничивает выбор жанром. Сырьё для рецепта stack: агент выбирает из этого списка."""
    cat = cat or load_catalog(); out = {}
    for role, (ok, score) in ROLE_RULES.items():
        c = [(score(e), k) for k, e in cat.items() if not e.get('dup_of') and 'cut' not in e['tags'] and e['dur'] < 15
             and (genre is None or e['genre'] == genre) and ok(e)]
        out[role] = [k for _, k in sorted(c, reverse=True)[:n]]
    return out


# ── поиск ───────────────────────────────────────────────────────────────────
def _terms(q):
    out = []
    for w in re.split(r'[\s,]+', q.lower().strip()):
        if not w: continue
        out.append(ALIASES.get(w, ALIASES.get(w.rstrip('аеиоуыйяю'), w)))
    return out


def find(q, n=12, cat=None):
    """Поиск: каждое слово ищется в коде, жанре, роли, тегах, ноте и имени исходника. Больше совпадений — выше."""
    cat = cat or load_catalog(); terms = _terms(q); res = []
    for code, e in cat.items():
        hay = [code, e['genre'], e['role'], *e['tags'], (e.get('note') or '').split(' ')[0], e['source'].lower()]
        score = sum(2 if t in hay[:4+len(e['tags'])] else 1 if any(t in h for h in hay) else 0 for t in terms)
        if score and not e.get('dup_of'): res.append((score, code))
    res.sort(key=lambda r: (-r[0], r[1]))
    return [c for _, c in res[:n]]


def path(code):
    if os.path.exists(code): return code
    cat = load_catalog()
    if code not in cat:
        hits = [c for c in cat if c.startswith(code)]
        if len(hits) != 1: raise KeyError(f'{code}: {"нет такого" if not hits else "неоднозначно: " + ", ".join(hits[:6])}')
        code = hits[0]
    p = os.path.join(ROOT, cat[code]['file'])
    if not os.path.exists(p):                                   # в скилле библиотека во FLAC, в рабочей копии — WAV
        for ext in ('.flac', '.wav'):
            q = os.path.splitext(p)[0] + ext
            if os.path.exists(q): return q
    return p


def get(code): return S.load(path(code))


def play(code_or_path):
    subprocess.run(['afplay', path(code_or_path) if not code_or_path.endswith('.wav') or not os.path.exists(code_or_path) else code_or_path])


def describe(code, e):
    tags = ', '.join(TAG_RU.get(t, t) for t in e['tags'])
    return f"{ROLES.get(e['role'], e['role'])}; {tags}" + (f"; нота {e['note']}" if e.get('note') else '')


def write_md(cat):
    lines = ['# Каталог звуков', '',
             'Файл собирает `python3 kit/library.py scan`, руками не править: правки тегов вносить в `catalog.json`, затем `python3 kit/library.py md`.', '',
             'Кодовое имя: `<жанр>_<роль>_<тембр>_<NN>`. Поиск: `python3 kit/library.py find удар низкий хвост`.', '']
    lines += ['| Жанр | Что внутри | Звуков |', '|---|---|---|']
    for g, ru in GENRES.items():
        lines.append(f"| `{g}` | {ru} | {sum(1 for e in cat.values() if e['genre'] == g and not e.get('dup_of'))} |")
    lines += ['', 'Теги: ' + ', '.join(f'`{k}` {v}' for k, v in TAG_RU.items()) + '.', '']
    for g in GENRES:
        items = sorted((c, e) for c, e in cat.items() if e['genre'] == g)
        if not items: continue
        lines += [f'## {g} — {GENRES[g]}', '', '| Код | Сек | Описание | Исходник |', '|---|---|---|---|']
        for c, e in items:
            d = e['dur']
            src = e['source'] + (f" — **дубль `{e['dup_of']}`**" if e.get('dup_of') else '') + (' ⚠ лицензия' if e['license'] not in ('free', 'user') else '')
            lines.append(f"| `{c}` | {d:.2f} | {describe(c, e)} | {src} |")
        lines.append('')
    open(os.path.join(ROOT, 'CATALOG.md'), 'w').write('\n'.join(lines))


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['help']
    if cmd == 'scan':
        scan('--dry' in a, *(a[a.index('--from'):][1:2] if '--from' in a else []),
             extra_tags=tuple(a[a.index('--tag')+1].split(',')) if '--tag' in a else ())
    elif cmd == 'find':
        n = int(a[a.index('-n')+1]) if '-n' in a else 12
        words = ' '.join(w for i, w in enumerate(a) if w not in ('--play', '-n') and (i == 0 or a[i-1] != '-n'))
        cat = load_catalog(); hits = find(words, n, cat)
        for c in hits: print(f"{c:28} {cat[c]['dur']:5.2f}s  {describe(c, cat[c])}")
        if '--play' in a:
            for c in hits: print('▶', c); play(c)
    elif cmd == 'play': [play(c) for c in a]
    elif cmd == 'show': e = dict(load_catalog()[a[0]]); e.pop('fp', None); print(json.dumps(e, ensure_ascii=False, indent=1))
    elif cmd == 'md': write_md(load_catalog()); print('→ CATALOG.md')
    elif cmd == 'roles':
        cat = load_catalog()
        for role, codes in roles(a[0] if a else None, 8, cat).items():
            print(f'{role:7}', '  '.join(f"{c} ({cat[c]['dur']:.1f}с)" for c in codes) or '—')
    else: print(__doc__)
