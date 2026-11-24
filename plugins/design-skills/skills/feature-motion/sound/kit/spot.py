#!/usr/bin/env python3
"""spot.py — спотинг: скилл сам смотрит превью и решает, как звучит каждое событие и в какой кадр встаёт его атака.

В кино это spotting session: режиссёр и звукорежиссёр проходят картинку и для каждого момента решают, что звучит,
как и зачем. Здесь то же делает агент: замеры кадра дают характер и тайминги, лист кадров агент смотрит сам и
дописывает смысл (intent.json). Пользователь потом вносит только микро-правки.

    python3 spot.py keys   video.mp4 cues.json [--bounces]                      → метки из самого видео (ролик не из кита); --bounces — и подпрыгивания
    python3 spot.py read   out/preview.mp4 out/preview.cues.json spot          → spot/spot.json, spot/sheet_N.png
    python3 spot.py plan   spot/spot.json sfx spot/plan.json [--intent intent.json] [--config sound_config.json] [--keep-times]
    python3 spot.py render spot/plan.json spot/mix.wav [--video out/preview.mp4] [--music track.wav] [--lufs -14]
    python3 spot.py sheet  spot/plan.json                                       → лист решений: что, где, почему
    python3 spot.py ref    reference.mp4 [ref_dir]                              → разбор готового ролика со звуком: чему учиться

Что замеряется у каждого события (окно −0,35…+0,9 с вокруг метки; точность — кадр превью, для финальной
сверки таймингов превью рендерить с --fps 60):
  где    — область наибольшего изменения кадра: центр (панорама), размер (вес и регистр);
  когда  — начало движения, пик скорости, остановка (последний кадр, где объект ещё сдвинулся), дотяжка;
  как    — остановка резкая (скорость до самого конца) или доводкой; отскоки после остановки;
  каким  — яркость, теплота, насыщенность области и кадра;
  вокруг — паузы до соседних событий, плотность событий, движение всего кадра (камера, склейка).

Характер ролика (vibe) — из средних по всем событиям: светлый или тёмный, тёплый или холодный, быстрый или
медленный, резкие остановки или доводки, пружинистость. Из него — палитра звука: наклон тембра, теплота, воздух,
атака, размер пространства. Жанр задаёт рамку, замеры уточняют её внутри.

Повторы: один и тот же звук дважды одинаково не звучит. Повторы одного звука собираются в серии (пауза между
соседними ≤ 2,5 с), у серии режим — см. recipe(): neutral (живые дубли), build (нарастание), fall (убывание),
answer (вопрос и ответ), settle (затухание), accent (два тихих — третий главный). Повтор через долгую паузу
получает другой дубль. Проверка в plan(): у одного файла не бывает двух клипов с одинаковой обработкой.
"""
import json, os, re, subprocess, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import find_peaks

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)

W, H = 256, 144                      # кадры для листов; замеры — на вдвое меньших (128×72)
PRE, POST = 0.35, 0.9                # окно замера вокруг метки, с
REGION = (-0.05, 0.4)                # где искать область движения относительно метки, с
SERIES_GAP = 2.5                     # повторы ближе — одна серия
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)

CLASSES = [  # класс события по имени метки; порядок важен — первый подошедший
    ('rise',   r'rise|riser|swell|build|uplift|suck'),
    ('pass',   r'whoosh|swoosh|swish|swipe|whip|fly|pass|air'),
    ('impact', r'hit|slam|land|thud|boom|bonk|impact|lock|close|bolt|mag|drop|stomp|punch|shut'),
    ('press',  r'tap|click|type|key|toggle|press|button|tick|switch'),
    ('appear', r'pop|bloop|ding|chime|success|coin|sparkle|bubble|bell|notif|tink|casing'),
]
SYNC = {'press': 'onset', 'appear': 'onset', 'other': 'onset',   # атака — в первый кадр изменения (метка кита)
        'impact': 'stop',                                         # атака — в кадр приземления
        'pass': 'peak',                                           # пик свиша — в пик скорости
        'rise': 'stop'}                                           # райзер заканчивается, когда движение встало
ROLE_OF = {'press': 'ui', 'appear': 'ui', 'other': 'ui', 'impact': 'hero', 'pass': 'fx', 'rise': 'fx'}
TRACK_SEND = {'ui': {'ui': 0.0}, 'hero': {'hero': 0.0}, 'fx': {'hero': -3.0}}
AUTO_MODE = [('build', r'coin|add|plus|collect|level|step|success|count|score|star'),
             ('fall', r'minus|remove|delete|off|down|lose|empty'),
             ('neutral', r'.')]
TARGET = {'press': -12.0, 'appear': -11.0, 'impact': -9.0, 'pass': -16.0, 'rise': -14.0, 'other': -10.0}
TARGET_HERO, TARGET_TICK, TICK = -7.0, -22.0, r'^(type|key|tick)(?![a-z])'   # пик клипа до мастера, дБФС; набор текста — тихо (имя начинается с type/key/tick: «stick» — не набор)
BED_RMS = -27.0                                                   # подложка при полном движении, дБFS RMS (эталон: −26…−28)
DEFAULT_BUSES = {'ui': ['small_room', -16, {}], 'hero': ['hall_80s', -12, {}]}
MODES_RU = {'lead': 'главное первое', 'neutral': 'живые дубли', 'build': 'нарастание', 'fall': 'убывание', 'answer': 'вопрос и ответ',
            'settle': 'затухание', 'accent': 'акцент в конце', 'single': 'одиночный'}


def cls_of(name):
    for c, rx in CLASSES:
        if re.search(rx, name, re.I): return c
    return 'other'


# ── чтение видео ─────────────────────────────────────────────────────────────
_CONTENT = None   # кадр без полей (вертикальное или квадратное видео в листе 16:9) в сетке замеров 128×72


def _probe(video):
    global _CONTENT
    d = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                            'stream=r_frame_rate,width,height:format=duration', '-of', 'json', video]))
    st = d['streams'][0]; n, k = map(int, st['r_frame_rate'].split('/'))
    sc = min(W/st['width'], H/st['height']); cw, ch = st['width']*sc/2, st['height']*sc/2
    _CONTENT = (int(round((W/2 - cw)/2)), int(round((H/2 - ch)/2)), int(round((W/2 + cw)/2)), int(round((H/2 + ch)/2)))
    return n/k, float(d['format']['duration'])


def _frames(video):
    vf = f'scale={W}:{H}:flags=area:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2'   # пропорции кадра сохраняются
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', video, '-vf', vf, '-pix_fmt', 'rgb24',
                          '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    size = W*H*3
    try:
        while True:
            buf = p.stdout.read(size)
            if len(buf) < size: break
            yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    finally:
        p.stdout.close(); p.wait()


