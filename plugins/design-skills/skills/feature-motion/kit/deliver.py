#!/usr/bin/env python3
"""deliver.py — выдача ролика под площадки без полос на градиентах, с проверкой качества.

Откуда полосы. На тёмных и плавных градиентах 8-битному видео не хватает оттенков, и сжатие собирает соседние
в ступени. Площадки (Telegram, Instagram, Pinterest, TikTok) всё перекодируют в 8 бит и низкий битрейт, поэтому
10-битный файл им не помогает: обрезка до 8 бит без рассеивания даёт полосы сильнее всего (замер на ролике
AKMN: CAMBI 9,75 в худшем кадре против 3,83 у обычного файла).

Что делает выдача:
  1. уменьшение из мастера в высокой точности (zscale, плавающая точка): при 4K → 1080p появляются промежуточные
     оттенки, и они переводятся в 8 бит с рассеиванием ошибки, а не округлением;
  2. gradfun — сглаживание ступеней на почти плоских участках;
  3. неподвижный шум (одинаковый в каждом кадре) — его не видно глазом, но он переживает пережатие площадкой
     и не даёт ей снова собрать ступени. Меняющийся от кадра к кадру шум площадка уничтожает — так нельзя;
  4. x264 с aq-mode 3 (больше данных тёмным плоским участкам), мягкий деблок, BT.709, faststart.
Замер на AKMN (8 с, 1080p): CAMBI 2,13 → 0,00 в файле; после имитации пережатия площадкой (3 Мбит/с)
2,51 → 0,15 в среднем и 3,83 → 1,62 в худшем кадре.

    python3 deliver.py out/final_4K.mp4 --frame 2048x1536 --check 0    # по умолчанию профиль small: до 5 МБ; --frame — кадр из брифа
    python3 deliver.py out/final_4K.mp4 --for telegram,instagram,youtube [--anti normal] [--out out/deliver] [--check 10]
    python3 deliver.py out/final_4K.mp4 --for master,prores

--anti: off | light (шум 3) | normal (6, по умолчанию) | strong (10, очень тёмные градиенты)
--check N: проверить N секунд из середины (0 — не проверять): CAMBI файла, прогноз CAMBI после площадки, VMAF к мастеру.
"""
import json, os, shutil, subprocess, sys, tempfile

PROFILES = {  # long — длинная сторона кадра (без увеличения), crf, maxrate; fps — предел частоты; note — куда и как отдавать
    'small':     dict(max_mb=5),              # по умолчанию: до 5 МБ, H.264, до 60 к/с; кадр — из брифа (--frame)
    'master':    dict(long=None, crf=14, maxrate=None, note='заказчику и в архив: исходное разрешение, максимум качества'),
    'telegram':  dict(long=2048, fps=60, crf=16, maxrate='12M', note='отправлять без сжатия: если клиент предлагает сжать видео — отключить'),
    'instagram': dict(long=1920, crf=16, maxrate='20M', note='в приложении включить «Загружать в высоком качестве»'),
    'tiktok':    dict(long=1920, crf=16, maxrate='20M', note='вертикаль 1080×1920'),
    'pinterest': dict(long=1920, crf=16, maxrate='15M', note='H.264: с H.265 у Pinterest бывают сбои загрузки'),
    'youtube':   dict(long=3840, crf=14, maxrate='60M', note='грузить 4K даже для простого ролика: YouTube даёт 4K более качественный кодек'),
    'prores':    dict(long=None, codec='prores', note='монтажёру: ProRes 422 HQ, 10 бит, большой файл'),
    'hevc10':    dict(long=None, codec='hevc10', note='устройства Apple и архив; не для Telegram и соцсетей — они обрежут до 8 бит с полосами'),
}
ANTI = {'off': 0, 'light': 3, 'normal': 6, 'strong': 10}
# ref: phones and messengers decode in hardware up to level 5.1; more reference frames stutter there.
# 2048 px at 60 fps is the largest frame of any shape that fits level 5.1
SMALL_SIDE, MAX_LEVEL = 2048, 51
# bframes=3: a player that falls behind may skip B-frames; without them it has to decode every frame and the lag piles up
X264 = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
        '-x264-params', 'aq-mode=3:aq-strength=0.9:deblock=-1,-1:psy-rd=1.0,0.15:ref=3:bframes=3:keyint=120']
