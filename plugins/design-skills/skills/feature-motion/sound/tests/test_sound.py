#!/usr/bin/env python3
"""Тесты звукового кита: точность громкости, фильтров, осцилляторов, растяжения и сдвига тона, Доплера,
гранулятора, сборки слоёв, библиотеки и наборов под метки кита.

    python3 tests/test_sound.py          # без pytest
    python3 -m pytest tests/test_sound.py
"""
import os, sys, tempfile
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
import sfx as S, dsp as D, morph as M, mixer as X, library as L, resynth as R, space as P, brief as B, sync as Q, spot as T  # noqa: E402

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



def _test_track(bpm=118, lead=0.37, bars=16, drop=4):
    """Трек с известной разметкой: тихое вступление, дроп на такте drop+1 (бочка, малый, хэт), подложка."""
    import synth as Y
    b = 60/bpm; n = S.N(lead + bars*4*b + 1); y = np.zeros(n)
    kick = S.mono(Y.kick('E1', 0.4)); snare = S.eq(S.noise(0.18, 0, 1)*np.exp(-np.arange(S.N(0.18))/SR/0.04), ('hp', 400))
    hat = S.eq(S.noise(0.05, 0, 2)*np.exp(-np.arange(S.N(0.05))/SR/0.008), ('hp', 6000))
    def put(x, t, g): i = S.N(t); y[i:i+len(x)] += x[:n-i]*g
    for bar in range(bars):
        for k in range(4):
            t = lead + (bar*4 + k)*b
            if bar >= drop:
                if k in (0, 2): put(kick, t, 1.0 if k == 0 else 0.7)
                if k in (1, 3): put(snare, t, 0.5)
                put(hat, t, 0.15); put(hat, t + b/2, 0.1)
            elif k == 0: put(hat, t, 0.05)
    pad = S.mono(Y.pad(('A3', 'C4', 'E4'), bars*4*b))*0.25; y[S.N(lead):S.N(lead)+len(pad)] += pad[:n-S.N(lead)]
    return S.normalize(y, peak_db=-1), lead, b


def test_music_analysis_finds_beats_bars_drop():
    y, lead, b = _test_track(); m = Q.analyze(y)
    assert abs(m['bpm'] - 118) < 1.5 and m['meter'] == 4
    true = lead + np.arange(16*4)*b; est = np.array(m['beats'])
    err = [abs(est - t).min() for t in true[16:]]; assert np.median(err) < 0.02
    d = np.array(m['downbeats']); assert np.median([abs(d - t).min() for t in true[16::4]]) < 0.03
    assert any(abs(x - (lead + 16*b)) < 0.1 for x in m['drops'])


def test_sync_plan_puts_accents_on_grid_within_speed():
    y, lead, b = _test_track(); m = Q.analyze(y)
    cues = [{'name': 'tap', 'at': 1.3}, {'name': 'tap', 'at': 3.4}, {'name': 'hit', 'at': 8.6}, {'name': 'tap', 'at': 10.2},
            {'name': 'success', 'at': 12.3}, {'name': 'type', 'at': 5.0}]
    ks = Q.build_keys(cues, dur=14.0); sy = Q.plan(m, ks, offset='auto')
    W = np.array(sy['warp']); assert (np.diff(W[:, 0]) > 0).all() and (np.diff(W[:, 1]) > 0).all()
    assert all(0.82 - 1e-6 <= s <= 1.22 + 1e-6 for s in sy['speeds'])
    assert all(k['snap'] != 'free' for k in sy['keys'] if k['class'] == 'accent')
    sy2 = Q.plan(m, ks, offset=0.0, pins={'hit': 'drop:1'})
    hit = next(k for k in sy2['keys'] if k['name'] == 'hit'); assert abs(hit['out'] - m['drops'][0]) < 0.01


