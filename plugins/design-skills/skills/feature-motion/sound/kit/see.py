#!/usr/bin/env python3
"""see.py — посмотреть звук: спектрограмма, форма волны, лист сравнения, сводка по полосам.

Агент не слышит, но видит картинку. Любой синтез и любую сборку сравнивай со спектрограммой
хорошей записи той же роли из библиотеки, прежде чем показывать пользователю.

    python3 see.py <file|code> [...] -o sheet.png     лист: волна + спектрограмма (лог. частоты) для каждого
    python3 see.py bands <file|code> [...]            баланс полос, crest, LUFS, TP, моно-совместимость низа

Модуль:  see.sheet([x, 'cine_boom_sub_02'], 'out.png', labels=['мой', 'эталон'])
"""
import os, subprocess, sys, tempfile
import numpy as np
import sfx as S


def _src(v, tmp):
    if isinstance(v, np.ndarray):
        p = os.path.join(tmp, f'a{id(v)}.wav'); S.save(p, S.normalize(v, peak_db=-1, tp=None)); return p
    if os.path.exists(v): return v
    import library as L
    return L.path(v)


FONTS = ('/System/Library/Fonts/Supplemental/Arial.ttf', '/Library/Fonts/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf', '/usr/share/fonts/TTF/DejaVuSans.ttf')


def font_opt():
    """Шрифт для подписей ffmpeg drawtext явным путём: без него ffmpeg без fontconfig молча не пишет текст."""
    f = next((f for f in FONTS if os.path.exists(f)), None)
    return f":fontfile='{f}'" if f else ''


def _run(*a):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-800:])


def sheet(items, out, labels=None, w=1400, h_spec=300, h_wave=90, fmax=20000, drange=90):
    """Лист: для каждого звука — подпись, волна и спектрограмма в лог. шкале частот (20 Гц – fmax)."""
    labels = labels or [i if isinstance(i, str) else f'#{k+1}' for k, i in enumerate(items)]
    with tempfile.TemporaryDirectory() as tmp:
        rows = []
        for k, (it, lab) in enumerate(zip(items, labels)):
            p = _src(it, tmp); sp, wv, row = (os.path.join(tmp, f'{k}{s}.png') for s in ('s', 'w', 'r'))
            _run('-i', p, '-lavfi', f'showspectrumpic=s={w-200}x{h_spec}:legend=1:fscale=log:scale=log:color=intensity:'
                 f'drange={drange}:start=20:stop={fmax}', sp)
            _run('-i', p, '-lavfi', f'aformat=channel_layouts=mono,showwavespic=s={w}x{h_wave}:colors=0x5ad1ff:scale=sqrt', wv)
            txt = lab.replace(':', r'\:').replace("'", '')
            _run('-i', sp, '-i', wv, '-filter_complex',
                 f"[0]scale={w}:-1[s];[1][s]vstack,pad=iw:ih+34:0:34:color=0x111111,"
                 f"drawtext=text='{txt}':x=12:y=8:fontsize=20:fontcolor=white{font_opt()}", row)
            rows.append(row)
        if len(rows) == 1: os.replace(rows[0], out)
        else: _run(*sum((['-i', r] for r in rows), []), '-filter_complex', f'vstack=inputs={len(rows)}', out)
    return out


BANDS = [('саб', 20, 60), ('низ', 60, 150), ('тело', 150, 500), ('середина', 500, 2000),
         ('атака', 2000, 5000), ('присутствие', 5000, 10000), ('воздух', 10000, 20000)]


def bands(x):
    """Энергия по полосам (доля в дБ от общей), crest factor, LUFS-M, TP, корреляция каналов ниже 150 Гц."""
    m = S.mono(x); X = np.abs(np.fft.rfft(m))**2; f = np.fft.rfftfreq(len(m), 1/S.SR); tot = X.sum() + 1e-20
    out = {name: round(float(10*np.log10(X[(f >= lo) & (f < hi)].sum()/tot + 1e-12)), 1) for name, lo, hi in BANDS}
    out['crest_db'] = round(float(S.db(S.peak(m)) - S.db(S.rms(m))), 1)
    out['lufs_m'] = round(S.lufs_m(x), 1); out['tp'] = round(S.true_peak(x), 1)
    if x.ndim == 2:
        lo = S.eq(x, ('lp24', 150)); a, b = lo[:, 0], lo[:, 1]
        out['low_corr'] = round(float(np.dot(a, b)/(np.linalg.norm(a)*np.linalg.norm(b) + 1e-12)), 2)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit()
    if a[0] == 'bands':
        import library as L
        for v in a[1:]:
            print(v, bands(S.load(v if os.path.exists(v) else L.path(v))))
    else:
        out = a[a.index('-o')+1] if '-o' in a else 'sheet.png'
        items = [v for i, v in enumerate(a) if v != '-o' and (i == 0 or a[i-1] != '-o')]
        print('→', sheet(items, out))