def _scan(video, cues, fps):
    """Один проход по видео: разности кадров и уменьшенные кадры в окнах меток, кадры для листов."""
    need, thumbs = set(), {}
    for c in cues:
        need.update(range(max(0, int(np.floor((c['at'] - PRE)*fps))), int(np.ceil((c['at'] + POST)*fps)) + 1))
        for t in (c['at'] - 0.2, c['at'], c['at'] + 0.3): thumbs[max(0, int(round(t*fps)))] = None
    diffs, small, prev, n, gm, gl = {}, {}, None, 0, [], []
    for k, f in enumerate(_frames(video)):
        s = f.reshape(H//2, 2, W//2, 2, 3).mean((1, 3), dtype=np.float32)
        g = s @ LW
        d_ = np.abs(g - prev) if prev is not None else np.zeros_like(g)
        c_ = d_[_CONTENT[1]:_CONTENT[3], _CONTENT[0]:_CONTENT[2]] if _CONTENT else d_
        gm.append(float(c_.mean())); gl.append(float(np.percentile(c_, 99)))   # движение всего кадра и самое сильное местное
        if k in need:
            diffs[k] = (np.abs(g - prev) if prev is not None else np.zeros_like(g)).astype(np.float16)
            small[k] = s.astype(np.uint8)
        if k in thumbs: thumbs[k] = f.copy()
        prev, n = g, k + 1
    return diffs, small, thumbs, n, gm, gl


def _look(rgb, box=None):
    s = rgb.astype(np.float32)/255; box = box or _CONTENT
    if box: s = s[box[1]:box[3], box[0]:box[2]]
    mx, mn = s.max(-1), s.min(-1)
    sat = np.where(mx > 0.05, (mx - mn)/np.maximum(mx, 1e-6), 0.0)
    return dict(luma=round(float((s @ LW).mean()), 3), warmth=round(float((s[..., 0] - s[..., 2]).mean()), 3),
                sat=round(float(sat.mean()), 3))


def _win(at, fps, diffs):
    return [k for k in range(int(np.floor((at - PRE)*fps)), int(np.ceil((at + POST)*fps)) + 1) if k in diffs]


def _curve_look(at, fps, diffs, small, reg, t_look):
    """Движение кадра внутри области reg (доли кадра) по кадрам окна и цвет области в момент t_look."""
    win = _win(at, fps, diffs)
    if not win: return None, None
    h, w = next(iter(diffs.values())).shape
    X0, Y0 = max(0, int(reg[0]*w) - 2), max(0, int(reg[1]*h) - 2)
    X1, Y1 = min(w, max(X0 + 1, int(np.ceil(reg[2]*w)) + 2)), min(h, max(Y0 + 1, int(np.ceil(reg[3]*h)) + 2))
    e = [round(float(diffs[k][Y0:Y1, X0:X1].astype(np.float32).mean()), 2) for k in win]
    kl = min(win, key=lambda k: abs(k - t_look*fps)); box = (X0, Y0, X1, Y1)
    return dict(k0=int(win[0]), e=e), dict(region=_look(small[kl], box), frame=_look(small[kl]))


def _from_kit(c, fps, diffs, small):
    """Событие, у которого сцена сама записала движение (motion.js → cues.json): тайминги точные, из кривой анимации."""
    m = c['motion']; b1 = m.get('box1') or m.get('box0'); b0 = m.get('box0') or b1
    if not b1: return None
    cl = lambda b: [float(np.clip(v, 0, 1)) for v in b]
    e0, e1 = cl(b0), cl(b1)
    reg = [min(e0[0], e1[0]), min(e0[1], e1[1]), max(e0[2], e1[2]), max(e0[3], e1[3])]
    area = max(0.0, (e1[2] - e1[0])*(e1[3] - e1[1])); area0 = max(0.0, (e0[2] - e0[0])*(e0[3] - e0[1]))
    dx = ((e1[0] + e1[2]) - (e0[0] + e0[2]))/2*16/9; dy = ((e1[1] + e1[3]) - (e0[1] + e0[3]))/2
    travel = float(np.hypot(dx, dy) + abs(np.sqrt(area) - np.sqrt(area0)))
    curve, look = _curve_look(c['at'], fps, diffs, small, reg, m['arrive'])
    hard = float(m['hard'])
    return dict(source='kit', conf=1.0, target=m['target'], ease=m['ease'], how=m['how'],
                energy=round(max(travel/max(m['dur'], 0.05), 1e-3), 4), region=[round(v, 3) for v in reg],
                cx=round((e1[0] + e1[2])/2, 3), cy=round((e1[1] + e1[3])/2, 3), area=round(area, 4),
                spread=round((reg[2] - reg[0])*(reg[3] - reg[1]), 3),
                camera=area > 0.45 or m['target'] in ('#cam', '#stage', '#world'),
                onset=m['start'] if m['how'] == 'start' else c['at'], peak=m['peak'], stop=m['arrive'], settle=m['end'],
                stop_hard=round(hard, 2), stop_kind='hard' if hard > 0.4 else 'soft' if hard < 0.2 else 'medium',
                bounces=int(m['cross']) if m['over'] > 0.01 else 0, look=look, curve=curve)


def _measure(at, fps, diffs, small):
    """Замер одного события по кадрам (ролик не из кита или метка без анимации DOM). conf 0 — движения не видно."""
    win = _win(at, fps, diffs)
    ra = [k for k in win if at + REGION[0] <= k/fps <= at + REGION[1]]
    if not ra: return dict(conf=0.0)
    A = ndi.gaussian_filter(sum(diffs[k].astype(np.float32) for k in ra), 1.2); mx = float(A.max())
    if mx < 1.0: return dict(conf=0.0)
    lab, nl = ndi.label(A >= 0.35*mx)
    j = int(np.argmax(ndi.sum(A, lab, index=range(1, nl + 1)))) + 1
    ys, xs = np.where(lab == j); h, w = A.shape
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    spread = float((A >= 0.15*mx).mean())
    X0, X1, Y0, Y1 = max(0, x0 - 2), min(w, x1 + 2), max(0, y0 - 2), min(h, y1 + 2)
    kk = np.array(win); e = np.array([diffs[k][Y0:Y1, X0:X1].astype(np.float32).mean() for k in win])
    base = float(np.percentile(e, 10))
    sel = np.where((kk/fps >= at - 0.1) & (kk/fps <= at + 0.6))[0]
    if not len(sel): return dict(conf=0.0)
    p = int(sel[np.argmax(e[sel])]); amp = float(e[p] - base)
    if amp < 0.8: return dict(conf=0.0)
    thr = base + 0.15*amp
    a = p
    while a > 0 and e[a - 1] > thr: a -= 1
    b = p
    while b + 1 < len(e) and e[b + 1] > thr: b += 1
    pk, _ = find_peaks(e[b + 1:], height=base + 0.25*amp, distance=2)
    settle = b
    if len(pk):
        settle = b + 1 + int(pk[-1])
        while settle + 1 < len(e) and e[settle + 1] > thr: settle += 1
    hard = float((e[b] - base)/amp)
    kc = int(kk[b]); box = (x0, y0, x1, y1)
    return dict(source='frames', conf=round(amp/(float(e[p]) + 1e-6), 2), energy=round(amp, 2),
                region=[round(x0/w, 3), round(y0/h, 3), round(x1/w, 3), round(y1/h, 3)],
                cx=round((x0 + x1)/2/w, 3), cy=round((y0 + y1)/2/h, 3), area=round((x1 - x0)*(y1 - y0)/(w*h), 4),
                spread=round(spread, 3), camera=spread > 0.5,
                onset=round(kk[a]/fps, 3), peak=round(kk[p]/fps, 3), stop=round(kk[b]/fps, 3), settle=round(kk[settle]/fps, 3),
                stop_hard=round(hard, 2), stop_kind='hard' if hard > 0.4 else 'soft' if hard < 0.2 else 'medium',
                bounces=int(len(pk)), look=dict(region=_look(small[kc], box), frame=_look(small[kc])),
                curve=dict(k0=int(kk[0]), e=[round(float(v), 2) for v in e]))


def vibe(cues, dur):
    """Характер ролика по замерам и палитра звука из него."""
    m = [c for c in cues if c.get('conf', 0) > 0]
    if not m: return dict(words=['замеров нет'], palette=dict(tilt=0.0, air=0.0, sat=0.0, attack=0.0, space=1.0))
    L = float(np.mean([c['look']['frame']['luma'] for c in m])); Wm = float(np.mean([c['look']['frame']['warmth'] for c in m]))
    Sm = float(np.mean([c['look']['frame']['sat'] for c in m]))
    times = sorted({round(c['at'], 2) for c in cues}); ev = [t for i, t in enumerate(times) if i == 0 or t - times[i-1] > 0.05]
    span = max(1.0, ev[-1] - ev[0] + 1.0) if ev else max(1.0, dur); pace = len(ev)/span
    obj = [c for c in m if not c['camera']] or m
    hard = float(np.mean([c['stop_kind'] == 'hard' for c in obj])); soft = float(np.mean([c['stop_kind'] == 'soft' for c in obj]))
    bouncy = float(np.mean([c['bounces'] > 0 for c in obj]))
    move = float(np.median([max(c['settle'] - c['onset'], 1/30) for c in obj]))      # типичная длина движения, с
    Lel = float(np.mean([c['look']['region']['luma'] for c in obj if c.get('look')] or [L]))
    words = ['тёмный' if L < 0.3 else 'светлый' if L > 0.6 else 'средний по яркости',
             'тёплый' if Wm > 0.05 else 'холодный' if Wm < -0.03 else 'нейтральный по цвету',
             'приглушённый' if Sm < 0.15 else 'насыщенный' if Sm > 0.4 else 'умеренно цветной',
             'медленный' if pace < 0.7 else 'быстрый' if pace > 1.4 else 'средний темп',
             'резкие остановки' if hard > 0.4 else 'плавные доводки' if soft > 0.8 else 'остановки смешанные',
             'короткие щелчковые движения' if move < 0.25 else 'длинные плавные движения' if move > 0.6 else 'движения средней длины']
    if bouncy > 0.3: words.append('пружинистый')
    pal = dict(tilt=round(float(np.clip(4*(L - 0.45), -1.5, 1.5)), 2),          # светлая картинка — чуть ярче звук
               sat=1.5 if Wm > 0.05 else 0.0,                                     # тёплая — ламповое тепло
               air=1.0 if Wm < -0.03 else 0.0,                                    # холодная — воздух и стекло
               attack=1.5 if (hard > 0.4 or move < 0.25) else -1.5 if (soft > 0.8 and move > 0.6) else 0.0,   # резкость движения — резкость атак
               space=round(float(np.clip(1 + 0.4*(0.45 - L), 0.85, 1.2)*(0.9 if pace > 1.4 else 1.1 if pace < 0.7 else 1.0)), 2))
    return dict(luma=round(L, 3), luma_el=round(Lel, 3), move=round(move, 3), warmth=round(Wm, 3), sat=round(Sm, 3), pace=round(pace, 2), hard=round(hard, 2),
                soft=round(soft, 2), bouncy=round(bouncy, 2), words=words, palette=pal)


def read(video, cues_path, out_dir, per_page=10):
    os.makedirs(out_dir, exist_ok=True)
    raw = json.load(open(cues_path)); cues = sorted(({**c, 'i': i} for i, c in enumerate(raw)), key=lambda c: c['at'])
    fps, dur = _probe(video)
    diffs, small, thumbs, nf, gm, gl = _scan(video, cues, fps)
    times = [c['at'] for c in cues]
    for c in cues:
        c.update((c.get('motion') and _from_kit(c, fps, diffs, small)) or _measure(c['at'], fps, diffs, small))
        c['cls'] = cls_of(c['name'])
        others = [t for t in times if abs(t - c['at']) > 0.03]
        c['gap_prev'] = round(min([c['at'] - t for t in others if t < c['at']] or [99.0]), 3)
        c['gap_next'] = round(min([t - c['at'] for t in others if t > c['at']] or [99.0]), 3)
        c['density'] = sum(abs(t - c['at']) <= 0.5 for t in times)
    series = _series(cues, [])                                 # серии по умолчанию — для подписей листов
    spot = dict(video=os.path.abspath(video), cues_file=os.path.abspath(cues_path), fps=fps, dur=round(dur, 3),
                vibe=vibe(cues, dur), series=series, cues=cues, motion_curve=[round(v, 3) for v in gm],
                motion_local=[round(v, 2) for v in gl])
    json.dump(spot, open(os.path.join(out_dir, 'spot.json'), 'w'), ensure_ascii=False, indent=1)
    pages = _sheets(cues, thumbs, fps, out_dir, per_page)
    return spot, pages


# ── листы кадров: агент смотрит их и дописывает смысл ────────────────────────
def _rect(img, box, col):
    x0, y0, x1, y1 = [int(round(v)) for v in box]; x1 = min(x1, img.shape[1] - 1); y1 = min(y1, img.shape[0] - 1)
    img[y0, x0:x1 + 1] = col; img[y1, x0:x1 + 1] = col; img[y0:y1 + 1, x0] = col; img[y0:y1 + 1, x1] = col


def _curve_panel(c, fps):
    img = np.full((H, W, 3), 18, np.uint8)
    if not c.get('curve'): return img
    e = np.array(c['curve']['e']); k0 = c['curve']['k0']; n = len(e)
    if n < 2: return img
    xs = np.linspace(4, W - 5, n); top = max(e.max(), 1e-6); ys = H - 8 - (e/top)*(H - 24)
    def vline(t, col):
        x = int(round(4 + (t*fps - k0)/(n - 1)*(W - 9)))
        if 0 <= x < W: img[6:H - 4, x] = col
    vline(c['at'], (255, 255, 255)); vline(c['onset'], (80, 220, 120)); vline(c['peak'], (240, 200, 60)); vline(c['stop'], (240, 80, 80))
    for i in range(n - 1):
        x0, x1 = int(xs[i]), int(xs[i + 1]); y0, y1 = ys[i], ys[i + 1]
        for x in range(x0, x1 + 1):
            y = y0 + (y1 - y0)*(x - x0)/max(1, x1 - x0); lo, hi = sorted((int(y), int(y0 if x == x0 else y)))
            img[max(0, lo - 1):min(H, hi + 2), x] = (90, 200, 255)
    return img


def _sheets(cues, thumbs, fps, out_dir, per_page):
    import tempfile
    pages, RH = [], H + 22
    for p0 in range(0, len(cues), per_page):
        part = cues[p0:p0 + per_page]; img = np.full((RH*len(part), W*4, 3), 10, np.uint8); texts = []
        for r, c in enumerate(part):
            y = r*RH + 22
            for j, t in enumerate((c['at'] - 0.2, c['at'], c['at'] + 0.3)):
                f = thumbs.get(max(0, int(round(t*fps))))
                if f is None: continue
                f = f.copy()
                if j == 1 and c.get('region'):
                    x0, y0, x1, y1 = c['region']; _rect(f, (x0*W, y0*H, x1*W - 1, y1*H - 1), (255, 220, 0))
                img[y:y + H, j*W:(j + 1)*W] = f
            img[y:y + H, 3*W:4*W] = _curve_panel(c, fps)
            src = f"{c.get('target', '')} {c.get('ease', '')}" if c.get('source') == 'kit' else 'frames'
            m = (f"{src}  start {c['onset']:.2f}  stop {c['stop']:.2f} {c['stop_kind']}  size {c['area']*100:.2f}"
                 f"{'  camera' if c.get('camera') else ''}{'  bounce' if c.get('bounces') else ''}") if c.get('conf') else 'no motion'
            sr = c.get('series') or {}
            ser = f"  {sr['mode']} {sr['k'] + 1}/{sr['n']}" if sr.get('n', 1) > 1 else ''
            texts.append((r*RH + 3, f"#{c['i']}  {c['name']}  {c['at']:.2f}s  [{c['cls']}]{ser}   {m}"))
        with tempfile.NamedTemporaryFile(suffix='.rgb', delete=False) as tf: tf.write(img.tobytes()); rawp = tf.name
        from see import font_opt
        dt = ','.join(f"drawtext=text='{t.replace(chr(39), '').replace(':', chr(92) + ':').replace('%', '')}'"
                      f":x=6:y={y}:fontsize=15:fontcolor=white{font_opt()}" for y, t in texts)
        out = os.path.join(out_dir, f'sheet_{p0//per_page + 1}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W*4}x{img.shape[0]}',
                        '-i', rawp, '-vf', dt, '-frames:v', '1', out], check=True)
        os.remove(rawp); pages.append(out)
    return pages