def test_video_keys_and_retime():
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'a.mp4'); W_, H_, fps = 160, 90, 30
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(fps),
                              '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', src], stdin=subprocess.PIPE)
        for f in range(90):
            t = f/fps; img = np.zeros((H_, W_, 3), np.uint8); img[:] = (40, 40, 60) if t < 2.0 else (90, 30, 30)
            x = int(10 + 80*min(1, max(0, (t - 0.3)/0.6))**2) if t < 2.0 else 90; img[30:60, x:x+20] = 240
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
        keys, dur = Q.video_keys(src)
        assert any(k['name'] == 'cut' and abs(k['t'] - 2.0) < 0.04 for k in keys)
        assert any(k['name'] == 'settle' and abs(k['t'] - 0.9) < 0.04 for k in keys)
        sy = {'warp': [[0, 0], [2.0, 2.4], [3.0, 3.4]]}; out = os.path.join(d, 'b.mp4'); Q.retime_video(src, sy, out)
        k2, d2 = Q.video_keys(out)
        assert abs(d2 - 3.4) < 0.05 and any(k['name'] == 'cut' and abs(k['t'] - 2.4) < 0.05 for k in k2)


def test_saturation_adds_no_low_rumble():
    n = S.N(0.12); x = D.osc(888, 0.12, 'sine', phase0=0)*np.exp(-np.arange(n)/S.N(0.03))*0.8
    low = lambda z: S.db(S.rms(S.eq(S.mono(z), ('lp24', 150)))/S.rms(S.mono(z)))
    for kind in ('tube', 'tanh'):
        assert low(S.saturate(x, 6, kind)) < -30 and low(S.saturate(x, 6, kind)) < low(x) + 3   # до исправления tube: −15 дБ


def test_session_clip_send_and_tilt():
    x = D.osc(1000, 0.1, 'sine')*0.3
    def wet(send):
        s = X.Session(1.0); s.track('a', send={'r': 0}); s.bus('r', rt60=0.8)
        s.clip('a', x, 0.1, anchor='start', send={'r': send} if send else None)
        y, _ = s.render(master_on=False); return S.rms(y[S.N(0.3):])
    assert S.db(wet(6)/wet(0)) > 4 and S.db(wet(-12)/wet(0)) < -8
    nz = np.random.default_rng(3).standard_normal(SR); hl = lambda z: S.db(S.rms(S.eq(z, ('hp24', 4000)))/S.rms(S.eq(z, ('lp24', 200))))
    assert hl(X.shape(nz, {'tilt': 3})) - hl(nz) > 3


def test_series_develop_and_never_repeat():
    b = [T.recipe('build', k, 4) for k in range(4)]; f = [T.recipe('fall', k, 3) for k in range(3)]
    assert all(b[i + 1]['st'] > b[i]['st'] and b[i + 1]['tilt'] > b[i]['tilt'] for i in range(3))
    assert all(f[i + 1]['st'] < f[i]['st'] and f[i + 1]['tilt'] < f[i]['tilt'] for i in range(2))
    assert T.recipe('build', 2, 3, rng=1.0)['st'] == 1.0 and T.recipe('answer', 1, 2)['st'] < 0
    cues = [dict(i=i, name='tap', at=0.5*i, gain=1, conf=0.0, cls='press', gap_prev=0.5, gap_next=0.5, density=2) for i in range(10)]
    spot = dict(fps=60, dur=6.0, vibe=T.vibe(cues, 6.0), cues=cues)
    with tempfile.TemporaryDirectory() as d:
        S.save(os.path.join(d, 'tap.wav'), D.osc(1000, 0.05, 'sine')*np.exp(-np.arange(S.N(0.05))/200))
        pl = T.plan(spot, d)
    assert len(pl['clips']) == 10 and len({(c['st'], c['gain'], c['tilt'], c['attack'], c['send']) for c in pl['clips']}) == 10


