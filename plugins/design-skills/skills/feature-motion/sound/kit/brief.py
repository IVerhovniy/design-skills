#!/usr/bin/env python3
"""brief.py — звуковой бриф ролика: сначала жанр, потом уточнения с готовыми значениями, затем применение.

Порядок разговора с пользователем (обязательный):
  1. Жанр — первым и отдельным вопросом: `python3 brief.py genres` выводит список.
  2. Уточнения под выбранный жанр — `python3 brief.py ask <жанр>`: подача, темп, звук на переходах, пространство,
     главный удар, музыка, площадка и громкость, свои звуки. У каждого вопроса есть значение по умолчанию из жанра;
     пользователь меняет любое.
  3. Ответы → brief.json → `python3 brief.py apply brief.json <папка sfx>`: собирает звуки под метки кита
     и пишет sound_config.json (пространства шин, громкость, темп) для сведения.

brief.json — только то, что отличается от жанра:
    {"genre": "product_calm", "pace": "fast", "transitions": true, "space_hero": "ir:лестница", "overrides": {"tap": "ui_click_warm_01"}}
"""
import json, os, sys

MOCKUPS = {  # как телефон выглядит в кадре — описание простыми словами для пользователя
    '3d':   ('3D', 'объёмный iPhone 17 Pro Max: поворачивается, наклоняется, видны грани и блики на корпусе. '
             'Для премиальной подачи и «геройских» планов. Рендер дольше'),
    'flat': ('Плоский мокап', 'iPhone 17 спереди, как в Figma: металлическая рамка, чёрное стекло, Dynamic Island. '
             'Ровно и быстро; для длинных сценариев с множеством экранов и крупных наездов на интерфейс'),
}
PHONE_COLORS = {'orange': 'оранжевый', 'silver': 'серебристый', 'deepblue': 'тёмно-синий', 'black': 'чёрный', 'white': 'белый'}

PACES = {'slow': dict(ru='медленный', events=0.6, decay=1.3), 'medium': dict(ru='средний', events=1.0, decay=1.0),
         'fast': dict(ru='быстрый', events=1.6, decay=0.7)}