# ── серии повторов ───────────────────────────────────────────────────────────
TAKES = [(0.0, 0.0, 0.0, 0.0), (0.5, -1.0, -0.6, -1.0), (-0.4, -0.4, 0.5, 1.0), (0.8, -1.6, -0.3, -0.5),
         (-0.7, -0.7, 0.8, 1.5), (0.3, -0.2, -0.8, -1.5), (-0.2, -1.3, 0.3, 0.5), (0.6, -0.5, -0.4, -1.0)]
# дубли (полутоны, дБ, наклон дБ, атака дБ): соседние заметно разные, но остаются одним «инструментом»


def _steps(k, n, rng, default):
    """Высота k-го шага: мажорная пентатоника вверх (0, 2, 4, 7, 9, 12) или ровные шаги до rng полутонов."""
    pent = [0, 2, 4, 7, 9, 12]
    top = rng if rng is not None else (pent[n - 1] if n <= len(pent) else default)
    if n <= 1 or top == 0: return 0.0
    base = pent[:n] if n <= len(pent) else list(np.linspace(0, 12, n))
    return round(base[k]*top/base[-1], 2)


def recipe(mode, k, n, rng=None):
    """Поправки k-го звука серии из n. → st (полутоны, вариспид), gain, tilt, sat, attack, tail (дБ транзиента), send (дБ).
    rng — размах высоты серии в полутонах (механике и шорохам — 2–3, интерфейсным сигналам — по умолчанию)."""
    r = dict(st=0.0, gain=0.0, tilt=0.0, sat=0.0, attack=0.0, tail=0.0, send=0.0)
    if mode == 'build':                                    # счётчик, добавление, шаги: каждый выше, ярче, плотнее, глубже
        r['st'] = _steps(k, n, rng, 7)
        r.update(gain=min(0.8*k, 3.0), tilt=min(0.7*k, 3.0), sat=min(0.8*k, 3.0), send=min(1.0*k, 4.0))
        if n > 1 and k == n - 1: r['send'] += 2.0; r['tail'] = 2.0         # последний разрешает серию — длиннее хвост
    elif mode == 'fall':                                   # минус, удаление, разряд: ниже, темнее, суше, короче
        r['st'] = -_steps(k, n, rng, 7)
        r.update(gain=-min(0.8*k, 4.0), tilt=-min(0.9*k, 3.5), send=-min(1.0*k, 5.0), tail=-min(1.5*k, 6.0))
    elif mode == 'answer':                                 # вкл/выкл, открыть/закрыть: ответ ниже на тон и мягче
        if k % 2: r.update(st=-2.0, tilt=-1.2, attack=-1.0, tail=-1.0, send=-1.5)
    elif mode == 'settle':                                 # отскоки, дрожь: каждый тише, мягче, суше
        r.update(gain=-min(3.5*k, 14.0), st=0.4*k, tilt=-min(0.8*k, 3.0), attack=-min(1.5*k, 5.0),
                 tail=-min(2.0*k, 8.0), send=-min(1.5*k, 6.0))
    elif mode == 'lead':                                   # первое — главное и богатое, дальше легче, но с развитием
        if k == 0: r.update(gain=2.0, sat=2.0, send=4.0, attack=1.0, tail=2.0)
        else: r.update(gain=-3.0, send=-1.0, st=round(min(0.7*k, rng if rng is not None else 3.0), 2))
    elif mode == 'accent':                                 # «бум-бум-БУМ»: последний — с весом и пространством
        if k < n - 1: r.update(gain=-3.0, send=-2.0)
        else: r.update(gain=1.0, sat=3.0, send=3.0, attack=2.0, tail=2.0)
    return r


def _auto_mode(name, n):
    if n == 1: return 'single'
    return next(m for m, rx in AUTO_MODE if re.search(rx, name, re.I))


def _series(cues, explicit):
    """Серии: заданные в intent.json, остальные — повторы одного звука с паузой ≤ SERIES_GAP."""
    by_i = {c['i']: c for c in cues}; out = []; taken = set()
    for s in explicit:
        mem = sorted((by_i[i] for i in s['cues'] if i in by_i), key=lambda c: c['at'])
        out.append(dict(name=s.get('name', mem[0]['name'] if mem else '?'), mode=s['mode'], cues=[c['i'] for c in mem],
                        range=s.get('range'), given=True))
        taken.update(c['i'] for c in mem)
    for name in sorted({c['name'] for c in cues}):
        run = []
        for c in sorted((c for c in cues if c['name'] == name and c['i'] not in taken), key=lambda c: c['at']):
            if run and c['at'] - run[-1]['at'] > SERIES_GAP:
                out.append(dict(name=name, mode=_auto_mode(name, len(run)), cues=[x['i'] for x in run], given=False)); run = []
            run.append(c)
        if run: out.append(dict(name=name, mode=_auto_mode(name, len(run)), cues=[x['i'] for x in run], given=False))
    for sid, s in enumerate(out):
        for k, i in enumerate(s['cues']):
            by_i[i]['series'] = dict(id=sid, k=k, n=len(s['cues']), mode=s['mode'], range=s.get('range'))
    return out


# ── план: решения по каждому событию ─────────────────────────────────────────
def _num(v, nd=2):
    return f"{v:.{nd}f}".replace('.', ',')


def _fmt(v, unit):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.1f}".replace('.', ',') + unit


