#!/usr/bin/env python3
"""gallery.py — галерея обработок одного звука: тональность, тембр, темп, реверсы, пространство, динамика, цепочки.

Все варианты выровнены по громкости (LUFS-M −16), чтобы сравнение было честным: громче не значит лучше.

    python3 gallery.py <код|файл> <папка>
"""
import os, sys
import numpy as np
import sfx as S
import morph as M
import mixer as X


def gallery(src, out):
    x = X.load(src)
    groups = {}

    def put(group, name, y):
        d = os.path.join(out, group); os.makedirs(d, exist_ok=True)
        S.save(os.path.join(d, name + '.wav'), S.normalize(y, lufs=-16, tp=-1))
        groups.setdefault(group, []).append(name)

    put('00_исходник', 'исходник', x)

    g = '01_тональность'
    for st, nm in ((-12, 'минус_октава'), (-7, 'минус_квинта'), (-3, 'минус_3'), (3, 'плюс_3'), (7, 'плюс_квинта'), (12, 'плюс_октава')):
        put(g, f'{st:+d}_{nm}', M.pitch(x, st))
    put(g, '-12_октава_ниже_с_формантами', M.pitch(x, -12, formant=True))   # нота ниже, «размер» прежний
    put(g, '-7_вариспид_ниже_и_длиннее', M.varispeed(x, -7))                # как замедленная лента
    put(g, '+7_вариспид_выше_и_короче', M.varispeed(x, 7))

    g = '02_тембр'
    put(g, 'лоукат_200', S.eq(x, ('hp24', 200)))
    put(g, 'лоукат_600_тонко', S.eq(x, ('hp24', 600)))
    put(g, 'хайкат_4000_мягче', S.eq(x, ('lp24', 4000)))
    put(g, 'хайкат_1200_за_стеной', S.eq(x, ('lp24', 1200)))
    put(g, 'теплее', S.eq(x, ('low', 180, 4), ('high', 6000, -5)))
    put(g, 'ярче_атака', S.eq(x, ('hp', 80), ('peak', 3500, 5, 1.0), ('high', 9000, 4)))
    put(g, 'убрать_картон_350', S.eq(x, ('peak', 350, -6, 1.5)))
    put(g, 'сатурация_мягкая_tanh', S.saturate(x, 8, 'tanh'))
    put(g, 'сатурация_ламповая', S.saturate(x, 12, 'tube'))
    put(g, 'сатурация_жёсткий_клип', S.saturate(x, 14, 'hard'))
    put(g, 'сатурация_параллельная', S.saturate(x, 18, 'tube', mix=0.35))
    put(g, 'лента', S.tape(x, 6))
    put(g, 'эксайтер_воздух', S.exciter(x, 3500, 14, -10))
    put(g, 'лоуфай_телефон', S.lofi(x, 'phone'))
    put(g, 'лоуфай_кассета', S.lofi(x, 'cassette'))
    put(g, 'лоуфай_8бит', S.lofi(x, 'toy'))

    g = '03_темп'
    for f, nm in ((0.5, 'вдвое_быстрее'), (1.5, 'в_1,5_медленнее'), (2, 'вдвое_медленнее'), (4, 'вчетверо_медленнее')):
        put(g, f'x{f}_{nm}', M.stretch(x, f))
    put(g, 'x2_медленнее_без_защиты_атаки', M.stretch(x, 2, protect=0))
    put(g, 'остановка_ленты', M.tape_stop(S.pad(x, max(len(x), S.N(1.2))), None, 0.8))
    put(g, 'разгон_ленты', M.tape_start(x, 0.4))
    put(g, 'заикание_с_ускорением', M.stutter(x, S.onset(x), 0.07, 6, -2, 0, 0.85))

    g = '04_реверс'
    put(g, 'просто_задом_наперёд', S.reverse(x))
    put(g, 'реверс_реверба_втягивает_в_удар', S.swell(x, 1.8, -4)[0])
    rx = S.reverse(x); put(g, 'реверс_в_удар_палиндром', S.crossfade(rx, x, 6, 'lin'))
    sw = S.reverse(S.reverb(x, 2.5, 0, dry=False))
    put(g, 'реверс_хвоста_плюс_сухой_удар', S.mix([(sw, 0, -4), (x, len(sw)/S.SR - 0.005, 0)]))

    g = '05_пространство'
    import space as P
    for nm, label in (('dry', 'сухо'), ('ui_air', 'воздух_интерфейса'), ('small_room', 'маленькая_комната'), ('studio_room', 'студия'),
                      ('chamber_70s', 'камера_70е'), ('hall_80s', 'зал_80е'), ('concert_hall', 'концертный_зал'), ('cathedral', 'собор_5с'),
                      ('sanctuary', 'святилище_6,5с'), ('plate_bright', 'пластина_светлая'), ('plate_dark_70s', 'пластина_тёмная_70е'),
                      ('chorus_space', 'хорус_пространство'), ('random_space', 'случайное_пространство'), ('dirty_hall', 'грязный_зал'),
                      ('shimmer_octave', 'шиммер_октава'), ('shimmer_fifth', 'шиммер_квинта'), ('shimmer_down', 'шиммер_вниз'),
                      ('spring_vintage', 'пружина'), ('gated_80s', 'гейт_80е')):
        put(g, label, P.space(x, nm))
    cat = P.ir_catalog() if P.ir_ready() else {}
    if not cat: print('импульсы реальных мест не скачаны — в галерее их нет (python3 kit/space.py ir-fetch)')
    for q, label in (('bath', 'реальная_ванная'), ('stair', 'реальная_лестница'), ('tunnel long', 'реальный_тоннель'),
                     ('hall 2s', 'реальный_зал'), ('vehicle', 'реальная_машина'), ('home', 'реальная_комната'), ('outdoor', 'реальная_улица')):
        r = P.ir_find(q, 1, cat)
        if r: put(g, f'{label}_{r[0]}', P.space(x, 'ir:' + r[0]))
    put(g, 'преддилей_80мс_звук_впереди', P.space(x, 'hall_80s', pre=0.08))
    put(g, 'только_хвост_без_звука', P.space(x, 'hall_80s', wet=0, dry=False))
    put(g, 'эхо_пингпонг', S.delay(x, 0.22, 0.45, -8))
    put(g, 'слэпбэк_90мс', S.delay(x, 0.09, 0.15, -10, pingpong=False))

    g = '06_динамика'
    put(g, 'компрессия_склейка_2к1', S.comp(x, -22, 2, 30, 150, makeup=3))
    put(g, 'компрессия_давит_8к1_быстрая_атака', S.comp(x, -32, 8, 0.5, 60, makeup=10))
    put(g, 'компрессия_медленная_атака_панч', S.comp(x, -28, 4, 25, 120, makeup=6))
    put(g, 'компрессия_параллельная', S.comp(x, -35, 10, 1, 80, makeup=14, mix=0.4))
    put(g, 'лимитер_громко', S.limit(S.gain(x, 10), -1))
    put(g, 'больше_атаки', S.transient(x, 9, -3))
    put(g, 'меньше_атаки_больше_тела', S.transient(x, -6, 6))
    put(g, 'короче_хвост_гейт', S.gate(x, -30, -40, 1, 80))

    g = '07_цепочки'
    big = M.varispeed(x, -7); big = S.eq(big, ('low', 120, 3)); big = S.saturate(big, 6, 'tube')
    put(g, 'крупнее_ниже_тяжелее_зал', S.reverb(big, 2.4, -11, pre=0.02))
    far = S.eq(x, ('lp24', 2500), ('hp', 150)); put(g, 'дальше', S.reverb(S.gain(far, -6), 2.0, -2, pre=0.01))
    put(g, 'ближе', S.transient(S.eq(x, ('peak', 3000, 3, 1), ('low', 150, 2)), 4, -2))
    put(g, 'из_другой_комнаты', S.reverb(S.eq(x, ('lp24', 800), ('hp', 120)), 0.6, -6))
    put(g, 'по_рации', S.lofi(S.stereo(x), 'radio'))
    put(g, 'призрачный_реверс_и_шиммер', P.space(S.swell(M.pitch(x, -5), 2.5, -2)[0], 'shimmer_octave'))
    return groups


if __name__ == '__main__':
    if len(sys.argv) != 3: print(__doc__); sys.exit()
    gr = gallery(sys.argv[1], sys.argv[2])
    print('→', sys.argv[2], sum(len(v) for v in gr.values()), 'файлов:', ', '.join(f'{k} ({len(v)})' for k, v in gr.items()))