def test_spot_measures_motion_and_timing():
    import json, subprocess
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'v.mp4'); W_, H_, fps = 320, 180, 60
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(fps),
                              '-i', '-', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', src], stdin=subprocess.PIPE)
        for f in range(120):
            t = f/fps; img = np.full((H_, W_, 3), 30, np.uint8)
            u = min(1.0, max(0.0, (t - 0.5)/0.3)); x = int(20 + 180*u*u); img[70:110, x:x + 40] = 230   # разгон до упора: стоп в 0,8 с
            if t >= 1.4 - 1e-9: img[20:40, 270:290] = (240, 200, 60)                                    # появление в 1,4 с справа
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
        mo = dict(how='start', target='#box', ease='power2.in', start=0.5, dur=0.3, peak=0.8, arrive=0.79, end=0.8, hard=0.95,
                  over=0, cross=0, box0=[0.06, 0.39, 0.19, 0.61], box1=[0.62, 0.39, 0.75, 0.61])
        cf = os.path.join(d, 'cues.json')
        json.dump([{'name': 'hit', 'at': 0.5, 'gain': 1}, {'name': 'tap', 'at': 1.4, 'gain': 1}, {'name': 'slam', 'at': 0.5, 'gain': 1, 'motion': mo}], open(cf, 'w'))
        spot, pages = T.read(src, cf, os.path.join(d, 'spot'))
        hit, kit = [c for c in spot['cues'] if c['at'] == 0.5]; tap = next(c for c in spot['cues'] if c['name'] == 'tap')
        if hit['name'] != 'hit': hit, kit = kit, hit
        assert abs(hit['stop'] - 0.8) <= 1/fps + 1e-6 and hit['stop_kind'] == 'hard' and 0.5 <= hit['onset'] <= 0.6   # разгон с места виден не сразу
        assert abs(tap['onset'] - 1.4) <= 1/fps + 1e-6 and tap['cx'] > 0.8
        assert kit['source'] == 'kit' and kit['stop'] == 0.79 and abs(kit['cx'] - 0.685) < 0.01 and os.path.exists(pages[0])
        for n in ('hit', 'tap', 'slam'): S.save(os.path.join(d, n + '.wav'), D.osc(200, 0.1, 'sine')*0.5)
        pl = T.plan(spot, d, {'cues': {'2': {'retime': True}}})
        assert any(c['name'] == 'slam' and c['at'] == 0.79 for c in pl['clips'])      # удар — в кадр приземления по просьбе


def test_bed_follows_motion_swells_and_drops():
    fps, dur = 30, 10.0; t = np.arange(int(dur*fps))/fps
    curve = np.where((t > 2) & (t < 4), 1.0, 0.05) + np.where(t > 7.5, 1.0, 0.0)          # движение 2–4 с и финал с 7,5 с
    assert T.move_onsets(curve, fps)[-1] == round(7.5 - 1/fps, 3) or abs(T.move_onsets(curve, fps)[-1] - 7.5) < 0.1
    flash = np.where((t > 5) & (t < 5.2), 1.0, 0.05)
    assert not T.move_onsets(flash, fps)                                                  # вспышка — не движение
    with tempfile.TemporaryDirectory() as d:
        S.save(os.path.join(d, 'hit.wav'), D.osc(200, 0.3, 'sine')*0.5)
        cues = [dict(i=0, name='hit', at=6.0, gain=1, conf=0.0, cls='impact', gap_prev=9, gap_next=9, density=1)]
        spot = dict(fps=fps, dur=dur, vibe=dict(T.vibe(cues, dur), luma=0.2), cues=cues, motion_curve=list(curve), motion_local=list(curve))
        pl = T.plan(spot, d, {'bed': {'src': os.path.join(d, 'hit.wav'), 'drops': [8.0]}})
    bed = next(tr for tr in pl['session']['tracks'] if tr['name'] == 'bed'); g = dict((a, v) for a, v in bed['auto']['gain'])
    assert g[3.0] > g[5.0] + 15                       # движение громче покоя
    assert g[6.0] > g[5.0] + 15 and -0.5 <= g[6.0] <= 0.0   # нарастание в главное событие — до полного уровня фона, не выше
    assert g[7.9] == -60                              # вакуум перед акцентом
    assert g[9.95] < -40                              # затухание в конце


