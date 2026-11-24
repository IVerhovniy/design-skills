#!/usr/bin/env python3
"""fullrate.py — the final video as a MOV that QuickTime plays at its full frame rate (§7.2а).

QuickTime Player plays the middle of any clip above ~85 fps in slow motion (measured: 5 s at 120 fps → 14.3 s, 18.4 s → 55.7 s)
unless the movie carries the key com.apple.quicktime.full-frame-rate-playback-intent = 1, which an iPhone writes since iOS 18.
QuickTime reads that key only in a MOV, as an integer in moov/meta. ffmpeg writes such keys as text in udta/meta, and
QuickTime ignores them there. So: remux to MOV without re-encoding, then add that meta and move the media offsets by its size.
Frames and sound stay bit for bit the same. Works anywhere Python and ffmpeg run, no macOS needed.

MP4 is never handed out: in QuickTime it plays 120 fps as slow motion (the clip runs about twice as long). So after the MOV
is written the source MP4 is removed; --keep-mp4 keeps it for debugging.

usage: python3 kit/fullrate.py out/final.mp4 [out/final.mov] [--keep-mp4]"""
import os, shutil, struct, subprocess, sys, tempfile

KEY = b'com.apple.quicktime.full-frame-rate-playback-intent'
CONTAINERS = {b'moov', b'trak', b'mdia', b'minf', b'stbl', b'edts', b'udta'}


def atoms(buf, start, end):
    """(kind, start, body, end) of each atom in buf[start:end]."""
    i = start
    while i + 8 <= end:
        size, kind = struct.unpack('>I4s', buf[i:i + 8]); head = 8
        if size == 1: size = struct.unpack('>Q', buf[i + 8:i + 16])[0]; head = 16
        elif size == 0: size = end - i
        yield kind, i, i + head, i + size
        i += size


def box(kind, payload): return struct.pack('>I4s', 8 + len(payload), kind) + payload


def meta_box():
    """moov/meta as macOS writes it: handler mdta, one key, its value the 8-bit integer 1 (well-known type 21)."""
    hdlr = box(b'hdlr', bytes(8) + b'mdta' + bytes(14))
    keys = box(b'keys', struct.pack('>II', 0, 1) + struct.pack('>I4s', 8 + len(KEY), b'mdta') + KEY)
    ilst = box(b'ilst', box(struct.pack('>I', 1), box(b'data', struct.pack('>II', 21, 0) + b'\x01')))   # item 1 = key 1
    return box(b'meta', hdlr + keys + ilst)


def has_key(buf, moov):
    return any(k == b'meta' and KEY in buf[b:e] for k, _, b, e in atoms(buf, moov[2], moov[3]))


def shift_offsets(moov, delta):
    """Moves every chunk offset (stco, co64) of a moov atom by delta: the media now sits that much further on."""
    def walk(start, end):
        for kind, _, body, stop in atoms(moov, start, end):
            if kind in CONTAINERS: walk(body, stop)
            elif kind in (b'stco', b'co64'):
                n = struct.unpack('>I', moov[body + 4:body + 8])[0]; w, f = (4, '>I') if kind == b'stco' else (8, '>Q')
                for k in range(n):
                    p = body + 8 + k * w; v = struct.unpack(f, moov[p:p + w])[0] + delta
                    assert w == 8 or v < 2 ** 32, 'over 4 GB: remux with co64'
                    moov[p:p + w] = struct.pack(f, v)
    walk(8, len(moov))


def fullrate(src, dst):
    buf = open(src, 'rb').read()
    moov = next(a for a in atoms(buf, 0, len(buf)) if a[0] == b'moov')
    if src.lower().endswith('.mov') and has_key(buf, moov):         # already tagged: nothing to do
        if os.path.abspath(src) != os.path.abspath(dst): shutil.copyfile(src, dst)
        return dst
    with tempfile.TemporaryDirectory() as d:
        mov = os.path.join(d, 'remux.mov')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0', '-c', 'copy', '-f', 'mov', '-movflags', '+faststart', mov],
                       check=True)
        buf = open(mov, 'rb').read()
    top = list(atoms(buf, 0, len(buf)))
    moov = next(a for a in top if a[0] == b'moov')
    assert moov[2] - moov[1] == 8, 'a 64-bit moov header is not expected here'
    m, extra = bytearray(buf[moov[1]:moov[3]]), meta_box()
    m += extra; m[0:4] = struct.pack('>I', len(m))
    if any(k == b'mdat' and s > moov[1] for k, s, _, _ in top): shift_offsets(m, len(extra))
    open(dst, 'wb').write(buf[:moov[1]] + bytes(m) + buf[moov[3]:])
    return dst


if __name__ == '__main__':
    keep = '--keep-mp4' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--keep-mp4']
    if not args: sys.exit(__doc__)
    src = args[0]; dst = args[1] if len(args) > 1 else os.path.splitext(src)[0] + '.mov'
    fullrate(src, dst)
    if not keep and src.lower().endswith('.mp4') and os.path.abspath(src) != os.path.abspath(dst) and os.path.getsize(dst) > 0:
        os.remove(src)
    print('→', dst)