def plan(spot, sfx_dir, intent=None, config=None, keep_times=False):
    it = intent or {}; cues = [dict(c) for c in spot['cues']]; fps = spot['fps']
    for k, a in enumerate(it.get('add', [])):                       # события, которые детектор пропустил, — агент видит их на листах
        cues.append(dict(i=1000 + k, name=a['name'], at=float(a['at']), gain=a.get('gain', 0.6), conf=0.0, cls=cls_of(a['name']),
                         gap_prev=99.0, gap_next=99.0, density=1, series=None))
    ts = sorted(c['at'] for c in cues)
    for c in cues:
        if c['i'] >= 1000:
            o_ = [t for t in ts if abs(t - c['at']) > 0.03]
            c['gap_prev'] = round(min([c['at'] - t for t in o_ if t < c['at']] or [99.0]), 3)
            c['gap_next'] = round(min([t - c['at'] for t in o_ if t > c['at']] or [99.0]), 3)
            c['density'] = sum(abs(t - c['at']) <= 0.5 for t in ts)
    genre, style = style_of(it.get('genre') or (config or {}).get('genre') or 'custom', spot['vibe'])
    pal = dict(spot['vibe']['palette']); pal.update(it.get('palette', {}))
    names = it.get('names', {}); per = {int(k): v for k, v in it.get('cues', {}).items()}
    for k, a in enumerate(it.get('add', [])):                       # у добавленного события — те же поля, что у обычного
        per.setdefault(1000 + k, {}).update({x: y for x, y in a.items() if x not in ('name', 'at', 'gain')})
    for c in cues:
        if c.get('key') == 'settle' and c.get('area', 0) > 0.12: c['name'], c['cls'] = 'hit', 'impact'   # крупное приземление — удар
        if c.get('key') == 'start' and c.get('conf', 0) > 0 and c.get('area', 1) < 0.01: c['auto_quiet'] = True
        o = {**names.get(c['name'], {}), **per.get(c['i'], {})}
        c['cls'] = o.get('cls', c['cls']); c['role'] = o.get('role', ROLE_OF[c['cls']]); c['sync'] = o.get('sync', SYNC[c['cls']])
        c['glide_set'] = o.get('glide'); c['silent'] = o.get('silent', c.get('auto_quiet', False)); c['weight'] = o.get('weight', 0); c['distance'] = o.get('distance', 'mid')
        c['detune'] = o.get('detune', True)                    # false — тональный звук: дубли меняют громкость и тембр, но не высоту
        if o.get('detached'): c['conf'] = 0.0                  # звук не про DOM-элемент (3D, фон, общий акцент) — замеры не применять
        c['src'] = o.get('src') or (names.get(c['name'], {}).get('src')) or os.path.join(sfx_dir, c['name'] + '.wav')
    series = _series(cues, it.get('series', []))
    live = [c for c in cues if not c['silent']]
    med = {}
    for name in {c['name'] for c in live}:
        ms = [c for c in live if c['name'] == name and c.get('conf', 0) > 0 and not c.get('camera')]
        med[name] = (float(np.median([c['area'] for c in ms])) if len(ms) > 1 else None,
                     float(np.median([c['energy'] for c in ms])) if len(ms) > 1 else None)
    L = spot['vibe'].get('luma_el', spot['vibe'].get('luma', 0.45))
    cfg = config or {}; buses = {k: list(v) for k, v in (cfg.get('buses') or DEFAULT_BUSES).items()}
    for k, v in buses.items():
        opts = dict(v[2]) if len(v) > 2 else {}; opts['decay_scale'] = round(opts.get('decay_scale', 1.0)*pal['space']*style['decay'], 3)
        buses[k] = [v[0], v[1] + style['wet'], opts]
    occ, clips, warn = {}, [], []
    for c in sorted(live, key=lambda c: c['at']):
        if not os.path.exists(c['src']) and not str(c['src']).startswith(('lib:', 'recipe:', 'synth:', 'resynth:', 'soft:')) and not _in_library(c['src']):
            warn.append(f"#{c['i']} {c['name']}: нет файла {c['src']}"); continue
        why = []; g = occ.get(c['src'], 0); occ[c['src']] = g + 1
        base = _target(c) - _peak_db(c['src']) + float(np.clip(0.5*_db(c.get('gain', 0.6)/0.6), -4, 3)) + _style_level(c, style)
        s = c['series']; r = recipe(s['mode'], s['k'], s['n'], s.get('range'))
        if s['mode'] == 'neutral' or s['mode'] == 'single':
            st, ga, ti, at_ = TAKES[g % len(TAKES)]; extra = 0.07*(g//len(TAKES))
            if not c['detune']: st = extra = 0.0
            r.update(st=r['st'] + st + extra, gain=r['gain'] + ga, tilt=r['tilt'] + ti, attack=r['attack'] + at_)
            if g: why.append(f"{'повтор' if s['mode'] == 'single' else 'дубль'} {g + 1}: {_fmt(st + extra, ' пт')}, {_fmt(ga, ' дБ')}, тембр {_fmt(ti, ' дБ')}")
        else:
            st, ga, ti, at_ = (0.4*v for v in TAKES[g % len(TAKES)])
            if not c['detune']: st = 0.0
            r.update(st=r['st'] + st, gain=r['gain'] + ga, tilt=r['tilt'] + ti, attack=r['attack'] + at_)
            why.append(f"серия «{MODES_RU[s['mode']]}» {s['k'] + 1}/{s['n']}: {_fmt(r['st'], ' пт')}, громкость {_fmt(r['gain'], ' дБ')}, "
                       f"тембр {_fmt(r['tilt'], ' дБ')}" + (f", сатурация {_fmt(r['sat'], ' дБ')}" if r['sat'] else '')
                       + (f", пространство {_fmt(r['send'], ' дБ')}" if r['send'] else ''))
        meas = c.get('conf', 0) >= 0.5 and not c.get('camera')
        ma, me = med[c['name']]
        if meas and ma and c['cls'] in ('appear', 'impact', 'press'):     # крупнее — ниже: вдвое больше по стороне — на 2 пт
            k_ = 1.0 if c['cls'] == 'press' else 2.0                       # (нажатия — на 1 пт: одно семейство звуков)
            v = float(np.clip(-k_*0.5*np.log2(c['area']/ma), -k_, k_))
            if abs(v) >= 0.3: r['st'] += v; why.append(f"{'крупнее' if v < 0 else 'мельче'} других таких же в {_num(np.sqrt(max(c['area'], ma)/min(c['area'], ma)), 1)} раза по стороне: {_fmt(v, ' пт')}")
        if meas and me and c['cls'] != 'press' and c.get('source') == 'frames':   # сила видимого изменения кадра
            v = float(np.clip(3*np.log2(c['energy']/me), -2, 2))
            if abs(v) >= 0.5: r['gain'] += v; why.append(f"движение {'сильнее' if v > 0 else 'слабее'}: {_fmt(v, ' дБ')}")
        if meas and c['cls'] in ('appear', 'impact', 'press'):
            if c['stop_kind'] == 'hard': r['attack'] += 1.5; why.append('резкая остановка: атака +1,5 дБ')
            elif c['stop_kind'] == 'soft' and c['cls'] != 'press': r['attack'] -= 1.0; why.append('мягкая доводка: атака −1 дБ')
        if meas and c.get('look'):
            v = float(np.clip((c['look']['region']['luma'] - L)*3, -0.6, 0.6))
            if abs(v) >= 0.3: r['tilt'] += v; why.append(f"{'светлее' if v > 0 else 'темнее'} других элементов ролика: тембр {_fmt(v, ' дБ')}")
        if c['cls'] == 'appear' and style['appear_send']:
            r['send'] += style['appear_send']; why.append(f"появление звучит в пространстве: +{style['appear_send']} дБ")
        if c['role'] == 'ui':
            if c['gap_next'] < 0.25: r['send'] -= 3; why.append(f"до следующего {_num(c['gap_next'])} с: суше на 3 дБ")
            elif c['gap_next'] > 1.2: r['send'] += 2; why.append('после — пауза: пространство +2 дБ')
            if c['density'] >= 4: r['gain'] -= 1.5; why.append(f"плотно, событий за секунду: {c['density']}: −1,5 дБ")
        if c['distance'] == 'near': r['send'] -= 3; r['tilt'] -= 0.5; why.append('крупный план: суше, теплее')
        elif c['distance'] == 'far': r['send'] += 3; r['tilt'] -= 1.0; r['gain'] -= 2; why.append('дальний план: глубже, тише, темнее')
        if c['weight']: r['gain'] += 2*c['weight']; why.append(f"вес {c['weight']:+d}: {_fmt(2*c['weight'], ' дБ')}")
        pan = 0.0 if (not meas or c['role'] == 'hero') else float(np.clip((c['cx'] - 0.5)*0.6, -0.3, 0.3))
        # тайминг
        at, anchor, visual = c['at'], 'hit', None
        if meas: visual = {'onset': c['onset'], 'stop': c['stop'], 'peak': c['peak']}.get(c['sync'])
        sure = c.get('source') == 'kit' and c.get('how') == 'start'     # анимация начинается ровно в метке
        ask = per.get(c['i'], {}).get('retime', names.get(c['name'], {}).get('retime', False))
        if not keep_times and meas:
            if c['cls'] == 'pass' and (sure or ask) and abs(c['peak'] - c['at']) <= 0.6 and c['settle'] - c['onset'] >= 0.15:
                at, anchor = c['peak'], 'peak'; why.append(f"пик звука на пике скорости {_num(at)} с")
            elif c['cls'] == 'rise' and (sure or ask) and 0.2 < c['stop'] - c['at'] <= 4.0:
                at, anchor = c['stop'], 'end'; why.append(f"райзер заканчивается, когда движение встало: {_num(at)} с")
            elif c['sync'] == 'stop' and 0 < c['stop'] - c['at'] <= 0.5:
                if ask: at = c['stop']; why.append(f"атака в кадр приземления {_num(at)} с (метка {_num(c['at'])})")
                elif c['stop'] - c['at'] > 1.0/fps:
                    warn.append(f"#{c['i']} {c['name']}: {c.get('target') or 'движение'} приземляется в {c['stop']:.3f} с — "
                                f"на {round((c['stop'] - c['at'])*1000)} мс позже метки. Если звук про это приземление: "
                                f"intent.json → \"cues\": {{\"{c['i']}\": {{\"retime\": true}}}}")
        track = c['role'] if c['role'] in TRACK_SEND else 'ui'
        clips.append(dict(i=c['i'], name=c['name'], cls=c['cls'], track=track, src=c['src'], at=round(at, 4), cue_at=c['at'],
                          source=c.get('source') if meas else None, target=c.get('target'),
                          anchor=anchor, sync=c['sync'], visual=visual, series=s,
                          gain=round(base + r['gain'], 2), pan=round(pan, 2),
                          st=round(r['st'], 2), tilt=round(r['tilt'], 2), sat=round(r['sat'], 2), attack=round(r['attack'] + pal['attack'], 2),
                          tail=round(r['tail'], 2), send=round(r['send'], 2), glide=_glide(c, style, why), gap_next=c['gap_next'],
                          cut=_cut(c, style, why), band=style['pass_band'] if c['cls'] == 'pass' else None, why=why))
    _unique(clips, warn)
    sess = dict(dur=spot['dur'], fps=round(fps), buses={k: dict(preset=v[0], gain=v[1], opts=v[2]) for k, v in buses.items()}, tracks=[])
    fx = {k: v for k, v in (('tilt', pal['tilt']), ('air', pal['air']), ('sat', pal['sat'])) if v}
    for tname in ('ui', 'hero', 'fx'):
        tc = [cl for cl in clips if cl['track'] == tname]
        if not tc: continue
        sess['tracks'].append(dict(name=tname, send=TRACK_SEND[tname], fx=fx, clips=[_clip_json(cl) for cl in tc]))
    if any(cl['track'] == 'hero' for cl in clips) and any(cl['track'] == 'ui' for cl in clips):
        for t in sess['tracks']:
            if t['name'] == 'ui': t['duck'] = [dict(by='hero', depth=3.0, attack=5.0, release=180.0)]
    layers = _layers(spot, clips, it, pal, warn, style); layers['genre'] = genre
    sess['tracks'] += layers.pop('tracks')
    return dict(vibe=spot['vibe'], palette=pal, intent_vibe=it.get('vibe'), series=series, clips=clips, warnings=warn, session=sess,
                video=spot.get('video'), layers=layers)


def _style_level(c, style):
    key = 'hero' if c['role'] == 'hero' else 'tick' if re.search(TICK, c['name'], re.I) else c['cls']
    return float(style['level'].get(key, 0.0))


def _glide(c, style, why):
    """Глиссандо по направлению движения (игровые и энергичные жанры): появление и рост — вверх, уход, падение и
    приземление — вниз. Направление — из движения элемента в сцене; без него появление — вверх, удар — вниз."""
    if c.get('glide_set') is not None:
        why.append(f"глиссандо {_fmt(float(c['glide_set']), ' пт')} — решено по листу"); return float(c['glide_set'])
    g = float(style.get('glide', 0))
    if not g or c['cls'] not in ('appear', 'impact', 'pass'): return 0.0
    d = -1.0 if c['cls'] == 'impact' else 1.0
    if c.get('key') == 'peak' and c.get('series') and c['cls'] == 'appear': d = -1.0 if c['series']['k'] % 2 else 1.0   # подпрыгивания: вверх-вниз
    mo = c.get('motion') or {}
    b0, b1 = mo.get('box0'), mo.get('box1')
    if b0 and b1:
        dy = (b1[1] + b1[3] - b0[1] - b0[3])/2; a0 = (b0[2] - b0[0])*(b0[3] - b0[1]); a1 = (b1[2] - b1[0])*(b1[3] - b1[1])
        if dy > 0.03 or a1 < 0.6*a0: d = -1.0                        # вниз или уменьшается — нота вниз
        elif dy < -0.03 or a1 > 1.4*a0: d = 1.0
    why.append(f"глиссандо {'вверх' if d > 0 else 'вниз'} на {_num(g*0.5 if c['cls'] == 'impact' else g, 1)} пт — по движению")
    return round(d*(g*0.5 if c['cls'] == 'impact' else g), 2)


def _in_library(code):
    try:
        import library as L
        return os.path.exists(L.path(code))
    except Exception:
        return False


def _cut(c, style, why):
    """Отрывистые жанры: звук не длиннее предела класса — конец с коротким уходом. → (конец от начала файла, уход мс) или None."""
    cap = (style.get('tight') or {}).get(c['cls'])
    if not cap or re.search(r'coin|success|chime|bell|sparkle|ding', c['name'] + str(c.get('src', '')), re.I): return None   # колокольчикам — звенеть
    import mixer as X, sfx as S
    x = X.load(c['src']); on = float(S.onset(x, -35))
    if len(x)/S.SR <= on + cap + 0.02: return None
    why.append(f"коротко: {_num(cap)} с"); return [round(on + cap, 3), int(min(80, cap*1000/3))]


def _target(c):
    if c['role'] == 'hero': return TARGET_HERO
    if re.search(TICK, c['name'], re.I): return TARGET_TICK
    return TARGET[c['cls']]


_PEAKS = {}
def _peak_db(src):
    if src not in _PEAKS:
        import mixer as X, sfx as S
        _PEAKS[src] = float(S.db(S.peak(X.load(src))))
    return _PEAKS[src]


# ── слои ролика: подложка движения, проходы, тональные хвосты ────────────────
def _smooth(v, fps, att, rel):
    out = np.zeros(len(v)); y = 0.0; a, r = np.exp(-1/(att*fps)), np.exp(-1/(rel*fps))
    for i, x in enumerate(v): k = a if x > y else r; y = k*y + (1 - k)*x; out[i] = y
    return out


def move_onsets(curve, fps, still=0.4, gap=4.0, sustain=1.5):
    """Начала больших движений после покоя (≥ still с), которые длятся ≥ sustain с (вспышка — не движение):
    перед ними — вакуум подложки. Не чаще раза в gap с."""
    m = np.convolve(np.asarray(curve, float), np.ones(max(1, int(0.1*fps)))/max(1, int(0.1*fps)), 'same')
    if len(m) < fps: return []
    lo, hi = np.percentile(m, 35), np.percentile(m, 80); out, run, last = [], 0, -1e9
    for k, v in enumerate(m):
        if hi <= lo: break
        if v <= lo: run += 1; continue
        if v >= hi and run >= still*fps and k/fps - last >= gap and m[k:k + int(sustain*fps)].mean() > 0.7*hi:
            out.append(round((k - 1)/fps, 3)); last = k/fps
        if v >= hi: run = 0
    return out


STYLES = {  # звуковой профиль жанра (brief.py GENRES): из чего подложка и как она дышит, уровни ролей, глиссандо, проходы, хвосты
    # bed — источники подложки (первый главный, остальные на −8 дБ); band — полоса подложки; floor — покой, дБ; swell — нарастание в главное;
    # drops — вакуумы по умолчанию: final (перед финальным движением), hero (перед каждым главным), none; music — подложка при музыке:
    # off (музыка и есть подложка), under (−8 дБ под музыкой); glide — глиссандо появлений по направлению движения, пт;
    # passes — auto (на пиках периодичного движения) | off; tails — hero | every | off; level — поправки целей по ролям, дБ;
    # wet — поправка уровня шин пространства, дБ; decay — множитель длины хвостов; appear_send — появления в пространство, дБ;
    # tight — предел длины звука по классам, с (отрывистые жанры: звук не тянется в следующее событие)
    '_dark':            dict(bed=['dark_drone_low_01'], band=(28, 700), harm=True, bed_level=0, floor=-30, swell=30, drops='final', music='under',
                             glide=0, passes='auto', pass_src='cine_whoosh_low_01', pass_band=(120, 1000), tails='hero', level={}, wet=0, decay=1.0, appear_send=2, tight=None),
    'product_calm':     dict(bed=[], band=(150, None), harm=False, bed_level=-8, floor=-30, swell=0,   # почти тишина: без подложки (§6.1)
                             drops='none', music='off', glide=0, passes='off', pass_src='synth:whoosh(dur=1.0, peak=0.55, f_lo=400.0, f_hi=5000.0)', pass_band=(300, None), tails='off',
                             level={'press': -1}, wet=-2, decay=0.9, appear_send=1, tight=None),
    'promo_energetic':  dict(bed=['cine_swell_low_01'], band=(28, 900), harm=True, bed_level=-2, floor=-30, swell=26, drops='hero', music='off',
                             glide=3, passes='auto', pass_src='cine_whoosh_low_01', pass_band=(120, 1500), tails='off',
                             level={'press': 1, 'appear': 1, 'hero': 1}, wet=-3, decay=0.8, appear_send=1, tight=None),
    'cinematic_trailer':dict(bed=['dark_drone_low_01', 'cine_whoosh_sub_05'], band=(28, 700), harm=True, bed_level=1, floor=-32, swell=32,
                             drops='hero', music='under', glide=0, passes='auto', pass_src='cine_whoosh_low_01', pass_band=(100, 1000), tails='hero',
                             level={'hero': 2, 'press': -2, 'appear': -1}, wet=1, decay=1.2, appear_send=2, tight=None),
    'tech_strict':      dict(bed=['synth:room_tone(dur={d}, kind="hum")'], band=(60, 2500), harm=False, bed_level=-8, floor=-34, swell=14,
                             drops='final', music='off', glide=0, passes='off', pass_src='ui_swipe_low_01', pass_band=(150, None), tails='off',
                             level={'tick': -2}, wet=-4, decay=0.8, appear_send=0, tight={'press': 0.25, 'appear': 0.6}),
    'playful_cartoon':  dict(bed=[], band=(150, None), harm=False, bed_level=-10, floor=-30, swell=0, drops='none', music='off',
                             glide=4, passes='auto', pass_src='synth:soft("whoosh")', pass_band=(300, None), tails='off',
                             level={'press': 2, 'appear': 2, 'impact': 1}, wet=-9, decay=0.5, appear_send=0, tight={'press': 0.2, 'appear': 0.4, 'impact': 0.3, 'pass': 0.7, 'other': 0.4}),
    'luxury':           dict(bed=['resynth:spectral_pad("toon_bell_warm_01", "Fmaj7", dur={d})'], band=(200, 8000), harm=False, bed_level=-6,
                             floor=-32, swell=16, drops='final', music='off', glide=0, passes='off', pass_src='synth:whoosh(dur=1.0, peak=0.55, f_lo=400.0, f_hi=5000.0)',
                             pass_band=(300, None), tails='every', level={'press': -2, 'appear': -1}, wet=2, decay=1.2, appear_send=3, tight=None),
    'retro_lofi':       dict(bed=['synth:room_tone(dur={d}, kind="tape")'], band=(30, 12000), harm=False, bed_level=-10, floor=-10, swell=6,
                             drops='none', music='under', glide=0, passes='off', pass_src='synth:whoosh(dur=1.0, peak=0.55, f_lo=400.0, f_hi=5000.0)', pass_band=(200, 8000), tails='off',
                             level={}, wet=-2, decay=1.0, appear_send=1, tight=None),
    'dark_suspense':    dict(bed=['dark_drone_low_01', 'dark_pulse_low_02'], band=(28, 700), harm=True, bed_level=1, floor=-26, swell=30,
                             drops='hero', music='under', glide=0, passes='auto', pass_src='cine_whoosh_low_01', pass_band=(100, 900), tails='hero',
                             level={'press': -2}, wet=1, decay=1.2, appear_send=2, tight=None),
}


def style_of(genre, vibe):
    """Профиль по жанру брифа; без жанра (custom) — по картинке: тёмная — тёмный профиль, светлая — спокойный продуктовый."""
    if genre in STYLES and not genre.startswith('_'): return genre, dict(STYLES[genre])
    return ('custom', dict(STYLES['_dark'] if vibe.get('luma', 0.45) < 0.45 else STYLES['product_calm']))


def pass_runs(local, fps, gap=(0.2, 0.6), n_min=3):
    """Периодичное местное движение (вращение, пролёты): серии из ≥ n_min пиков с ровным шагом gap → [(от, до, n)]."""
    m = np.convolve(np.asarray(local, float), np.ones(3)/3, 'same')
    if len(m) < fps or m.max() <= 0: return []
    pk, _ = find_peaks(m, prominence=0.2*np.percentile(m, 98), distance=max(1, int(gap[0]*fps)))
    out, run = [], [pk[0]] if len(pk) else []
    for p in list(pk[1:]) + [None]:
        if p is not None and gap[0]*fps <= p - run[-1] <= gap[1]*fps: run.append(p); continue
        if len(run) >= n_min:
            d = np.diff(run)
            if d.std() < 0.25*d.mean(): out.append((round(run[0]/fps - 0.05, 2), round(run[-1]/fps + 0.05, 2), len(run)))
        run = [p] if p is not None else []
    return out


def _tile(src, dur, X, S):
    """Клипы подложки: длинный источник — один клип; короткий — повтор с перекрытием 1 с."""
    if '{d}' in src: return [dict(src=src.format(d=round(dur + 0.5, 2)), at=0, anchor='start')]
    L = len(X.load(src))/S.SR
    if L >= dur + 4: return [dict(src=src, at=0, anchor='start', start=3.0, end=3.0 + dur + 0.2)]
    out, t = [], 0.0
    while t < dur:
        out.append(dict(src=src, at=round(t, 3), anchor='start', fade=[1000 if t else 0, 1000])); t += max(1.0, L - 1.0)
    return out


def _layers(spot, clips, it, pal, warn, style):
    """Подложка движения (громкость за движением кадра, нарастание в главное, вакуум перед акцентом, затухание),
    проходы на пиках периодичного движения, тональные хвосты — по профилю жанра. Всё — дорожки сессии в JSON."""
    import mixer as X, sfx as S
    fps, dur = spot['fps'], spot['dur']; curve = np.asarray(spot.get('motion_curve') or [], float)
    tracks, info = [], dict(bed=None, passes=[], tails=[], music=style['music'])
    B = dict(it.get('bed') or {}); srcs = [B['src']] if B.get('src') else list(style['bed'])
    if not B.get('off') and srcs and len(curve):
        cr = 20; T = np.arange(int(dur*cr) + 1)/cr; fl = float(style['floor'])
        m = np.interp(T, np.arange(len(curve))/fps, curve)
        m = _smooth(m, cr, 0.25, 0.7); m = np.clip(m/max(np.percentile(m, 90), 1e-6), 0, 1)
        env = fl - fl*m**0.6                                                 # покой — floor дБ, полное движение — 0
        hero = [cl['at'] for cl in clips if cl['track'] == 'hero' or (cl['series'] or {}).get('mode') == 'lead' and cl['series']['k'] == 0]
        swells = []
        for t0 in sorted(set(B.get('swells', hero if style['swell'] else []))):  # близкие (< 1 с) — одно нарастание
            if not swells or t0 - swells[-1] >= 1.0: swells.append(t0)
        sw = float(style['swell'])
        for t0 in swells:                                                   # нарастание в действие: круче к концу
            k = (T > t0 - 0.8) & (T <= t0); env[k] = np.maximum(env[k], -sw + sw*((T[k] - t0 + 0.8)/0.8)**3)
            k = (T > t0) & (T < t0 + 0.5); env[k] = np.maximum(env[k], -12*(T[k] - t0)/0.5)
        env = np.minimum(env, 0.0)                                           # нарастание — до полного уровня фона, не выше
        auto = B.get('auto_drops', True)
        fin = [(t, 0.35, 0.15) for t in move_onsets(curve, fps) if t > 0.65*dur][-1:] if auto and style['drops'] == 'final' else []
        hd = [(t, 0.06, 0.12) for t in swells] if auto and style['drops'] == 'hero' else []   # «вдох — тишина — удар»
        drops = sorted({(float(t), 0.35, 0.15) for t in B.get('drops', [])} | set(fin) | set(hd))
        for t0, fd, sl in drops:                                            # вакуум: уход fd с, тишина sl с, акцент
            k = (T > t0 - sl - fd) & (T <= t0 - sl); env[k] = env[k] + (-60 - env[k])*((T[k] - t0 + sl + fd)/fd)
            env[(T > t0 - sl) & (T <= t0)] = -60
        env[T < 0.5] = np.minimum(env[T < 0.5], -60 + 60*T[T < 0.5]/0.5)  # вход и затухание в конце
        k = T > dur - 1.5; env[k] = np.minimum(env[k], -60*(T[k] - dur + 1.5)/1.5)
        bc, lo, hi = [], *style['band']
        for j, src in enumerate(srcs):
            for c in _tile(src, dur, X, S):
                x = X.load(c['src']); seg = x[S.N(c.get('start', 0)):S.N(c.get('start', 0) + min(dur, 8))]
                c.update(gain=round(BED_RMS - float(S.db(S.rms(S.mono(seg)) + 1e-9)) + style['bed_level'] + float(B.get('level', 0)) - 8*(j > 0), 2))
                if lo: c['hp'] = lo
                if hi: c['lp'] = hi
                if style['harm']: c['harm'] = -6.0
                bc.append(c)
        tracks.append(dict(name='bed', clips=bc, auto={'gain': [[round(float(t), 2), round(float(v), 1)] for t, v in zip(T, env)]},
                           duck=[dict(by='hero', depth=4.0, attack=10.0, release=300.0)]))
        info['bed'] = dict(src=' + '.join(srcs), swells=swells, drops=[d[0] for d in drops])
    local = np.asarray(spot.get('motion_local') or curve, float); pc = []
    ranges = [dict(zip(('from', 'to', 'n', 'src'), rg)) if isinstance(rg, list) else rg for rg in it.get('passes', [])]
    if style['passes'] == 'auto' and not it.get('passes') and len(local):
        ranges = [dict({'from': a, 'to': b, 'auto': True}) for a, b, _ in pass_runs(local, fps)]
    for rg in ranges:                                                       # проходы: «вуш» на каждом пике движения
        a, b, want = rg['from'], rg['to'], rg.get('n'); src = rg.get('src') or style['pass_src']
        i0, i1 = int(a*fps), min(len(local), int(b*fps))
        if i1 - i0 < 3: continue
        seg = np.convolve(local[i0:i1], np.ones(3)/3, 'same')
        pk, _ = find_peaks(seg, prominence=0.15*max(seg.max(), 1e-6), distance=max(1, int(0.18*fps)))
        how = 'найдено само' if rg.get('auto') else 'пики движения'
        if want and len(pk) < want:                                         # пиков мало (плавный оборот) — ровно n проходов
            pk = np.round((np.arange(want) + 0.5)*(i1 - i0)/want).astype(int); how = 'ровно по обороту'
        elif want and len(pk) > want: pk = np.sort(pk[np.argsort(seg[pk])[-want:]])
        x = X.load(src); tp = float(np.argmax(S.env(x, 20)))/S.SR; top = max([seg[p] for p in pk] or [1]); plo, phi = style['pass_band']
        for j, p in enumerate(pk):
            st, ga, ti, _ = TAKES[(j + len(pc)) % len(TAKES)]
            c = dict(src=src, at=round((i0 + p)/fps, 3), anchor='peak', start=max(0.0, tp - 0.3), end=tp + 0.4, fade=[40, 200], speed=st, tilt=ti,
                     gain=round(TARGET['pass'] - _peak_db(src) + ga + float(np.clip(6*np.log2(max(seg[p], 1e-6)/top), -6, 0)), 2))
            if plo: c['hp'] = plo
            if phi: c['lp'] = phi
            pc.append(c)
        if len(pk): info['passes'].append(dict(range=[a, b], n=int(len(pk)), how=how))
    if pc: tracks.append(dict(name='pass', send={'hero': -6.0}, clips=pc))
    tails = [(int(k), v['tail']) for k, v in it.get('cues', {}).items() if v.get('tail')]
    if style['tails'] in ('hero', 'every'):
        tails += [(cl['i'], 1.5) for cl in clips if (cl['series'] or {}).get('mode') == 'lead' and cl['series']['k'] == 0]
    if style['tails'] == 'every':
        tails += [(cl['i'], 1.5) for cl in clips if cl['cls'] == 'appear' and cl.get('gap_next', 0) >= 1.2]
    tc, seen = [], set()
    for i, d in tails:                                                      # тональный хвост: момент звука тянется пэдом
        cl = next((c for c in clips if c['i'] == i), None)
        if not cl or i in seen: continue
        seen.add(i); xp = X.load(cl['src']); at0 = float(np.argmax(S.env(xp, 10)))/S.SR + 0.02
        tc.append(dict(src=f"resynth:grain_freeze({cl['src']!r}, at={at0:.3f}, dur={float(d)})", at=cl['at'], anchor='start', hp=400, lp=5000,
                       fade=[80, int(d*600)], gain=round(cl['gain'] - 12, 2)))
        info['tails'].append(dict(i=i, dur=d))
    if tc: tracks.append(dict(name='tail', send={'hero': 0.0}, clips=tc))
    info['tracks'] = tracks
    return info


def _db(g):
    return float(20*np.log10(max(float(g), 1e-4)))


def _clip_json(cl):
    d = dict(src=cl['src'], at=cl['at'], gain=cl['gain'], anchor=cl['anchor'])
    if cl['pan']: d['pan'] = cl['pan']
    if abs(cl['st']) >= 0.05: d['speed'] = cl['st']
    if abs(cl['tilt']) >= 0.1: d['tilt'] = cl['tilt']
    if cl['sat'] >= 0.1: d['sat'] = cl['sat']
    if abs(cl['attack']) >= 0.1 or abs(cl['tail']) >= 0.1: d['transient'] = [cl['attack'], cl['tail']]
    if abs(cl['send']) >= 0.1: d['send'] = {('ui' if cl['track'] == 'ui' else 'hero'): cl['send']}
    if cl.get('glide'): d['glide'] = cl['glide']
    if cl.get('cut'): d['end'], d['fade'] = cl['cut'][0], [0, cl['cut'][1]]
    if cl.get('band'):                                     # свиши — в полосе жанра (светлые жанры — без низа)
        if cl['band'][0]: d['hp'] = cl['band'][0]
        if cl['band'][1]: d['lp'] = cl['band'][1]
    return d


def _unique(clips, warn):
    """У одного файла не бывает двух одинаково обработанных клипов: совпавший сдвигается на долю полутона."""
    seen = {}
    for cl in clips:
        while True:
            key = (cl['src'], round(cl['st'], 1), round(cl['gain'], 1), round(cl['tilt'], 1), round(cl['sat'], 1),
                   round(cl['attack'], 1), round(cl['tail'], 1), round(cl['send'], 1))
            if key not in seen: seen[key] = cl['i']; break
            cl['st'] = round(cl['st'] + 0.15, 2); cl['gain'] = round(cl['gain'] - 0.4, 2)
            cl['why'].append(f"совпал с #{seen[key]}: сдвинут на +0,15 пт, −0,4 дБ")


# ── события для роликов не из кита ───────────────────────────────────────────
KEY_NAMES = {'cut': 'swoosh', 'start': 'whoosh', 'settle': 'pop', 'peak': 'pop'}


def keys(video, out, bounces=False):
    """Звуковые метки из самого видео (ролик не из кита, запись, чужой монтаж): склейка — swoosh, начало движения после
    покоя — whoosh, приземление — pop (крупное — hit, решается в plan по размеру). Имена — метки кита, звуки — из набора
    brief.py apply. Агент сверяет их по листам кадров и правит в intent.json."""
    import sync as Q
    ks, dur = Q.video_keys(video)
    use = [k for k in ks if k['name'] in KEY_NAMES and k['name'] != 'peak']
    if bounces:                                                   # подпрыгивания, сжатия, вздохи — пики местного движения
        fps, _ = _probe(video); gl = []; prev = None
        for f_ in _frames(video):
            g = f_.reshape(H//2, 2, W//2, 2, 3).mean((1, 3), dtype=np.float32) @ LW
            if prev is not None:
                d_ = np.abs(g - prev); d_ = d_[_CONTENT[1]:_CONTENT[3], _CONTENT[0]:_CONTENT[2]] if _CONTENT else d_
                gl.append(float(np.percentile(d_, 99)))
            else: gl.append(0.0)
            prev = g
        m = np.convolve(np.asarray(gl), np.ones(3)/3, 'same')
        pk, _ = find_peaks(m, prominence=max(2.0, 0.6*float(np.median(m))), distance=max(1, int(0.12*fps)))
        for p_ in pk:
            t_ = round(p_/fps, 3)
            if all(abs(t_ - k['t']) > 0.12 for k in use): use.append(dict(t=t_, name='peak'))
        use.sort(key=lambda k: k['t'])
    cues = [dict(name=KEY_NAMES[k['name']], at=k['t'], gain=0.6 if k['name'] != 'peak' else 0.45, key=k['name']) for k in use]
    json.dump(cues, open(out, 'w'), ensure_ascii=False, indent=1)
    return cues


# ── разбор референса: как сделан чужой (или свой) саунд-дизайн ─────────────────
def ref(video, out_dir=None):
    """Замеры готового ролика со звуком — те же, по которым настроены умолчания спотинга: громкость, полосы, стерео
    низа, подложка (есть ли, из каких частот, слышна ли на телефоне, идёт ли за движением), вакуумы, нарастания
    в действия, события над подложкой, одинаковые повторы. → dict; out_dir — сохранить ref.json и спектрограммы."""
    import tempfile, mixer as X, sfx as S
    SR = S.SR; fps, dur = _probe(video)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vn', '-ac', '2', '-ar', str(SR), wav], check=True)
        x = S.load(wav)
    m = S.mono(x); hop = SR//50; n = len(m)//hop
    env = lambda y: S.db(np.sqrt((y[:n*hop].reshape(n, hop)**2).mean(1)) + 1e-9)
    low, high = env(S.eq(m, ('lp24', 300))), env(S.eq(m, ('hp24', 1000)))
    on, _ = find_peaks(np.r_[0, np.diff(high)], height=9, distance=3); on = [k for k in on if high[k] > high.max() - 60]
    quiet = np.ones(n, bool)
    for k in on: quiet[max(0, k - 8):k + 25] = False
    bedmask = quiet & (low > -60)
    bed = dict(presence=round(float(np.mean(low > -50)), 2), level=round(float(np.median(low[bedmask])) if bedmask.any() else -99, 1))
    if bedmask.sum() > 10:
        z = np.concatenate([m[k*hop:(k + 1)*hop] for k in np.where(bedmask)[0]]); Z = np.abs(np.fft.rfft(z))**2; f = np.fft.rfftfreq(len(z), 1/SR)
        frac = lambda lo, hi: round(float(10*np.log10(Z[(f >= lo) & (f < hi)].sum()/Z.sum() + 1e-12)), 1)
        bed.update(below150=frac(20, 150), phone_150_600=frac(150, 600), above600=frac(600, 20000))
    lr = lambda lo, hi: round(float(np.corrcoef(*[S.eq(x[:, c], *([('hp24', lo)] if lo else []), *([('lp24', hi)] if hi else [])) for c in (0, 1)])[0, 1]), 2)
    gm = []; prev = None
    for f_ in _frames(video):
        g = f_.reshape(H//2, 2, W//2, 2, 3).mean((1, 3), dtype=np.float32) @ LW
        d_ = np.abs(g - prev)[_CONTENT[1]:_CONTENT[3], _CONTENT[0]:_CONTENT[2]] if prev is not None else None
        gm.append(float(d_.mean()) if d_ is not None else 0.0); prev = g
    mv = np.interp(np.arange(n)/50, np.arange(len(gm))/fps, gm); sm = lambda v, k: np.convolve(v, np.ones(k)/k, 'same')
    a_, b_ = sm(low, 12), sm(mv, 12)
    bed['follows_motion'] = round(float(np.corrcoef(a_, b_)[0, 1]), 2) if a_.std() > 1e-9 and b_.std() > 1e-9 else 0.0
    lv = sm(np.maximum(low, -90.0), 25); act = lv[lv > -80]
    bed['contrast'] = round(float(np.percentile(act, 90) - np.percentile(act, 10)), 1) if len(act) else 0.0   # дышит ли подложка
    lows = np.maximum(sm(low, 3), -90.0); drops = []                      # ниже −90 — цифровая тишина
    for k in range(25, n - 5):                                            # вакуум: подложка падает на 25+ дБ
        ref_ = np.median(lows[k - 25:k - 10])
        if ref_ > -55 and lows[k] < ref_ - 25 and lows[k - 1] >= ref_ - 25 and (not drops or k/50 - drops[-1]['t'] > 1.0):
            k3 = k - 1
            while k3 > k - 40 and lows[k3] < ref_ - 3: k3 -= 1
            k_end = k
            while k_end < n - 1 and lows[k_end] < ref_ - 20: k_end += 1
            drops.append(dict(t=round(k/50, 2), fade_ms=int((k - k3)*20), silence_s=round((k_end - k)/50, 2)))
    swells = []
    for k in on:                                                          # нарастание подложки в событие
        if k > 40 and lows[k] > -55 and lows[k - 40] > -85:
            rise = float(lows[k] - lows[k - 40])
            if rise >= 8: swells.append(dict(t=round(k/50, 2), rise_db=round(rise, 1)))
    from scipy.signal import correlate
    hp_ = S.eq(m, ('hp24', 1000)); ev, waves = [], []
    ff = np.fft.rfftfreq(1 << 14, 1/SR); band_ = (ff > 400) & (ff < 8000)
    for k in on:
        a = k*hop; w = hp_[max(0, a - S.N(0.005)):a + S.N(0.06)]
        M = np.abs(np.fft.rfft(m[a:a + S.N(0.1)]*np.hanning(len(m[a:a + S.N(0.1)])), 1 << 14))
        ev.append(dict(t=round(k/50, 2), f=round(float(ff[band_][np.argmax(M[band_])]), 0), peak=round(float(high[k]), 1),
                       over_bed=round(float(high[k] - lows[max(0, k - 15)]), 1))); waves.append(w/(np.linalg.norm(w) + 1e-12))
    same, lag = [], S.N(0.003)
    for i, e in enumerate(ev):                                            # одинаковые повторы: та же форма волны атаки и громкость
        for j in range(i + 1, len(ev)):
            e2 = ev[j]
            if e2['t'] - e['t'] > 8: break
            n_ = min(len(waves[i]), len(waves[j])); c = correlate(waves[i][:n_], waves[j][:n_], 'full', 'fft')
            if np.max(np.abs(c[n_ - 1 - lag:n_ + lag])) > 0.9 and abs(e2['peak'] - e['peak']) <= 1.5: same.append((e['t'], e2['t'])); break
    r_bal = balance_of(x, [e['t'] for e in ev])
    r = dict(video=os.path.abspath(video), dur=round(dur, 2), balance=r_bal, master=X.report(x), lufs=round(float(S.lufs(x)), 1),
             stereo=dict(low_corr=lr(None, 80), high_corr=lr(300, None)), bed=bed, drops=drops, swells=swells, events=ev,
             identical_repeats=same, over_bed_median=round(float(np.median([e['over_bed'] for e in ev])), 1) if ev else None)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True); json.dump(r, open(os.path.join(out_dir, 'ref.json'), 'w'), ensure_ascii=False, indent=1)
        for s0 in np.arange(0, dur, 10.0):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s0), '-t', '10.4', '-i', video, '-vn', '-lavfi',
                            'showspectrumpic=s=1600x420:legend=1:fscale=log:scale=log:color=intensity:drange=90:start=20:stop=20000',
                            os.path.join(out_dir, f'spec_{int(s0):03d}.png')], check=True)
    return r