def test_lead_series_first_is_main():
    a, b, c = (T.recipe('lead', k, 3) for k in range(3))
    assert a['gain'] > b['gain'] and a['send'] > b['send'] and a['sat'] > 0 and c['st'] > b['st'] > 0


def test_ref_finds_identical_repeats():
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        click = S.eq(np.random.default_rng(7).standard_normal(S.N(0.04))*np.exp(-np.arange(S.N(0.04))/200), ('hp', 1500))*0.5
        y = np.zeros(S.N(4.0))
        for at, st in ((0.5, 0), (1.5, 0), (2.5, 1.0)):                                # два одинаковых, третий — на тон выше
            z = S.semis(click, st) if st else click; y[S.N(at):S.N(at) + len(z)] += z
        wav, mp4 = os.path.join(d, 'a.wav'), os.path.join(d, 'v.mp4'); S.save(wav, y)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=gray:s=320x180:r=30:d=4', '-i', wav, '-shortest',
                        '-c:v', 'libx264', '-c:a', 'aac', '-b:a', '256k', mp4], check=True)
        r = T.ref(mp4)
    pairs = [(round(a_, 1), round(b_, 1)) for a_, b_ in r['identical_repeats']]
    assert (0.5, 1.5) in pairs and not any(b_ == 2.5 for _, b_ in pairs)


def test_genre_styles_shape_the_mix():
    fps, dur = 30, 8.0; t = np.arange(int(dur*fps))/fps; curve = list(np.where((t > 2) & (t < 4), 1.0, 0.05))
    with tempfile.TemporaryDirectory() as d:
        S.save(os.path.join(d, 'hit.wav'), D.osc(200, 1.0, 'sine')*np.exp(-np.arange(S.N(1.0))/S.N(0.2))*0.5)
        S.save(os.path.join(d, 'pop.wav'), D.osc(900, 0.8, 'sine')*np.exp(-np.arange(S.N(0.8))/S.N(0.15))*0.5)
        cues = [dict(i=0, name='hit', at=3.0, gain=1, conf=0.0, cls='impact', gap_prev=9, gap_next=2, density=1),
                dict(i=1, name='pop', at=5.0, gain=1, conf=0.0, cls='appear', gap_prev=2, gap_next=9, density=1)]
        spot = dict(fps=fps, dur=dur, vibe=dict(T.vibe(cues, dur), luma=0.2), cues=cues, motion_curve=curve, motion_local=curve)
        P = {g: T.plan(spot, d, {'genre': g}) for g in ('custom', 'playful_cartoon', 'luxury', 'cinematic_trailer', 'retro_lofi')}
    tr = lambda g, n: next((x for x in P[g]['session']['tracks'] if x['name'] == n), None)
    assert tr('playful_cartoon', 'bed') is None and tr('custom', 'bed')                                    # игровой — без гула
    assert P['playful_cartoon']['session']['buses']['hero']['gain'] <= P['custom']['session']['buses']['hero']['gain'] - 8   # и сухой
    hit = next(c for c in tr('playful_cartoon', 'hero')['clips'])
    assert hit.get('end') and hit.get('glide', 0) < 0                                                       # коротко, нота вниз
    assert 'spectral_pad' in tr('luxury', 'bed')['clips'][0]['src'] and tr('luxury', 'tail')                # люкс: мерцание и хвосты
    assert 'tape' in tr('retro_lofi', 'bed')['clips'][0]['src']
    assert any(abs(t0 - 3.0) < 0.01 for t0 in P['cinematic_trailer']['layers']['bed']['drops'])              # трейлер: тишина перед ударом


def test_keys_from_any_video():
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'v.mp4'); W_, H_, fps = 320, 180, 30
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(fps),
                              '-i', '-', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', src], stdin=subprocess.PIPE)
        for f in range(90):
            tt = f/fps; img = np.full((H_, W_, 3), 40, np.uint8)
            u = min(1.0, max(0.0, (tt - 1.0)/0.5)); x = int(20 + 200*(1 - (1 - u)**2)); img[60:120, x:x + 60] = 220
            p.stdin.write(img.tobytes())
        p.stdin.close(); p.wait()
        cs = T.keys(src, os.path.join(d, 'cues.json'))
    assert any(c['name'] == 'whoosh' and abs(c['at'] - 1.0) < 0.1 for c in cs)
    assert any(c['name'] == 'pop' and abs(c['at'] - 1.5) < 0.1 for c in cs)


