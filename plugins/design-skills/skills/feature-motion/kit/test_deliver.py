#!/usr/bin/env python3
"""Тесты deliver.py: профиль small укладывается в порог веса и не портит ролик сверх нужного.
    python3 kit/test_deliver.py           # без pytest; нужен ffmpeg
"""
import os, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deliver as D  # noqa: E402

SIDE = 640


def clip(folder, noise, fps=30, sound=False, size='640x480', seconds=2):
    src = os.path.join(folder, 'src.mp4')
    tone = ['-f', 'lavfi', '-i', 'sine=frequency=440:duration=2', '-c:a', 'aac'] if sound else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=size={size}:rate={fps}:duration={seconds}', *tone,
                    '-vf', f'noise=alls={noise}:allf=t', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '10', src], check=True)
    return src


def shrink(limit, **kw):
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'out.mp4')
        _, size = D.encode_small(clip(tmp, **kw), out, limit, SIDE)
        frames = int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries',
                                              'stream=nb_read_packets', '-of', 'csv=p=0', out]))
        return dict(bytes=os.path.getsize(out), size=size, frames=frames, fps=D.probe(out)[2], sound=D.has_audio(out))


def test_over_limit_is_squeezed_at_full_size():
    free = shrink(10**9, noise=20)
    limit = free['bytes']//2
    r = shrink(limit, noise=20)
    assert free['bytes'] > limit >= r['bytes'] > limit*.7, (free, r)
    assert r['size'] == (640, 480) and r['frames'] == 60 and not r['sound'], r


def test_tight_limit_is_met_and_used():
    """Недобранный вес — потерянная чёткость, а отказ там, где ролик влезает, — лишний."""
    limit = shrink(10**9, noise=20)['bytes']//5
    r = shrink(limit, noise=20)
    assert limit >= r['bytes'] > limit*.9, (limit, r)


def test_light_clip_is_not_inflated():
    r = shrink(5_000_000, noise=0)
    assert r['bytes'] < 2_500_000 and r['size'] == (640, 480), r


def test_too_heavy_clip_keeps_its_frame():
    limit = shrink(10**9, noise=60)['bytes']//6
    r = shrink(limit, noise=60)
    assert r['bytes'] <= limit and r['size'] == (640, 480) and r['frames'] == 60, r


def test_sound_stays_and_counts_in_the_limit():
    r = shrink(250_000, noise=20, sound=True)
    assert r['bytes'] <= 250_000 and r['sound'], r


def test_rate_is_capped_at_60():
    r = shrink(5_000_000, noise=0, fps=120)
    assert r['fps'] == 60 and r['frames'] == 120, r


def test_starts_at_zero_even_if_player_ignores_edit_list():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'out.mp4')
        D.encode_small(clip(tmp, noise=20), out, 5_000_000, SIDE)
        first = subprocess.check_output(['ffprobe', '-v', 'error', '-ignore_editlist', '1', '-select_streams', 'v', '-read_intervals', '%+#1',
                                         '-show_entries', 'packet=pts_time', '-of', 'csv=p=0', out], text=True).strip().strip(',')
        assert float(first) == 0, f'первый кадр в {first} с: на повторе ролик зависнет'


def test_late_player_can_skip_frames():
    """B-кадры на месте: с ними картинка чище при том же весе. От лагов в Telegram они не спасают (§7.6б)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'out.mp4')
        D.encode_small(clip(tmp, noise=0), out, 5_000_000, SIDE)
        kept = subprocess.run(['ffmpeg', '-v', 'error', '-skip_frame', 'noref', '-i', out, '-fps_mode', 'passthrough', '-f', 'framemd5', '-'],
                              capture_output=True, text=True, check=True).stdout
        kept = sum(not line.startswith('#') for line in kept.splitlines())
        assert 0 < kept <= 60*.7, f'без пропускаемых остаётся {kept} кадров из 60'


def test_heavy_master_becomes_a_file_phones_can_play():
    with tempfile.TemporaryDirectory() as tmp:
        src = clip(tmp, noise=0, fps=120, size='2880x2160', seconds=.2)
        row = D.deliver(src, ['small'], tmp, seconds=0, frame=(2880, 2160))[0]
        head = subprocess.run(['ffmpeg', '-v', 'trace', '-i', row['file'], '-frames:v', '1', '-c', 'copy', '-bsf:v', 'trace_headers', '-f', 'null', '-'],
                              capture_output=True, text=True).stderr
        field = lambda name: int(next(line for line in head.splitlines() if name in line).split()[-1])
        assert row['res'] == '2048×1536' and field('level_idc') <= 51 and field('max_num_ref_frames') <= 4, (row, field('level_idc'))


def test_telegram_profile_plays_in_the_chat():
    with tempfile.TemporaryDirectory() as tmp:
        src, out = clip(tmp, noise=0, fps=120, size='2880x2160', seconds=.2), os.path.join(tmp, 'out.mp4')
        D.encode(src, out, 'telegram')
        level = int(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=level', '-of', 'csv=p=0', out]))
        assert D.probe(out)[:3] == (2048, 1536, 60) and level <= 51, (D.probe(out), level)


def test_level_above_51_is_not_delivered():
    with tempfile.TemporaryDirectory() as tmp:
        src = clip(tmp, noise=0, fps=120, size='2880x2160', seconds=.2)      # такой файл сам по себе — уровень 6.0
        try: D.summary(src, src, (2880, 2160))
        except SystemExit as e: assert '6.0' in str(e), e
        else: raise AssertionError('файл уровня 6.0 прошёл выдачу')


def refuses(**kw):
    try: D.deliver(seconds=0, **kw)
    except SystemExit as e: return str(e)
    raise AssertionError('принял неверный кадр')


def test_frame_of_the_brief_is_the_law():
    with tempfile.TemporaryDirectory() as tmp:
        src = clip(tmp, noise=0)                                             # мастер 640×480
        assert '640×480' in refuses(src=src, profiles=['small'], out_dir=tmp, frame=(800, 600))      # мастер мельче брифа
        assert '640×480' in refuses(src=src, profiles=['small'], out_dir=tmp, frame=(480, 640))      # не та ориентация
        assert '--frame' in refuses(src=src, profiles=['small'], out_dir=tmp)                        # кадр не назван
        row = D.deliver(src, ['small'], tmp, seconds=0, frame=(320, 240))[0]                         # мастер 2× — выдача по брифу
        assert row['res'] == '320×240' and 'без звука' in row['note'], row


if __name__ == '__main__':
    bad = 0
    for name, fn in [(n, f) for n, f in globals().items() if n.startswith('test_')]:
        try: fn(); print('ok  ', name)
        except Exception as e: bad += 1; print('FAIL', name, repr(e)[:300])
    sys.exit(bool(bad))
