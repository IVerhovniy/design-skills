#!/usr/bin/env python3
"""Тесты deliver.py: две выдачи — telegram (60 к/с, без зерна) и phone120 (120 к/с, уровень 5.2).
    python3 kit/test_deliver.py          # без pytest; нужен ffmpeg
"""
import json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deliver as V  # noqa: E402


def master(folder):
    src = os.path.join(folder, 'master.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=640x480:rate=120:duration=1', '-f', 'lavfi',
                    '-i', 'sine=frequency=440:duration=1', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', src], check=True)
    return src


def video(path):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', '-select_streams', 'v:0', path]))
    s = j['streams'][0]; n, d = map(int, s['r_frame_rate'].split('/'))
    return round(n / d), int(s['level']), int(s.get('nb_frames', 0))


def brand(path):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', path]))
    return j['format'].get('tags', {}).get('major_brand', '').strip()


def test_telegram_is_60_fps():
    with tempfile.TemporaryDirectory() as d:
        out, _ = V.encode(master(d), os.path.join(d, 't.mp4'), 'telegram')
        fps, level, frames = video(out)
        assert fps == 60 and frames == 60 and brand(out) == 'mp42'   # эталон выдачи: MP4 mp42, 60 к/с


def test_phone120_keeps_120_fps_level_5_2():
    with tempfile.TemporaryDirectory() as d:
        out, _ = V.encode(master(d), os.path.join(d, 'p.mp4'), 'phone120')
        fps, level, frames = video(out)
        assert fps == 120 and level <= 52 and frames == 120


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests: t(); print('ok ', t.__name__)
    print(f'{len(tests)} passed')
