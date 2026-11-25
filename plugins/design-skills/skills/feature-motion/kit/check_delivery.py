#!/usr/bin/env python3
"""check_delivery.py — проверка файла перед выдачей: он должен играть на телефоне. Без «ОК» файл не отдаётся (§7.2а).

Ролик с дискетами, 25.11.2026: мастер 2880×2160 при 120 к/с — H.264 уровня 6.0 (746 Мпикс/с). Аппаратный декодер
телефона тянет уровень 5.2 (до 531 Мпикс/с); выше — программное декодирование не успевает: пропадает звук, кадры
слипаются, к концу хуже. Работал файл 1920×1440 при 120 к/с, уровень 5.2, пики битрейта ≤ 12 Мбит/с
(deliver.py --for telegram), MOV с меткой полной частоты (fullrate.py).

Проверяется: контейнер MOV и метка полной частоты; H.264, уровень ≤ 5.2 и поток пикселей в его пределах;
средний битрейт и пик за любую секунду ≤ 12 Мбит/с; звук AAC есть и не короче видео.

usage: python3 kit/check_delivery.py out/deliver/NAME.mov [ещё файлы…]     — код выхода 1, если хоть один не годится
"""
import collections, json, subprocess, sys

MAX_LEVEL = 52                       # H.264 5.2 — предел аппаратного декодера телефона
MAX_MBPS_L52 = 2_073_600              # макроблоков в секунду на уровне 5.2 (ITU-T H.264, табл. A-1)
MAX_BITRATE = 12_000_000             # бит/с: средний и пик за секунду — как у профиля telegram, который играет везде
KEY = 'com.apple.quicktime.full-frame-rate-playback-intent'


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


def problems(p):
    bad = []
    if not p['path'].lower().endswith('.mov') or 'mov' not in p['format']: bad.append('контейнер не MOV: MP4 не выдаётся')
    if str(p['tags'].get(KEY)) != '1': bad.append('нет метки полной частоты: python3 kit/fullrate.py')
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
    if len(sys.argv) < 2: sys.exit(__doc__)
    failed = 0
    for path in sys.argv[1:]:
        p = probe(path); bad = problems(p)
        print(f"{'ОК  ' if not bad else 'НЕТ '} {path}\n     {p['w']}×{p['h']}, {p['fps']:.0f} к/с, уровень {p['level'] / 10:.1f}, "
              f"битрейт средний {p['avg'] / 1e6:.1f} / пик {p['peak'] / 1e6:.1f} Мбит/с, {p['vdur']:.2f} с")
        for b in bad: print('     ✗', b)
        failed += bool(bad)
    sys.exit(1 if failed else 0)
