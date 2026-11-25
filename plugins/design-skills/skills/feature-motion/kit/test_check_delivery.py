#!/usr/bin/env python3
"""Тесты check_delivery.py: файл для просмотра и отправки играет на телефоне.
    python3 kit/test_check_delivery.py          # без pytest; нужен ffmpeg
"""
import os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_delivery as C  # noqa: E402
import fullrate as F  # noqa: E402


def clip(folder, name, level='5.2', rate='2M', noise=False, w=320, h=240):
    src = os.path.join(folder, name)
    video = f'testsrc2=size={w}x{h}:rate=120:duration=2' + (',noise=alls=100:allf=t' if noise else '')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', video, '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-level', level, '-b:v', rate, '-maxrate', rate, '-bufsize', rate,
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', src], check=True)
    return src


def tagged_mov(folder, **kw):
    mp4 = clip(folder, 'c.mp4', **kw); mov = os.path.join(folder, 'c.mov'); F.fullrate(mp4, mov); return mov


def reasons(path): return ' '.join(C.problems(C.probe(path)))


def test_phone_ready_mov_passes():
    with tempfile.TemporaryDirectory() as d:
        assert C.problems(C.probe(tagged_mov(d))) == []


def test_level_6_is_refused():
    with tempfile.TemporaryDirectory() as d:
        assert 'уровень' in reasons(tagged_mov(d, level='6.0'))


def test_mp4_is_refused():
    with tempfile.TemporaryDirectory() as d:
        assert 'MOV' in reasons(clip(d, 'c.mp4'))


def test_bitrate_peak_is_refused():
    with tempfile.TemporaryDirectory() as d:
        assert 'битрейт' in reasons(tagged_mov(d, rate='30M', noise=True, w=1280, h=960))


def test_pixel_rate_of_level_5_2():
    assert C.pixel_rate_ok(1920, 1440, 120) and C.pixel_rate_ok(3840, 2160, 60)
    assert not C.pixel_rate_ok(2880, 2160, 120)      # 746 Мпикс/с — уровень 6.0, телефон не тянет


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests: t(); print('ok ', t.__name__)
    print(f'{len(tests)} passed')