# When the limit is tight, sharpness settings tear the edges of moving things. Softer ones, a whole frame once in 10 s, not in 2 s, and a
# deeper search gave VMAF 86 → 91 in the same weight (34 s, 2048×1536, 60 fps, 5 MB)
TIGHT = [*X264[:-1], 'aq-mode=3:aq-strength=0.4:deblock=1,1:psy-rd=0.4,0:ref=4:bframes=3:b-adapt=2:me=umh:subme=9:trellis=2:rc-lookahead=100:keyint=600']
# B-frames shift the first frame by 2 frames and hide it with an edit list; players that ignore the list freeze on every loop.
# Negative offsets put the first frame at zero without the list
MOVFLAGS = ['-movflags', '+faststart+negative_cts_offsets']
C709 = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def probe(path):
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,r_frame_rate:format=duration', '-of', 'json', path])
    d = json.loads(out); s = d['streams'][0]; n, k = map(int, s['r_frame_rate'].split('/'))
    return s['width'], s['height'], n/k, float(d['format']['duration'])


def has_audio(path):
    return bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', path],
                               capture_output=True, text=True).stdout.strip())


def size_for(w, h, long):
    if not long or max(w, h) <= long: return w, h
    k = long/max(w, h); return int(round(w*k/2))*2, int(round(h*k/2))*2


def vf_chain(w, h, anti, ten_bit=False):
    fmt = 'yuv420p10le' if ten_bit else 'yuv420p'
    f = f'zscale=w={w}:h={h}:f=lanczos:min=709:m=709:d=error_diffusion,format={fmt}'
    if not ten_bit and anti: f += f',gradfun=strength=1.0:radius=16,noise=c0s={anti}:c0f=u'
    return f


def encode_small(src, out, limit, long):
    """Файл не тяжелее limit байт. Сначала — с постоянным качеством: если уже влез, файл готов. Иначе два прохода
    с битрейтом под порог, вес добирается почти до порога. Кадр под вес не уменьшается."""
    w0, h0, fps, dur = probe(src); w, h = size_for(w0, h0, long); sound = 96_000 if has_audio(src) else 0
    audio = ['-c:a', 'aac', '-b:a', str(sound), '-ar', '48000'] if sound else ['-an']
    with tempfile.TemporaryDirectory() as tmp:
        def x264(settings, *rate):
            vf = vf_chain(w, h, 0) + (',fps=60' if fps > 60 else '')        # без шума против полос: в малом весе он отнимает данные у картинки
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', vf, *settings, *rate, '-passlogfile', os.path.join(tmp, 'x264'),
                            *audio, *MOVFLAGS, '-fps_mode', 'passthrough', *C709, out], check=True)
            return os.path.getsize(out)
        size = x264(X264, '-crf', '16')
        if size <= limit: return out, (w, h)
        rate, fits = limit*8/dur*.985 - sound, 0
        if rate > 0: x264(TIGHT, '-pass', '1', '-b:v', str(int(rate)))
        for _ in range(4):
            if rate <= 0: break
            size = x264(TIGHT, '-pass', '2', '-b:v', str(int(rate)))
            if fits < size <= limit: fits = size; os.replace(out, os.path.join(tmp, 'best.mp4'))
            if limit*.97 < size <= limit: break
            heard = sound*dur/8; rate *= (limit*.985 - heard)/(size - heard)
        if fits: shutil.move(os.path.join(tmp, 'best.mp4'), out); return out, (w, h)
    raise SystemExit(f'{out}: {size/1e6:.1f} МБ, в {limit/1e6:g} МБ не укладывается — ролик слишком длинный')