def test_glide_direction():
    x = D.osc(800, 0.3, 'sine', phase0=0)*0.5
    up, down = X.shape(x, {'glide': 4}), X.shape(x, {'glide': -4})
    assert fq(up[:S.N(0.03)]) < 760 and fq(down[:S.N(0.03)]) > 840 and abs(fq(up[S.N(0.15):S.N(0.25)]) - 800) < 20


def test_balance_keeps_bed_under_events():
    fps, dur = 30, 8.0; t = np.arange(int(dur*fps))/fps; curve = list(np.full(len(t), 1.0))           # всё время движение — фон полный
    with tempfile.TemporaryDirectory() as d:
        S.save(os.path.join(d, 'tap.wav'), S.eq(np.random.default_rng(2).standard_normal(S.N(0.05)), ('hp', 2000))*np.exp(-np.arange(S.N(0.05))/150)*0.3)
        cues = [dict(i=k, name='tap', at=1.0 + k, gain=1, conf=0.0, cls='press', gap_prev=1, gap_next=1, density=1) for k in range(6)]
        spot = dict(fps=fps, dur=dur, vibe=dict(T.vibe(cues, dur), luma=0.2), cues=cues, motion_curve=curve, motion_local=curve)
        P_ = T.plan(spot, d, {'bed': {'level': 12}})                                                # фон нарочно на 12 дБ громче
        rep, _ = T.render(P_, os.path.join(d, 'mix.wav'))
    assert rep['balance'].get('bed', 0) < -6                                                         # скилл сам увёл фон вниз



# ── эталон мягкого интерфейса: soft.py против оригиналов ─────────────────────
import json as _json, soft as Z  # noqa: E402
_REF = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'soft_ref.json')))


def test_soft_random_numbers_match_cuelume_js():
    r = D.seeded(3110)
    assert [r(), r(), r()] == _REF['seeded3110']                       # те же числа, что в JS, бит в бит
    assert D.seed_of(_REF['seedOf']['text']) == _REF['seedOf']['value']
    assert np.array_equal(Z._assets()['noise'][:4], _REF['noise4'])


def test_soft_cuelume_matches_its_own_renderer():
    for key, ref in _REF['cuelume'].items():
        theme, cue = key.split('.')
        for ch, side in ((0, 'left'), (1, 'right')):
            y = Z.cue(theme, cue, ch)
            assert len(y) == ref['length']
            assert np.max(np.abs(y[ref['index']] - ref[side])) < 1e-6 * ref['peak'] + 1e-9   # float32 у оригинала


def test_shared_ring_ramp_and_soft_clip():
    t = np.arange(48000) / 48000
    g = D.ring(t, 1.0, 0.01, 0.3)
    assert abs(g[480] - 1) < 1e-3 and abs(20 * np.log10(g[int(0.31 * 48000)]) + 60) < 0.2   # −60 дБ через decay после атаки
    f = D.ramp_exp(400, 100, 0, 1, np.array([0, 0.5, 1]))
    assert np.allclose(f, [400, 200, 100])                              # середина — среднее геометрическое
    y = S.soft_clip(np.linspace(-2, 2, 4001))
    assert np.max(np.abs(y)) <= 1 and np.allclose(S.soft_clip(np.array([0.5])), 0.5)
    w = D.fourier('square', np.cumsum(np.full(4800, 2 * np.pi * 5000 / 48000)), 5000)
    assert np.abs(np.fft.rfft(w))[np.fft.rfftfreq(4800, 1 / 48000) > 24000 - 100].max() < 1e-6 * np.abs(np.fft.rfft(w)).max() + 1e-9


