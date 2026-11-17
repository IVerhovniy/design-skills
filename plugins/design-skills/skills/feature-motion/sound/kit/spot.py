#!/usr/bin/env python3
"""spot.py — спотинг: скилл сам смотрит превью и решает, как звучит каждое событие и в какой кадр встаёт его атака.

В кино это spotting session: режиссёр и звукорежиссёр проходят картинку и для каждого момента решают, что звучит,
как и зачем. Здесь то же делает агент: замеры кадра дают характер и тайминги, лист кадров агент смотрит сам и
дописывает смысл (intent.json). Пользователь потом вносит только микро-правки.

    python3 spot.py read   out/preview.mp4 out/preview.cues.json spot          → spot/spot.json, spot/sheet_N.png
    python3 spot.py plan   spot/spot.json sfx spot/plan.json [--intent intent.json] [--config sound_config.json] [--keep-times]
    python3 spot.py render spot/plan.json spot/mix.wav [--video out/preview.mp4] [--music track.wav] [--lufs -14]
    python3 spot.py sheet  spot/plan.json                                       → лист решений: что, где, почему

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
DEFAULT_BUSES = {'ui': ['small_room', -16, {}], 'hero': ['hall_80s', -12, {}]}
MODES_RU = {'neutral': 'живые дубли', 'build': 'нарастание', 'fall': 'убывание', 'answer': 'вопрос и ответ',
            'settle': 'затухание', 'accent': 'акцент в конце', 'single': 'одиночный'}


def cls_of(name):
    for c, rx in CLASSES:
        if re.search(rx, name, re.I): return c
    return 'other'


# ── чтение видео ─────────────────────────────────────────────────────────────
def _probe(video):
    d = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                            'stream=r_frame_rate:format=duration', '-of', 'json', video]))
    n, k = map(int, d['streams'][0]['r_frame_rate'].split('/'))
    return n/k, float(d['format']['duration'])


def _frames(video):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'scale={W}:{H}:flags=area', '-pix_fmt', 'rgb24',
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
    diffs, small, prev, n = {}, {}, None, 0
    for k, f in enumerate(_frames(video)):
        s = f.reshape(H//2, 2, W//2, 2, 3).mean((1, 3), dtype=np.float32)
        g = s @ LW
        if k in need:
            diffs[k] = (np.abs(g - prev) if prev is not None else np.zeros_like(g)).astype(np.float16)
            small[k] = s.astype(np.uint8)
        if k in thumbs: thumbs[k] = f.copy()
        prev, n = g, k + 1
    return diffs, small, thumbs, n


def _look(rgb, box=None):
    s = rgb.astype(np.float32)/255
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
    diffs, small, thumbs, nf = _scan(video, cues, fps)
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
                vibe=vibe(cues, dur), series=series, cues=cues)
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
    pal = dict(spot['vibe']['palette']); pal.update(it.get('palette', {}))
    names = it.get('names', {}); per = {int(k): v for k, v in it.get('cues', {}).items()}
    for c in cues:
        o = {**names.get(c['name'], {}), **per.get(c['i'], {})}
        c['cls'] = o.get('cls', c['cls']); c['role'] = o.get('role', ROLE_OF[c['cls']]); c['sync'] = o.get('sync', SYNC[c['cls']])
        c['silent'] = o.get('silent', False); c['weight'] = o.get('weight', 0); c['distance'] = o.get('distance', 'mid')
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
        opts = dict(v[2]) if len(v) > 2 else {}; opts['decay_scale'] = round(opts.get('decay_scale', 1.0)*pal['space'], 3)
        buses[k] = [v[0], v[1], opts]
    occ, clips, warn = {}, [], []
    for c in sorted(live, key=lambda c: c['at']):
        if not os.path.exists(c['src']) and not str(c['src']).startswith(('lib:', 'recipe:', 'synth:', 'resynth:')):
            warn.append(f"#{c['i']} {c['name']}: нет файла {c['src']}"); continue
        why = []; g = occ.get(c['src'], 0); occ[c['src']] = g + 1
        s = c['series']; r = recipe(s['mode'], s['k'], s['n'], s.get('range'))
        if s['mode'] == 'neutral' or s['mode'] == 'single':
            st, ga, ti, at_ = TAKES[g % len(TAKES)]; extra = 0.07*(g//len(TAKES))
            r.update(st=r['st'] + st + extra, gain=r['gain'] + ga, tilt=r['tilt'] + ti, attack=r['attack'] + at_)
            if g: why.append(f"{'повтор' if s['mode'] == 'single' else 'дубль'} {g + 1}: {_fmt(st + extra, ' пт')}, {_fmt(ga, ' дБ')}, тембр {_fmt(ti, ' дБ')}")
        else:
            st, ga, ti, at_ = (0.4*v for v in TAKES[g % len(TAKES)])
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
                          gain=round(_db(c.get('gain', 1.0)) + r['gain'], 2), pan=round(pan, 2),
                          st=round(r['st'], 2), tilt=round(r['tilt'], 2), sat=round(r['sat'], 2), attack=round(r['attack'] + pal['attack'], 2),
                          tail=round(r['tail'], 2), send=round(r['send'], 2), why=why))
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
    return dict(vibe=spot['vibe'], palette=pal, intent_vibe=it.get('vibe'), series=series, clips=clips, warnings=warn, session=sess,
                video=spot.get('video'))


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


# ── сведение и отчёт таймингов ───────────────────────────────────────────────
def render(plan_d, out, video=None, music=None, music_gain=-6.0, lufs=None):
    import mixer as X, sfx as S
    s = X.Session.from_json(plan_d['session'])
    if music:
        s.track('music', gain=music_gain); s.clip('music', music, 0, anchor='start')
        if 'hero' in s.tracks: s.duck('music', 'hero', depth=4.0)
    lufs = lufs if lufs is not None else (-14.0 if music else -16.0)
    y, rep = s.render(lufs=lufs)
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
        print(timing_table(rows)); print('мастер:', rep['master']); print('→', a[2])
    elif a and a[0] == 'sheet' and len(a) >= 2:
        print(decisions(json.load(open(a[1]))))
    else:
        print(__doc__)