def check_frame(src, frame):
    """Кадр брифа — закон: мастер той же формы и не мельче, иначе стоп до сжатия."""
    if not frame: raise SystemExit('Укажи кадр из брифа: --frame 2048x1536')
    w, h, *_ = probe(src); fw, fh = frame
    if w*fh != h*fw or w < fw: raise SystemExit(f'Мастер {w}×{h}, в брифе {fw}×{fh} — отрендерь в кадре брифа, сжимать нельзя')


def summary(src, out, frame):
    """Что получилось на самом деле; потерянная длина или звук — ошибка, а не строка в отчёте."""
    w, h, fps, dur = probe(out); sound = has_audio(out)
    level = int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=level', '-of', 'csv=p=0', out]))
    if level > MAX_LEVEL: raise SystemExit(f'{out}: уровень H.264 {level/10}, телефоны и Telegram тянут до {MAX_LEVEL/10} — не отдавать')
    if abs(dur - probe(src)[3]) > .1 or sound != has_audio(src): raise SystemExit(f'{out}: длина или звук не совпали с мастером')
    less = '' if (w, h) == frame else f'; КАДР УМЕНЬШЕН с {frame[0]}×{frame[1]} — сказать пользователю'
    return f"{fps:g} к/с, {dur:g} с, {os.path.getsize(out)*8/dur/1e6:.1f} Мбит/с, {'со звуком' if sound else 'без звука: в Telegram как GIF'}{less}"


def encode(src, out, prof, anti=6, frame=None):
    P = PROFILES[prof]
    if 'max_mb' in P: return encode_small(src, out, P['max_mb']*1_000_000, min(max(frame), SMALL_SIDE))
    w0, h0, fps, dur = probe(src); w, h = size_for(w0, h0, P['long']); fps_out = min(fps, P.get('fps', fps))
    audio = ['-c:a', 'aac', '-b:a', '320k', '-ar', '48000'] if has_audio(src) else ['-an']
    if P.get('codec') == 'prores':
        cmd = ['-vf', f'zscale=w={w}:h={h}:f=lanczos:min=709:m=709,format=yuv422p10le', '-c:v', 'prores_ks', '-profile:v', '3',
               '-c:a', 'pcm_s24le'] if has_audio(src) else ['-vf', f'zscale=w={w}:h={h}:f=lanczos,format=yuv422p10le', '-c:v', 'prores_ks', '-profile:v', '3', '-an']
        out = os.path.splitext(out)[0] + '.mov'
    elif P.get('codec') == 'hevc10':
        cmd = ['-vf', vf_chain(w, h, 0, True), '-c:v', 'libx265', '-preset', 'slow', '-crf', '16', '-x265-params', 'aq-mode=3:log-level=error',
               '-pix_fmt', 'yuv420p10le', '-tag:v', 'hvc1', *audio, '-movflags', '+faststart']
    else:
        rate = ['-maxrate', P['maxrate'], '-bufsize', str(int(P['maxrate'][:-1])*2) + 'M'] if P['maxrate'] else []
        level = '5.2' if fps_out > 60 else '5.1' if max(w, h) > 1920 else '4.2'       # 120 к/с — уровень 5.2, иначе часть плееров не откроет файл
        cmd = ['-vf', vf_chain(w, h, anti) + (f',fps={fps_out}' if fps_out < fps else ''), *X264, '-crf', str(P['crf']), *rate, '-level', level, *audio, *MOVFLAGS]
    # время кадров не трогать: ролик с разной скоростью участков сохраняет все кадры, а не приводится к одной частоте
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, *cmd, '-fps_mode', 'passthrough', *C709, out], check=True)
    return out, (w, h)


THREADS = os.cpu_count() or 4   # libvmaf runs on one core by default: 5× slower, same numbers