def balance_of(x, onsets, win=0.4):
    """Баланс фона и событий по воспринимаемой громкости (окна 0,4 с, K-взвешивание): события — максимум за 0,4 с
    после атаки; фон — окна, где событий нет (±0,3 с). → насколько фон тише событий: в среднем и на пике (нарастания)."""
    import sfx as S
    hop = 0.05; e = S._L(S._blocks(x, win, hop)); t = np.arange(len(e))*hop + win/2
    ev = [float(e[(t >= a) & (t <= a + win)].max()) for a in onsets if ((t >= a) & (t <= a + win)).any()]
    free = np.ones(len(e), bool)
    for a in onsets: free &= ~((t > a - 0.3) & (t < a + win + 0.3))
    bed = e[free & (e > -70)]
    if not ev or len(bed) < 3: return None
    E = float(np.median(ev))
    return dict(events_lu=round(E, 1), bed_lu=round(float(np.median(bed)), 1), bed_peak_lu=round(float(np.percentile(bed, 95)), 1),
                gap=round(E - float(np.median(bed)), 1), gap_peak=round(E - float(np.percentile(bed, 95)), 1))


def ref_text(r):
    b = r['bed']; st = r['stereo']; md = r['master']
    out = [f"Громкость {_num(r['lufs'], 1)} LUFS, пик {_num(md['tp'], 1)} dBTP, крест-фактор {_num(md['crest_db'], 1)} дБ.",
           f"Подложка: звучит {round(b['presence']*100)} % времени, уровень {_num(b['level'], 1)} дБFS; идёт за движением кадра: {_num(b['follows_motion'])}; "
           f"контраст (разброс уровня) {_num(b['contrast'], 1)} дБ."]
    if 'below150' in b:
        out.append(f"  частоты подложки: ниже 150 Гц {_num(b['below150'], 1)} дБ, 150–600 Гц {_num(b['phone_150_600'], 1)} дБ (слышно на телефоне), выше 600 {_num(b['above600'], 1)} дБ")
    out.append(f"Стерео: низ ниже 80 Гц — корреляция {_num(st['low_corr'])} (1 — моно), верх — {_num(st['high_corr'])}.")
    out.append('Вакуумы: ' + ('; '.join(f"{_num(d['t'])} с — уход {d['fade_ms']} мс, тишина {_num(d['silence_s'])} с" for d in r['drops']) or 'нет'))
    out.append('Нарастания в событие: ' + ('; '.join(f"{_num(s_['t'])} с +{_num(s_['rise_db'], 1)} дБ" for s_ in r['swells']) or 'нет'))
    out.append(f"Событий: {len(r['events'])}; над подложкой в среднем {_num(r['over_bed_median'] or 0, 1)} дБ.")
    if r.get('balance'):
        bl = r['balance']; out.append(f"Баланс по громкости: события {_num(bl['events_lu'], 1)} LUFS, фон без событий {_num(bl['bed_lu'], 1)}, "
                                      f"его пики {_num(bl['bed_peak_lu'], 1)} — фон тише событий на {_num(bl['gap'], 1)} LU, пики — на {_num(bl['gap_peak'], 1)} LU.")
    out.append('Одинаковые повторы (та же атака и громкость): ' + (', '.join(f"{_num(a)} и {_num(b_)} с" for a, b_ in r['identical_repeats']) or 'нет'))
    hint = []
    if r['lufs'] < -18: hint.append(f"тише площадок: −14 LUFS для соцсетей (сейчас {_num(r['lufs'], 1)})")
    if st['low_corr'] < 0.9: hint.append('низ шире моно — на телефоне и в моно теряет плотность: моно ниже 120 Гц')
    if b.get('phone_150_600', 0) < -12 and b['presence'] > 0.3: hint.append('подложка почти вся ниже 150 Гц — на динамике телефона её не слышно: гармоники 150–600 Гц')
    if r['identical_repeats']: hint.append(f"одинаковые повторы ({len(r['identical_repeats'])}) — развить серией")
    if md['tp'] < -3: hint.append(f"запас по пику {_num(-md['tp'], 1)} дБ не использован")
    out.append('Что можно лучше: ' + ('; '.join(hint) if hint else 'явных проблем по замерам нет'))
    return '\n'.join(out)


