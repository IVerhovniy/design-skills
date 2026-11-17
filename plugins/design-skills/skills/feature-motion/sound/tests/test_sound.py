#!/usr/bin/env python3
"""Тесты звукового кита: точность громкости, фильтров, осцилляторов, растяжения и сдвига тона, Доплера,
гранулятора, сборки слоёв, библиотеки и наборов под метки кита.

    python3 tests/test_sound.py          # без pytest
    python3 -m pytest tests/test_sound.py
"""
import os, sys, tempfile
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
import sfx as S, dsp as D, morph as M, mixer as X, library as L, resynth as R, space as P, brief as B  # noqa: E402

SR = S.SR


def fq(x):
    m = S.mono(x); X_ = np.abs(np.fft.rfft(m*np.hanning(len(m)))); return np.fft.rfftfreq(len(m), 1/SR)[np.argmax(X_)]


def clicks_on_saw():
    c = np.zeros(S.N(2)); r = np.random.default_rng(1)
    for t0 in (0.2, 0.7, 1.3): c[S.N(t0):S.N(t0) + 200] = r.standard_normal(200)*np.exp(-np.arange(200)/40)
    return c + 0.05*D.osc(220, 2, 'saw')


def test_lufs_matches_bs1770():
    assert abs(S.lufs(D.osc(1000, 5, 'sine')*0.5) - (-9.02)) < 0.1      # ffmpeg ebur128: −9,0


def test_eq_response():
    r = S.response(('hp', 100))
    assert abs(r[1000]) < 0.2 and r[31] < -18


def test_oscillator_aliasing():
    x = D.osc(3520, 1.0, 'saw', phase0=0); X_ = np.abs(np.fft.rfft(x*np.blackman(len(x)))); f = np.fft.rfftfreq(len(x), 1/SR)
    harm = np.zeros_like(f, bool)
    for k in range(1, 7): harm |= np.abs(f - 3520*k) < 25
    assert S.db(X_[~harm & (f < 20000) & (f > 30)].max()/X_.max()) < -50


def test_ladder_self_oscillates_on_note():
    y = D.ladder(np.r_[1e-2, np.zeros(S.N(1))], 440, 1.05, 1.0)[S.N(0.5):]
    assert abs(fq(y) - 440) < 3 and S.db(S.peak(y)) > -40


def test_stretch_keeps_pitch_and_length():
    x = D.osc(440, 2, 'sine')*0.5
    for f in (0.5, 2, 4):
        y = M.stretch(x, f)
        assert abs(len(y) - len(x)*f) <= 2 and abs(fq(y[S.N(.2):-S.N(.2)]) - 440) < 1
        assert abs(S.rms(y[S.N(.2):-S.N(.2)])/S.rms(x) - 1) < 0.03


def test_stretch_keeps_attacks():
    c = clicks_on_saw()
    assert S.peak(M.stretch(c, 2, mode='pv'))/S.peak(c) > 0.9
    assert S.peak(M.stretch(c, 2, mode='grain'))/S.peak(c) > 0.85


def test_pitch_is_exact_and_length_same():
    x = D.osc(440, 2, 'sine')*0.5
    for st in (-12, 7):
        y = M.pitch(x, st)
        assert len(y) == len(x) and abs(fq(y[S.N(.2):-S.N(.2)]) - 440*2**(st/12)) < 1.5


def test_doppler_physics():
    m = S.mono(D.doppler(D.osc(1000, 4, 'sine'), 4, speed=40, dist=3, start=-80))
    assert abs(fq(m[S.N(0.3):S.N(0.9)]) - 1131) < 8 and abs(fq(m[S.N(3.3):S.N(3.9)]) - 896) < 8


def test_grains_stay_inside_short_source():
    ping = np.zeros(S.N(2)); ping[:S.N(0.1)] = D.osc(3000, 0.1, 'sine')*np.exp(-np.arange(S.N(0.1))/SR/0.03)
    y = R.grain_riser(ping, 2.0, 12); e = S.db(S.env(S.mono(y), 50))
    assert e[S.N(1.8)] > e[S.N(0.2)] + 6                              # райзер растёт, а не затихает