def test_soft_cuelume_emphasis_and_walk_match_its_renderer():
    for key, ref in _REF['variants'].items():
        theme, cue, emphasis, step = key.split('.')
        y = Z.cue(theme, cue, 0, emphasis, int(step))
        assert len(y) == ref['length'] and np.max(np.abs(y[ref['index']] - ref['left'])) < 1e-6 * ref['peak'] + 1e-9
    a, b = Z.render('cuelume.default.tap/subtle/0'), Z.render('cuelume.default.tap/strong/0')
    assert S.peak(a) < S.peak(b)                                        # сильнее — громче


def test_soft_bencho_tones_match_the_engine_in_chrome():
    for name, ref in _REF['bencho'].items():
        y = Z.voices(Z.BENCHO['sounds'][name], ref['sr'])
        assert abs(len(y) - ref['length']) <= 1
        assert np.max(np.abs(y[ref['index']] - ref['value'])) < 2e-4 + 0.005 * ref['peak']    # 16 бит у оригинала


def test_soft_names_and_library_entries():
    import library as L
    assert len(Z.names()) == 86
    cat = L.load_catalog(); soft = {k: e for k, e in cat.items() if e['genre'] == 'soft'}
    assert len(soft) == 86 and all(e['license'] == 'free' and 'MIT' in e['license_note'] for e in soft.values())
    assert all(os.path.exists(os.path.join(L.ROOT, e['file'])) for e in soft.values())


def test_soft_source_in_mixer_and_calm_genre():
    import brief as B
    x = X.load('soft:cuelume.default.tap')
    assert x.ndim == 2 and x.shape[1] == 2 and 0 < S.peak(x) < 1
    ov = B.resolve({'genre': 'product_calm'})['overrides']
    assert ov['tap'] == 'soft:cuelume.default.tap' and ov['success'] == 'soft:cuelume.default.success'



def test_pad_layer_quiet_soft_and_in_place():
    """Фон под движением: пик как задан, до начала тишина, резкости 2,5–6 кГц почти нет."""
    import pad_layer as PL
    from scipy.signal import welch
    mix = np.zeros((int(4.0 * D.SR), 2))
    out = PL.layer(mix, PL.pad(2.0, peak_db=-20), at=1.0)
    assert abs(20 * np.log10(np.abs(out).max()) + 20) < 0.1
    assert np.abs(out[:int(0.99 * D.SR)]).max() == 0
    f, P = welch(out.mean(1), D.SR, nperseg=8192)
    assert 10 * np.log10(P[(f >= 2500) & (f < 6000)].sum() / P[f >= 20].sum()) < -30


def test_soft_master_cuts_sub_and_top_keeps_mid():
    import pad_layer as PL
    t = np.arange(int(2.0 * D.SR)) / D.SR
    lvl = lambda x, hz: 20 * np.log10(np.abs(np.fft.rfft(x[D.SR // 2:-D.SR // 2] * np.hanning(len(x) - D.SR)))[int(hz)] + 1e-12)
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, 'in.wav'), os.path.join(d, 'out.wav')
        x = 0.2 * (np.sin(2 * np.pi * 25 * t) + np.sin(2 * np.pi * 1000 * t) + np.sin(2 * np.pi * 12000 * t))
        S.save(src, np.stack([x, x], 1)); PL.master(src, dst); y = S.load(dst); y = y.mean(1) if y.ndim == 2 else y
        assert lvl(x, 25) - lvl(y, 25) > 15          # саб убран
        assert abs(lvl(x, 1000) - lvl(y, 1000)) < 0.5   # середина не тронута
        assert lvl(x, 12000) - lvl(y, 12000) > 3       # верх приглушён

if __name__ == '__main__':
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith('test_')]
    bad = 0
    for k, fn in tests:
        try: fn(); print('ok  ', k)
        except Exception as e: bad += 1; print('FAIL', k, repr(e)[:200])
    print(f'{len(tests) - bad}/{len(tests)} прошли'); sys.exit(1 if bad else 0)