# ── сведение и отчёт таймингов ───────────────────────────────────────────────
def render(plan_d, out, video=None, music=None, music_gain=-6.0, lufs=None):
    import mixer as X, sfx as S
    s = X.Session.from_json(plan_d['session'])
    if music:
        s.track('music', gain=music_gain); s.clip('music', music, 0, anchor='start')
        if 'hero' in s.tracks: s.duck('music', 'hero', depth=4.0)
        L = plan_d.get('layers') or {}
        if 'bed' in s.tracks:                                    # при музыке: музыка и есть подложка — или подложка под ней
            if L.get('music', 'off') == 'off': s.tracks['bed']['mute'] = True
            else: s.tracks['bed']['gain'] -= 8.0
        drops = (L.get('bed') or {}).get('drops', [])
        if drops:                                                # вакуум проваливает и музыку: −18 дБ на 0,2 с перед акцентом
            pts = [(0.0, 0.0)]
            for t0 in drops: pts += [(t0 - 0.45, 0.0), (t0 - 0.2, -18.0), (t0 - 0.01, -18.0), (t0 + 0.05, 0.0)]
            s.auto('music', 'gain', sorted(pts))
    lufs = lufs if lufs is not None else (-14.0 if music else -16.0)
    bal = balance_tracks(s, plan_d)                              # фон и свиши — по громкости относительно событий
    y, rep = s.render(lufs=lufs); rep['balance'] = bal
    s.save(out, video=video)
    fr = 1/plan_d['session']['fps']; rows = []
    placed = {(c['track'], round(c['at'], 4)): c for c in rep['clips']}
    for cl in plan_d['clips']:
        lg = placed.get((cl['track'], round(cl['at'], 4)), {})
        d = None if cl['visual'] is None else round((cl['at'] - cl['visual'])*1000)
        est = cl.get('source') == 'frames'                     # по кадрам — оценка: соседние движения могут слиться
        if d is not None and est and abs(d) > 200: flag = 'по кадрам не выделить — проверить на листе'
        else: flag = '' if d is None else ('звук раньше картинки' if d < -1000*fr - 1 else 'звук позже' if d > 2000*fr + 1 else '')
        if flag and est and abs(d) <= 200: flag += ' (оценка по кадрам)'
        rows.append(dict(i=cl['i'], name=cl['name'], at=cl['at'], sync=cl['sync'], visual=cl['visual'], delta_ms=d, flag=flag,
                         clipped=lg.get('clipped_start', False)))
    return rep, rows


