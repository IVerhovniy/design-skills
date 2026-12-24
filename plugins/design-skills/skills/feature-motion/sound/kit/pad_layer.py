#!/usr/bin/env python3
"""pad_layer.py — тихий фон под долгое плавное движение и мягкий мастер (ролик с дискетами, 25.11.2026).

pad    — тёплый пэд из гранул тональной записи под рассматривание, медленный поворот, парение. Роли спотинга
         выводят любое событие на уровень интерфейса (−10 дБFS), а фону нужно на 15–20 дБ тише событий, поэтому
         пэд кладётся отдельной дорожкой поверх микса спотинга. Громкость дышит со скоростью движения: путь с ровным
         темпом и временем sine.inOut — скорость ∝ sin(π·t/T). Верх срезан: резкости у фона быть не должно.
master — мягкий мастер на весь микс: саб убран (high-pass 55 Гц, 24 дБ/окт), верх чуть приглушён (полка −3 дБ
         от 6 кГц, срез выше 14 кГц). Пользователь: «резануть верха чуть-чуть… проконтролируй саб-бас» → «щас лучше».

usage: python3 pad_layer.py pad spot/mix.wav spot/mix_pad.wav --at 0.4 --dur 6.5 [--chord A2,E3,G3,C4]
                                 [--src cine_knock_warm_01] [--peak -20]
       python3 pad_layer.py master spot/mix_pad.wav spot/mix_final.wav
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfiltfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resynth as R  # noqa: E402
import sfx as S  # noqa: E402
from dsp import SR  # noqa: E402

CHORD = ('A2', 'E3', 'G3', 'C4')     # Am7 в низком регистре — тепло, без мелодии
SOURCE = 'cine_knock_warm_01'        # мягкий тональный стук с длинным хвостом
PEAK_DB = -20.0                      # ~18 дБ ниже событий: в мастере их пики около −1,7 дБFS
BAND = (80, 2200)                    # без саба и без резкости 2,5–6 кГц
TAIL = 0.6                           # с: пэд гаснет после движения, до следующего события
MASTER_AF = 'highpass=f=55:poles=2,highpass=f=55:poles=2,highshelf=f=6000:g=-3,lowpass=f=14000:poles=2'


def envelope(n, dur, tail=TAIL):
    t = np.arange(n) / SR
    speed = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
    fade_in = np.clip(t / 1.0, 0, 1) ** 2
    fade_out = np.clip((dur + tail - t) / (tail + 1.0), 0, 1) ** 1.5
    return (0.35 + 0.65 * speed) * fade_in * fade_out


def pad(dur, chord=CHORD, src=SOURCE, peak_db=PEAK_DB):
    y = R.grain_pad(src, chord_=chord, dur=dur + TAIL, bright=0.35)
    y = y if y.ndim == 2 else np.stack([y, y], 1)
    y = sosfiltfilt(butter(2, BAND, 'band', fs=SR, output='sos'), y, axis=0)
    y = y * envelope(len(y), dur)[:, None]
    return y * 10 ** (peak_db / 20) / (np.abs(y).max() + 1e-12)


def layer(mix, y, at):
    mix = (mix if mix.ndim == 2 else np.stack([mix, mix], 1)).copy()
    s = int(at * SR); e = min(len(mix), s + len(y))
    mix[s:e] += y[:e - s]
    peak = 20 * np.log10(np.abs(mix).max() + 1e-12)
    assert peak < -0.5, f'перегруз после пэда: {peak:.1f} дБFS'
    return mix


def master(src, dst):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', MASTER_AF, '-c:a', 'pcm_s24le', dst], check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['pad', 'master']); ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--at', type=float, default=0.4); ap.add_argument('--dur', type=float, default=6.5)
    ap.add_argument('--chord', default=','.join(CHORD)); ap.add_argument('--src-sound', dest='sound', default=SOURCE)
    ap.add_argument('--peak', type=float, default=PEAK_DB)
    a = ap.parse_args()
    if a.cmd == 'master':
        master(a.src, a.dst); print('мягкий мастер →', a.dst)
    else:
        y = pad(a.dur, tuple(a.chord.split(',')), a.sound, a.peak)
        S.save(a.dst, layer(S.load(a.src), y, a.at))
        print(f'пэд {a.at:.1f}–{a.at + a.dur + TAIL:.1f} с, пик {a.peak:.0f} дБFS → {a.dst}')