GENRES = {
    'product_calm': dict(
        mockup='3d', phone_color='silver',
        name='Продуктовый, спокойный', about='интерфейс крупно, премиальная подача, мало событий, как презентации продуктов',
        character='calm', pace='medium', bpm=(80, 100), transitions=False,
        space_ui='ui_air', space_hero='plate_bright', hit='cine_hit_warm_02', success='soft:cuelume.default.success',
        # эталон мягкого интерфейса (soft.py, SOUND_DIRECTION.md §7): cuelume и бесплатные звуки Bencho
        overrides=dict(tap='soft:cuelume.default.tap', pop='soft:cuelume.default.open', type='soft:cuelume.default.type', coins='soft:bencho.paid'),
        music='эмбиент, мягкая электроника, без ударных или с лёгким битом', whoosh='synth:whoosh(dur=1.0, peak=0.55, f_lo=400.0, f_hi=5000.0)', swoosh='ui_swipe_bright_01', lufs=-14),
    'promo_energetic': dict(
        mockup='flat', phone_color='orange',
        name='Промо, энергичный под музыку', about='шоурил, частые смены, удары на долях музыки',
        character='fun', pace='fast', bpm=(100, 125), transitions=True,
        space_ui='small_room', space_hero='hall_80s', hit='recipe:imp_steel_slam', success='toon_success_low_01',
        music='фанк, хип-хоп, грув 99–120 BPM', lufs=-14),
    'cinematic_trailer': dict(
        mockup='3d', phone_color='black',
        name='Кинематографичный, трейлер', about='медленное нагнетание, райзеры, большие удары, раскрытие в финале',
        character='strict', pace='slow', bpm=(60, 90), transitions=True,
        space_ui='hall_80s', space_hero='cathedral', hit='recipe:imp_glass_boom', success='recipe:ui_success_chime',
        reveal='shimmer_octave', music='оркестровые и гибридные трейлерные биты, браамы, пульсация', lufs=-14),
    'tech_strict': dict(
        mockup='flat', phone_color='deepblue',
        name='Технологичный, строгий', about='финтех, B2B, инструменты: точно, сухо, без игривости',
        character='strict', pace='medium', bpm=(90, 110), transitions=False,
        space_ui='ui_air', space_hero='studio_room', hit='recipe:mech_heavy_lock', success='recipe:ui_success_chime',
        music='минимал, тех-хаус, пульсирующая электроника', whoosh='ui_swipe_low_01', swoosh='ui_swipe_bright_01', lufs=-14),
    'playful_cartoon': dict(
        mockup='flat', phone_color='orange',
        name='Игривый, мультяшный', about='детское, игры, весёлые бренды: пружины, бульки, преувеличенные удары',
        character='fun', pace='fast', bpm=(110, 140), transitions=True,
        space_ui='small_room', space_hero='small_room', hit='synth:soft("hit")', success='synth:soft("success")',
        overrides=dict(tap='synth:soft("tap")', pop='synth:soft("pop")', type='synth:soft("type")', coins='synth:soft("coins")', riser='synth:soft("riser")'),
        music='укулеле, свист, весёлый поп, чиптюн', whoosh='synth:soft("whoosh")', swoosh='synth:soft("swoosh")', lufs=-14),
    'luxury': dict(
        mockup='3d', phone_color='silver',
        name='Люкс, фэшн', about='медленно, стекло и колокольчики, длинные светлые хвосты',
        character='calm', pace='slow', bpm=(70, 90), transitions=False,
        space_ui='plate_bright', space_hero='shimmer_octave', hit='cine_hit_warm_02', success='recipe:ui_success_chime',
        overrides=dict(tap='ui_ding_warm_01'), music='неоклассика, эмбиент, дип-хаус', whoosh='synth:whoosh(dur=1.0, peak=0.55, f_lo=400.0, f_hi=5000.0)', swoosh='ui_swipe_bright_01', lufs=-14),
    'retro_lofi': dict(
        mockup='flat', phone_color='white',
        name='Ретро, лоуфай', about='винтаж, плёнка, 70–80-е: зерно, пружина, тёплая узкая полоса',
        character='calm', pace='medium', bpm=(70, 95), transitions=False,
        space_ui='chamber_70s', space_hero='spring_vintage', hit='cine_hit_warm_02', success='toon_success_low_01',
        master='cassette', music='лоуфай-хип-хоп, синт-поп 80-х', whoosh='toon_whoosh_warm_02', swoosh='ui_swipe_low_01', lufs=-14),
    'dark_suspense': dict(
        mockup='3d', phone_color='black',
        name='Тёмный, саспенс', about='безопасность, тайна, хоррор-эстетика: гул, тёмные удары, большие пустые пространства',
        character='strict', pace='slow', bpm=(60, 80), transitions=True,
        space_ui='random_space', space_hero='ir:tunnel long', hit='recipe:imp_dark_hit', success='recipe:ui_success_chime',
        music='дроны, пульс, эмбиент', lufs=-14),
    'custom': dict(
        mockup='flat', phone_color='deepblue',
        name='Свой', about='всё спрашивается явно, значений по умолчанию нет — берутся нейтральные',
        character='calm', pace='medium', bpm=(90, 110), transitions=False,
        space_ui='small_room', space_hero='hall_80s', hit='cine_hit_warm_02', success='recipe:ui_success_chime',
        music='по описанию пользователя', lufs=-14),
}

QUESTIONS = [  # (ключ, вопрос, варианты)
    ('character', 'Подача звука', 'calm — мягко и премиально; fun — живо и с юмором; strict — точно и сухо'),
    ('pace', 'Темп ролика', 'slow — ~0,6 события в секунду, длинные хвосты; medium — ~1; fast — ~1,6, хвосты короче'),
    ('bpm', 'Темп музыки, BPM', 'диапазон или точное число; удары ставятся на доли'),
    ('transitions', 'Звук на переходах и движениях камеры', 'нет (по умолчанию в спокойных жанрах) / да — свиши на переходах'),
    ('space_ui', 'Пространство для звуков интерфейса', 'dry, ui_air, small_room, studio_room, plate_bright, chamber_70s, … или ir:<место>'),
    ('space_hero', 'Пространство для главного удара и финала', 'hall_80s, concert_hall, cathedral, sanctuary, plate_dark_70s, shimmer_octave, spring_vintage, gated_80s, ir:<место>'),
    ('hit', 'Главный удар', 'recipe:imp_steel_slam, recipe:imp_glass_boom, recipe:imp_toon_bonk, recipe:imp_dark_hit, recipe:mech_heavy_lock или код записи'),
    ('mockup', 'Телефон в кадре', ' · '.join(f'{k} — {v[0]}: {v[1]}' for k, v in MOCKUPS.items())),
    ('phone_color', 'Цвет корпуса', ', '.join(f'{k} — {v}' for k, v in PHONE_COLORS.items())),
    ('music', 'Музыка', 'есть файл / нет / стиль для подбора; если есть — подгонять анимацию под трек или трек под анимацию'),
    ('lufs', 'Площадка и громкость', '−14 LUFS — соцсети и сайт; −16 — презентация; −23 — ТВ'),
    ('own_sounds', 'Свои звуки', 'есть записи бренда или голоса — положить в _inbox копии библиотеки'),
]