BED_GAP, BED_PEAK, FX_GAP = 8.0, 2.0, 2.0   # фон тише событий ≥ 8 LU в среднем, пики фона не громче событий +2 LU, свиши ≤ событий −2 LU


def balance_tracks(s, plan_d, rounds=2):
    """Баланс по воспринимаемой громкости (окна 0,4 с): сначала сведение без мастера, замер событий (ui, hero, хвосты)
    в моменты атак и фона (подложка, проходы) там, где событий нет; если фон громче правил — его дорожки тише.
    Свиши (fx) — не громче событий −2 LU. Уровни событий не трогаются. → отчёт поправок."""
    import sfx as S
    on = [c['at'] for c in plan_d['clips'] if c['track'] in ('ui', 'hero')]
    if not on: return None
    out = {}
    for _ in range(rounds):
        y, _r = s.render(master_on=False); st = s.stems
        evm = sum((st[k] for k in ('ui', 'hero', 'tail') if k in st), np.zeros_like(y))
        win, hop = 0.4, 0.05
        Lev = S._L(S._blocks(evm, win, hop)); t = np.arange(len(Lev))*hop + win/2
        E = float(np.median([Lev[(t >= a) & (t <= a + win)].max() for a in on if ((t >= a) & (t <= a + win)).any()]))
        adj = {}
        bg = sum((st[k] for k in ('bed', 'pass') if k in st), np.zeros_like(y))
        if np.abs(bg).max() > 0:
            Lb = S._L(S._blocks(bg, win, hop)); act = Lb[Lb > -70]
            if len(act) > 3:
                d = min(0.0, (E - BED_GAP) - float(np.median(act)), (E + BED_PEAK) - float(np.percentile(act, 95)))
                if d < -0.5:
                    for k in ('bed', 'pass'):
                        if k in s.tracks: s.tracks[k]['gain'] += d; adj[k] = round(adj.get(k, 0) + d, 1)
        if 'fx' in st and np.abs(st['fx']).max() > 0:
            Lf = S._L(S._blocks(st['fx'], win, hop)); act = Lf[Lf > -70]
            if len(act):
                d = min(0.0, (E - FX_GAP) - float(np.percentile(act, 95)))
                if d < -0.5: s.tracks['fx']['gain'] += d; adj['fx'] = round(adj.get('fx', 0) + d, 1)
        for k, v in adj.items(): out[k] = round(out.get(k, 0) + v, 1)
        if not adj: break
    out['events_lu'] = round(E, 1)
    return out