def _metric(dist, ref, feature=None, ss=0.0, t=10.0):
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as tf: log = tf.name
    if feature:   # CAMBI — без эталона: файл сравнивается сам с собой
        graph = f"[0:v]format=yuv420p[d];[1:v]format=yuv420p[r];[d][r]libvmaf=feature=name={feature}:log_fmt=json:log_path={log}:n_threads={THREADS}"
    else:         # VMAF к мастеру: мастер уменьшается до размера файла
        graph = (f"[1:v][0:v]scale2ref=flags=lanczos[r][d];[d]format=yuv420p[d2];[r]format=yuv420p[r2];"
                 f"[d2][r2]libvmaf=log_fmt=json:log_path={log}:n_threads={THREADS}")
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(t), '-i', dist, '-ss', str(ss), '-t', str(t), '-i', ref,
                    '-lavfi', graph, '-f', 'null', '-'], check=True)
    d = json.load(open(log))['pooled_metrics']; os.remove(log)
    return d[feature or 'vmaf']


def check(out, master, seconds=10.0):
    """CAMBI файла, прогноз CAMBI после пережатия площадкой (H.264 3 Мбит/с) и VMAF к мастеру — на отрезке из середины."""
    *_, dur = probe(out); t = min(seconds, dur); ss = max(0.0, (dur - t)/2)
    with tempfile.TemporaryDirectory() as tmp:
        sim = os.path.join(tmp, 'sim.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(t), '-i', out, '-vf', 'format=yuv420p', '-c:v', 'libx264',
                        '-preset', 'veryfast', '-b:v', '3M', '-maxrate', '3M', '-bufsize', '6M', '-an', sim], check=True)
        c = _metric(out, out, 'cambi', ss, t); cp = _metric(sim, sim, 'cambi', 0, t)
    v = _metric(out, master, None, ss, t) if not out.endswith('.mov') else None
    return dict(cambi=round(c['mean'], 2), cambi_max=round(c['max'], 2), platform_cambi=round(cp['mean'], 2),
                platform_cambi_max=round(cp['max'], 2), vmaf=None if v is None else round(v['mean'], 1))


def deliver(src, profiles, out_dir=None, anti='normal', seconds=10.0, frame=None):
    if 'small' in profiles: check_frame(src, frame)
    out_dir = out_dir or os.path.join(os.path.dirname(os.path.abspath(src)), 'deliver'); os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(src))[0]; rows = []
    for p in profiles:
        out, (w, h) = encode(src, os.path.join(out_dir, f'{base}_{p}.mp4'), p, ANTI[anti], frame)
        r = dict(profile=p, file=out, size_mb=round(os.path.getsize(out)/1e6, 1), res=f'{w}×{h}', note=summary(src, out, frame) if p == 'small' else PROFILES[p]['note'])
        if seconds and p != 'prores': r.update(check(out, src, seconds))
        rows.append(r)
    return rows


def table(rows):
    lines = [f"{'профиль':10} {'кадр':>10} {'МБ':>6} {'полосы':>7} {'худший':>7} {'после площадки':>15} {'VMAF':>5}  куда"]
    for r in rows:
        pc = f"{r.get('platform_cambi', '—')} / {r.get('platform_cambi_max', '—')}"
        lines.append(f"{r['profile']:10} {r['res']:>10} {r['size_mb']:6.1f} {r.get('cambi', '—'):>7} {r.get('cambi_max', '—'):>7} {pc:>15} "
                     f"{(r.get('vmaf') or '—'):>5}  {r['note']}")
    lines.append('\nполосы — CAMBI: 0 нет; до ~2 почти незаметно; от ~5 видно. VMAF к мастеру: 95+ на глаз не отличить.')
    return '\n'.join(lines)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): print(__doc__); sys.exit()
    prof = (a[a.index('--for') + 1] if '--for' in a else 'small').split(',')
    frame = tuple(map(int, a[a.index('--frame') + 1].lower().split('x'))) if '--frame' in a else None
    rows = deliver(a[0], prof, a[a.index('--out') + 1] if '--out' in a else None, a[a.index('--anti') + 1] if '--anti' in a else 'normal',
                   float(a[a.index('--check') + 1]) if '--check' in a else 10.0, frame)
    print(table(rows))