def genres():
    return [(k, g['name'], g['about']) for k, g in GENRES.items()]


def ask(genre):
    """Уточняющие вопросы с ответами по умолчанию из жанра."""
    g = GENRES[genre]; out = []
    for key, q, opts in QUESTIONS:
        d = g.get(key, '—')
        if key == 'bpm': d = f'{d[0]}–{d[1]}'
        if key == 'pace': d = f"{d} ({PACES[d]['ru']})"
        if key == 'transitions': d = 'да' if d else 'нет'
        if key == 'own_sounds': d = 'нет'
        if key == 'mockup': d = f'{d} ({MOCKUPS[d][0]})'
        if key == 'phone_color': d = f'{d} ({PHONE_COLORS[d]})'
        out.append((key, q, d, opts))
    return out


def resolve(b):
    """Бриф пользователя (только отличия) + жанр → полная конфигурация звука."""
    g = dict(GENRES[b.get('genre', 'custom')]); g.update({k: v for k, v in b.items() if k != 'overrides'})
    ov = dict(GENRES[b.get('genre', 'custom')].get('overrides', {})); ov.update(b.get('overrides', {}))
    pace = PACES[g['pace']]
    if g['transitions']: ov.setdefault('whoosh', g.get('whoosh', 'cine_whoosh_mid_01')); ov.setdefault('swoosh', g.get('swoosh', 'ui_swipe_bright_01'))
    else: ov.setdefault('whoosh', 'none'); ov.setdefault('swoosh', 'none')
    ov.setdefault('hit', g['hit']); ov.setdefault('success', g['success'])
    def sp(name, wet):                                                 # длина хвоста — по темпу ролика
        return [name, wet, {'decay_scale': pace['decay']}]
    return dict(genre=b.get('genre', 'custom'), character=g['character'], pace=g['pace'], events_per_s=pace['events'],
                bpm=g['bpm'], transitions=g['transitions'], overrides=ov, lufs=g['lufs'], music=g['music'],
                buses={'ui': sp(g['space_ui'], -16), 'hero': sp(g['space_hero'], -11)},
                reveal=g.get('reveal'), master=g.get('master'), mockup=g['mockup'], phone_color=g['phone_color'])


def apply(brief_path, sfx_dir):
    import mixer as X
    b = json.load(open(brief_path)); cfg = resolve(b)
    done = X.pack(sfx_dir, cfg['character'], cfg['overrides'])
    out = os.path.join(os.path.dirname(os.path.abspath(brief_path)), 'sound_config.json')
    json.dump(dict(cfg, pack=done), open(out, 'w'), ensure_ascii=False, indent=1)
    return cfg, done, out


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'genres':
        for k, n, ab in genres(): print(f'{k:18} {n} — {ab}')
    elif len(a) == 2 and a[0] == 'ask':
        print(f"Жанр: {GENRES[a[1]]['name']}. Уточнения (в скобках — по умолчанию, можно менять любое):")
        for i, (k, q, d, o) in enumerate(ask(a[1]), 1): print(f'{i}. {q} [{d}] — {o}')
    elif len(a) == 3 and a[0] == 'apply':
        cfg, done, out = apply(a[1], a[2])
        print(f"жанр {cfg['genre']}, подача {cfg['character']}, темп {cfg['pace']}, переходы {'со звуком' if cfg['transitions'] else 'без звука'}")
        for cue, src in done.items(): print(f'  {cue:8} ← {src}')
        print('шины пространства:', cfg['buses'], '→', out)
    else:
        print(__doc__)