def timing_table(rows):
    out = [f"{'#':>3} {'метка':14} {'звук':>7} {'точка':6} {'картинка':>8} {'Δ мс':>6}"]
    for r in rows:
        vis = '—' if r['visual'] is None else f"{r['visual']:.3f}"
        dm = '—' if r['delta_ms'] is None else str(r['delta_ms'])
        out.append(f"{r['i']:>3} {r['name'][:14]:14} {r['at']:7.3f} {r['sync']:6} {vis:>8} {dm:>6}  {r['flag']}")
    return '\n'.join(out)


def decisions(plan_d):
    """Лист решений для пользователя: характер ролика, серии и каждое событие с причинами."""
    v = plan_d['vibe']; p = plan_d['palette']
    out = [f"Характер картинки: {', '.join(v['words'])}." + (f" Смысл: {plan_d['intent_vibe']}." if plan_d.get('intent_vibe') else ''),
           f"Палитра звука: тембр {_fmt(p['tilt'], ' дБ')}, тепло {_fmt(p['sat'], ' дБ')}, воздух {_fmt(p['air'], ' дБ')}, "
           f"атаки {_fmt(p['attack'], ' дБ')}, хвосты ×{p['space']:.2f}".replace('.', ','), '']
    ser = [s for s in plan_d['series'] if len(s['cues']) > 1]
    if ser:
        out.append('Серии повторов:')
        for s in ser: out.append(f"  {s['name']} ×{len(s['cues'])} — {MODES_RU[s['mode']]} ({', '.join('#' + str(i) for i in s['cues'])})")
        out.append('')
    L = plan_d.get('layers') or {}
    if L.get('bed'):
        b = L['bed']; out.append(f"Подложка движения: {b['src']}, громкость за движением кадра; нарастание в "
                                 f"{', '.join(_num(t) for t in b['swells']) or '—'} с; вакуум перед {', '.join(_num(t) for t in b['drops']) or '—'} с")
    for p_ in L.get('passes', []): out.append(f"Проходы {_num(p_['range'][0])}–{_num(p_['range'][1])} с: {p_['n']} низких «вушей», {p_.get('how', 'пики движения')}")
    for t_ in L.get('tails', []): out.append(f"Тональный хвост у #{t_['i']}: {_num(t_['dur'], 1)} с")
    if L: out.append('')
    for cl in plan_d['clips']:
        t = f"{int(cl['at']//60)}:{cl['at'] % 60:05.2f}"
        out.append(f"#{cl['i']:<3} {t}  {cl['name']}  [{cl['track']}]  " + ('; '.join(cl['why']) or 'как есть'))
    if plan_d['warnings']: out += ['', 'Внимание:'] + ['  ' + w for w in plan_d['warnings']]
    return '\n'.join(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a and a[0] == 'read' and len(a) >= 4:
        spot, pages = read(a[1], a[2], a[3])
        print(f"{len(spot['cues'])} событий, {spot['fps']:.0f} к/с; характер: {', '.join(spot['vibe']['words'])}")
        print('палитра:', spot['vibe']['palette']); print('листы кадров:', *pages, sep='\n  ')
    elif a and a[0] == 'plan' and len(a) >= 4:
        spot = json.load(open(a[1])); intent = json.load(open(opt('--intent'))) if opt('--intent') else None
        cfg = json.load(open(opt('--config'))) if opt('--config') else None
        P = plan(spot, a[2], intent, cfg, '--keep-times' in a)
        json.dump(P, open(a[3], 'w'), ensure_ascii=False, indent=1); print(decisions(P)); print('→', a[3])
    elif a and a[0] == 'render' and len(a) >= 3:
        P = json.load(open(a[1]))
        rep, rows = render(P, a[2], opt('--video'), opt('--music'), float(opt('--music-gain', -6)),
                           float(opt('--lufs')) if opt('--lufs') else None)
        print(timing_table(rows)); print('баланс (поправки дорожек, дБ):', rep.get('balance')); print('мастер:', rep['master']); print('→', a[2])
    elif a and a[0] == 'keys' and len(a) >= 3:
        cs = keys(a[1], a[2], '--bounces' in a); print(f"{len(cs)} меток:", ', '.join(f"{c['name']} {c['at']:.2f}" for c in cs), '→', a[2])
    elif a and a[0] == 'ref' and len(a) >= 2:
        r = ref(a[1], a[2] if len(a) > 2 else None); print(ref_text(r))
    elif a and a[0] == 'sheet' and len(a) >= 2:
        print(decisions(json.load(open(a[1]))))
    else:
        print(__doc__)
