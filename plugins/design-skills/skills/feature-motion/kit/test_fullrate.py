#!/usr/bin/env python3
"""Тесты fullrate.py: метка полной частоты в MOV, кадры и звук без изменений.
    python3 kit/test_fullrate.py          # без pytest; нужен ffmpeg
"""
import os, struct, subprocess, sys, tempfile, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fullrate as F  # noqa: E402

KEY = b'com.apple.quicktime.full-frame-rate-playback-intent'


def run(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)


def streams_hash(path):
    """Hash of every decoded video frame and audio packet: equal hashes mean nothing was re-encoded or lost."""
    out = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-map', '0', '-c', 'copy', '-f', 'framemd5', '-'])
    return hashlib.md5(b''.join(l.split(b',')[-1] for l in out.splitlines() if not l.startswith(b'#'))).hexdigest()


def clip(folder, faststart=True):
    src = os.path.join(folder, 'src.mp4')
    run('-f', 'lavfi', '-i', 'testsrc2=size=320x240:rate=120:duration=1', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', *(['-movflags', '+faststart'] if faststart else []), src)
    return src


def top_meta(path):
    """The moov-level meta an iPhone writes: (key found, data type, value)."""
    buf = open(path, 'rb').read()
    moov = next(a for a in F.atoms(buf, 0, len(buf)) if a[0] == b'moov')
    meta = next((a for a in F.atoms(buf, moov[2], moov[3]) if a[0] == b'meta'), None)
    if not meta: return None
    kids = {k: (s, b, e) for k, s, b, e in F.atoms(buf, meta[2], meta[3])}
    keys, ilst = kids[b'keys'], kids[b'ilst']
    item = next(F.atoms(buf, ilst[1], ilst[2]))
    data = next(F.atoms(buf, item[2], item[3]))
    typ = struct.unpack('>I', buf[data[2]:data[2] + 4])[0]
    return KEY in buf[keys[1]:keys[2]], typ, buf[data[2] + 8:data[3]]


def test_tag_is_where_quicktime_reads_it():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'out.mov'); F.fullrate(clip(d), out)
        assert top_meta(out) == (True, 21, b'\x01')                     # an 8-bit integer 1, as macOS writes it


def test_frames_and_sound_are_untouched():
    with tempfile.TemporaryDirectory() as d:
        src = clip(d); out = os.path.join(d, 'out.mov'); F.fullrate(src, out)
        assert streams_hash(src) == streams_hash(out)


def test_moov_after_the_media_still_points_right():
    with tempfile.TemporaryDirectory() as d:                         # without faststart: the offsets must not move
        src = clip(d, faststart=False); out = os.path.join(d, 'out.mov'); F.fullrate(src, out)
        assert streams_hash(src) == streams_hash(out) and top_meta(out)[0]


def test_twice_adds_nothing():
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, 'a.mov'), os.path.join(d, 'b.mov')
        F.fullrate(clip(d), a); F.fullrate(a, b)
        assert open(a, 'rb').read() == open(b, 'rb').read()



def cli(*args): subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fullrate.py'), *args], check=True)


def test_cli_leaves_no_mp4():
    """MP4 не выдаётся: QuickTime играет 120 к/с в MP4 как слоу-мо. После MOV исходный MP4 убран, кадры и звук те же."""
    with tempfile.TemporaryDirectory() as d:
        src = clip(d); before = streams_hash(src)
        cli(src)
        mov = os.path.splitext(src)[0] + '.mov'
        assert not os.path.exists(src) and os.path.exists(mov)
        assert streams_hash(mov) == before


def test_cli_keeps_mp4_on_request():
    with tempfile.TemporaryDirectory() as d:
        src = clip(d); cli(src, '--keep-mp4')
        assert os.path.exists(src) and os.path.exists(os.path.splitext(src)[0] + '.mov')

if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests: t(); print('ok ', t.__name__)
    print(f'{len(tests)} passed')
