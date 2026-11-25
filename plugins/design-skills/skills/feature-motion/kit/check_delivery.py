#!/usr/bin/env python3
"""check_delivery.py — проверка файла перед выдачей: он должен играть на телефоне. Без «ОК» файл не отдаётся (§7.2а).

Ролик с дискетами, 25.11.2026: мастер 2880×2160 при 120 к/с — H.264 уровня 6.0 (746 Мпикс/с). Аппаратный декодер
телефона тянет уровень 5.2 (до 531 Мпикс/с); выше — программное декодирование не успевает: пропадает звук, кадры
слипаются, к концу хуже. Работал файл 1920×1440 при 120 к/с, уровень 5.2, пики битрейта ≤ 12 Мбит/с
(deliver.py --for telegram), MOV с меткой полной частоты (fullrate.py).

Эталон выдачи (ролик с дискетами, 25.11.2026): MP4 с брендом mp42, без лишних метаданных, заголовок в начале, H.264 High,
1920×1440, 60 к/с, защита от полос, AAC 48 кГц — его нормально принимают QuickTime, Telegram и Pinterest (через сайт там
только MP4/M4V). MOV с меткой полной частоты — только для 120 к/с: MP4 выше 85 к/с QuickTime играет как слоу-мо.

Проверяется: до 85 к/с — MP4 mp42, выше — MOV с меткой; H.264, уровень ≤ 5.2 и поток пикселей в его пределах;
средний битрейт и пик за любую секунду ≤ 12 Мбит/с; звук AAC есть и не короче видео.

Файл для Telegram (--telegram) — ещё и не больше 60 к/с: в чате Telegram на телефоне 120 к/с с движением во весь кадр
тормозит к концу, а скачанный файл играет плавно; 60 к/с в чате — плавно (проверено 25.11.2026).

usage: python3 kit/check_delivery.py [--telegram] out/deliver/NAME.mov [ещё файлы…]  — код выхода 1, если хоть один не годится
"""
import collections, json, subprocess, sys

MAX_LEVEL = 52                       # H.264 5.2 — предел аппаратного декодера телефона
MAX_MBPS_L52 = 2_073_600              # макроблоков в секунду на уровне 5.2 (ITU-T H.264, табл. A-1)
MAX_BITRATE = 12_000_000             # бит/с: средний и пик за секунду — как у профиля telegram, который играет везде
KEY = 'com.apple.quicktime.full-frame-rate-playback-intent'
SLOWMO_FPS = 85                       # выше — QuickTime играет MP4 как слоу-мо, нужен MOV с меткой


def pixel_rate_ok(w, h, fps):
    return -(-w // 16) * -(-h // 16) * fps <= MAX_MBPS_L52


def probe(path):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', path]))
    pk = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts_time,size',
                                  '-of', 'csv=p=0', path], text=True)
    per_sec = collections.defaultdict(int)
    for line in pk.split():
        t, size = line.split(',')[:2]
        if t != 'N/A': per_sec[int(float(t))] += int(size) * 8
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    num, den = map(int, v['r_frame_rate'].split('/'))
    return {'path': path, 'format': j['format']['format_name'], 'tags': j['format'].get('tags', {}), 'codec': v['codec_name'],
            'level': int(v.get('level', 0)), 'w': v['width'], 'h': v['height'], 'fps': num / den,
            'vdur': float(v.get('duration', j['format']['duration'])), 'adur': float(a['duration']) if a else 0.0,
            'acodec': a['codec_name'] if a else None, 'avg': float(v.get('bit_rate', 0)), 'peak': max(per_sec.values(), default=0)}


def problems(p, telegram=False):
    bad = []
    if telegram and p['fps'] > 61: bad.append(f"{p['fps']:.0f} к/с: для Telegram — 60 к/с, в чате 120 тормозит (deliver.py --for telegram)")
    is_mov, fast = p['path'].lower().endswith('.mov'), p['fps'] > SLOWMO_FPS
    if fast and not is_mov: bad.append(f"{p['fps']:.0f} к/с в MP4: QuickTime играет как слоу-мо — 120 к/с только MOV с меткой (fullrate.py)")
    if fast and is_mov and str(p['tags'].get(KEY)) != '1': bad.append('нет метки полной частоты: python3 kit/fullrate.py')
    if not fast and is_mov: bad.append('до 85 к/с выдаётся MP4: MOV через сайт Pinterest не принимает (эталон — deliver.py --for telegram)')
    if not fast and not is_mov and str(p['tags'].get('major_brand', '')).strip() != 'mp42':
        bad.append(f"MP4 не по эталону: бренд {p['tags'].get('major_brand', '—')}, нужен mp42 (deliver.py --for telegram)")
    if p['codec'] != 'h264': bad.append(f"кодек {p['codec']}, нужен h264")
    if p['level'] > MAX_LEVEL: bad.append(f"уровень {p['level'] / 10:.1f} > 5.2: телефон не тянет — deliver.py --for telegram")
    if not pixel_rate_ok(p['w'], p['h'], round(p['fps'])):
        bad.append(f"{p['w']}×{p['h']} при {p['fps']:.0f} к/с — больше, чем тянет уровень 5.2")
    if p['avg'] > MAX_BITRATE or p['peak'] > MAX_BITRATE * 1.05:
        bad.append(f"битрейт: средний {p['avg'] / 1e6:.1f}, пик за секунду {p['peak'] / 1e6:.1f} Мбит/с > 12")
    if p['acodec'] != 'aac': bad.append('нет звука AAC')
    elif p['adur'] < p['vdur'] - 0.05: bad.append(f"звук короче видео: {p['adur']:.2f} < {p['vdur']:.2f} с")
    return bad


if __name__ == '__main__':
    telegram = '--telegram' in sys.argv
    paths = [a for a in sys.argv[1:] if a != '--telegram']
    if not paths: sys.exit(__doc__)
    failed = 0
    for path in paths:
        p = probe(path); bad = problems(p, telegram)
        print(f"{'ОК  ' if not bad else 'НЕТ '} {path}\n     {p['w']}×{p['h']}, {p['fps']:.0f} к/с, уровень {p['level'] / 10:.1f}, "
              f"битрейт средний {p['avg'] / 1e6:.1f} / пик {p['peak'] / 1e6:.1f} Мбит/с, {p['vdur']:.2f} с")
        for b in bad: print('     ✗', b)
        failed += bool(bad)
    sys.exit(1 if failed else 0)