def test_stack_fixes_low_polarity():
    import synth
    a = synth.kick('G1', 0.6); b = -np.roll(a, S.N(0.003))
    _, info = X.stack([dict(src=a, role='full', anchor='start'), dict(src=b, role='full', anchor='start')],
                      drive=0, glue_db=0, space=None, info=True)
    assert info['layers'][1]['polarity'] == -1 and info['layers'][1]['low_gain_db'] > 1


def test_library_catalog_resolves():
    cat = L.load_catalog(); assert len(cat) > 100
    missing = [c for c in cat if not os.path.exists(L.path(c))]
    assert not missing, missing[:5]
    x = L.get(sorted(cat)[0]); assert np.isfinite(x).all() and len(x) > 0


def test_wavetable_keeps_fundamental():
    import library as LL
    y = R.wavetable('toon_voice_warm_05', 'A1', 1.0)
    f0, ap = LL.yin(S.mono(y)); assert abs(f0 - 55) < 1.5


def test_pack_puts_attack_at_start():
    with tempfile.TemporaryDirectory() as d:
        done = X.pack(d, 'calm')
        assert set(done) >= {'tap', 'pop', 'hit', 'success'}
        assert done['whoosh'] == 'none' and not os.path.exists(os.path.join(d, 'whoosh.wav'))   # переходы молчат
        for cue in (c for c, v in done.items() if v != 'none'):
            x = S.load(os.path.join(d, cue + '.wav'))
            assert S.onset(x) < 0.006 and S.true_peak(x) <= -0.9, cue



def test_algorithmic_reverb_decay_is_accurate():
    imp = np.zeros(S.N(0.05)); imp[0] = 1
    for mode, dec in (('room', 0.6), ('hall', 2.0), ('cathedral', 5.0)):
        rt = P.analyze(P.algo(imp, mode, 'now', dec, pre=0, wet=0, dry=False))['rt_500']
        assert abs(rt - dec)/dec < 0.08, (mode, rt)


def test_shimmer_raises_octave():
    bell = D.osc(698.5, 1.5, 'sine')*np.exp(-np.arange(S.N(1.5))/SR/0.6)*0.5
    y = P.space(bell, 'shimmer_octave', dry=False); m = S.mono(y)[S.N(1.5):S.N(3.5)]
    X_ = np.abs(np.fft.rfft(m*np.hanning(len(m)))); f = np.fft.rfftfreq(len(m), 1/SR)
    def e(fr): return X_[(f > fr*0.97) & (f < fr*1.03)].max()
    assert S.db(e(1397)/e(698.5)) > -12                              # октава вверх выросла в хвосте


def test_prepare_ir_removes_direct_sound():
    h = np.zeros(S.N(1.0)); h[S.N(0.01)] = 1.0
    r = np.random.default_rng(0); tail = r.standard_normal(S.N(0.9))*np.exp(-np.arange(S.N(0.9))/SR/0.15)*0.05
    h[S.N(0.03):S.N(0.03) + len(tail)] += tail
    p = P.prepare_ir(h)
    assert p.ndim == 2 and abs(np.sqrt((p**2).sum()/2) - 1) < 1e-6
    assert np.abs(p[:S.N(0.005)]).max() < 0.05*np.abs(p).max()      # пика прямого звука в начале нет


def test_space_presets_run_and_stay_finite():
    x = clicks_on_saw()[:S.N(0.6)]
    for name in ('ui_air', 'plate_dark_70s', 'spring_vintage', 'gated_80s'):
        y = P.space(x, name); assert np.isfinite(y).all() and len(y) >= len(x), name


def test_brief_genre_defaults_and_overrides():
    cfg = B.resolve({'genre': 'product_calm', 'pace': 'fast', 'overrides': {'tap': 'ui_click_warm_01'}})
    assert cfg['overrides']['whoosh'] == 'none' and cfg['overrides']['tap'] == 'ui_click_warm_01'
    assert cfg['buses']['hero'][2]['decay_scale'] == 0.7
    assert B.resolve({'genre': 'promo_energetic'})['overrides']['whoosh'] != 'none'


if __name__ == '__main__':
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_')]
    bad = 0
    for k, fn in tests:
        try: fn(); print('ok  ', k)
        except Exception as e: bad += 1; print('FAIL', k, repr(e)[:200])
    print(f'{len(tests) - bad}/{len(tests)} прошли'); sys.exit(1 if bad else 0)
