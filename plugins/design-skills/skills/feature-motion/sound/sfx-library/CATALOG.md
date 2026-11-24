# Каталог звуков

Файл собирает `python3 kit/library.py scan`, руками не править: правки тегов вносить в `catalog.json`, затем `python3 kit/library.py md`.

Кодовое имя: `<жанр>_<роль>_<тембр>_<NN>`. Поиск: `python3 kit/library.py find удар низкий хвост`.

| Жанр | Что внутри | Звуков |
|---|---|---|
| `ui` | интерфейс: клики, тапы, пинги, поп | 13 |
| `toon` | мультяшное и игровое: пружины, бульки, голоса, смешные удары | 39 |
| `cine` | кино и трейлер: удары, бумы, взрывы, райзеры, свеллы, пролёты | 66 |
| `dark` | хоррор и саспенс: тёмные удары, фоны, сердцебиение | 8 |
| `mech` | механика и оружие: затворы, сборка, металл | 37 |
| `soft` | эталон мягкого интерфейса: Bencho и cuelume, синтез, исходный уровень (SOUND_DIRECTION.md §7) | 86 |

Теги: `micro` до 0,15 с, `short` до 0,6 с, `medium` до 2 с, `long` до 6 с, `xlong` длиннее 6 с, `sub` саб, `low` низкий, `warm` тёплый, `bright` яркий, `air` воздух, `sharp` резкая атака, `swell` плавный вход, `tail` длинный хвост, `dry` сухой, `tonal` тональный, `noisy` шумовой, `multi` несколько ударов, `wide` широкое стерео, `metal` металл, `fire` огонь, `water` вода, `magic` волшебство, `game` игровой, `scifi` фантастика, `crash` разрушение, `punch` кулак, `soft` мягкий, `bird` птичка, `electric` электрический, `slice` нарезка, `glass` стекло, `hit` с ударом, `cut` хвост обрезан в исходнике.

## ui — интерфейс: клики, тапы, пинги, поп

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `ui_click_warm_01` | 0.32 | клик; сухой, до 0,6 с, тёплый | mixkit-hard-pop-click-2364.wav |
| `ui_ding_bright_01` | 0.99 | динь, колокольчик; яркий, сухой, до 2 с | Ding_Sound_Effect.mp3 |
| `ui_ding_bright_02` | 2.05 | динь, колокольчик; воздух, яркий, сухой, до 6 с, шумовой, широкое стерео | Ping_Sound_Effect.mp3 |
| `ui_ding_warm_01` | 0.14 | динь, колокольчик; птичка, сухой, до 0,15 с, резкая атака, тёплый, широкое стерео | Chirp.mp3 |
| `ui_hit_bright_01` | 0.24 | удар; яркий, сухой, до 0,6 с | Whack.mp3 |
| `ui_jingle_bright_01` | 0.22 | джингл; яркий, сухой, до 0,6 с | Jingle_Sound_Effect.mp3 |
| `ui_knock_bright_01` | 0.13 | стук; воздух, яркий, сухой, до 0,15 с, шумовой, резкая атака, мягкий | Nudge.mp3 |
| `ui_knock_bright_02` | 0.14 | стук; воздух, яркий, сухой, до 0,15 с, шумовой, мягкий | Nudge_Sound_Effect.mp3 |
| `ui_pop_warm_01` | 0.21 | поп; хвост обрезан в исходнике, сухой, электрический, до 0,6 с, тёплый | mixkit-electric-pop-2365.wav |
| `ui_snap_bright_01` | 0.17 | щелчок; воздух, яркий, сухой, шумовой, до 0,6 с | Crack_Sound_Effect.mp3 |
| `ui_swipe_bright_01` | 0.05 | свайп; воздух, яркий, сухой, до 0,15 с | Короткий звук свайпа на телефоне.mp3 |
| `ui_swipe_low_01` | 0.25 | свайп; хвост обрезан в исходнике, сухой, низкий, до 0,6 с, плавный вход | Свайп по экрану - Это для разнообразия.mp3 |
| `ui_tap_bright_01` | 0.17 | тап; воздух, яркий, сухой, шумовой, до 0,6 с | Sound_Of_A_Tap.mp3 |

## toon — мультяшное и игровое: пружины, бульки, голоса, смешные удары

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `toon_alert_bright_01` | 0.71 | сигнал; яркий, до 2 с, шумовой, плавный вход | mixkit-cartoon-alert-728.wav |
| `toon_bell_low_01` | 1.79 | колокол; низкий, до 2 с, плавный вход | mixkit-kids-cartoon-close-bells-2256.wav |
| `toon_bell_warm_01` | 2.01 | колокол; до 6 с, плавный вход, длинный хвост, тональный, тёплый; нота F5 -6c | mixkit-cartoon-door-melodic-bell-110.wav |
| `toon_fail_warm_01` | 1.99 | неудача; до 2 с, длинный хвост, тёплый | mixkit-cartoon-failure-piano-473.wav |
| `toon_hit_sub_01` | 0.26 | удар; хвост обрезан в исходнике, сухой, низкий, кулак, до 0,6 с, саб | mixkit-cartoon-punch-2149.wav |
| `toon_pop_bright_01` | 0.87 | поп; яркий, игровой, до 2 с, шумовой, плавный вход, широкое стерео | mixkit-video-game-blood-pop-2361.wav |
| `toon_pop_warm_01` | 0.44 | поп; сухой, до 0,6 с, плавный вход, тональный, тёплый, вода, широкое стерео; нота C5 +24c | mixkit-cartoon-bubble-pop-731.wav |
| `toon_pop_warm_02` | 0.60 | поп; до 0,6 с, тёплый, вода | mixkit-cartoon-bubbles-popping-732.wav |
| `toon_sparkle_bright_01` | 1.82 | блеск; воздух, яркий, волшебство, до 2 с, плавный вход, широкое стерео | mixkit-magic-glitter-shot-2353.wav |
| `toon_sparkle_warm_01` | 1.76 | блеск; хвост обрезан в исходнике, волшебство, до 2 с, несколько ударов, тёплый, широкое стерео | mixkit-cartoon-dazzle-hit-and-birds-746.wav |
| `toon_splat_bright_01` | 1.10 | шлепок; яркий, сухой, до 2 с, шумовой | mixkit-falling-into-mud-surface-385.wav |
| `toon_splat_low_01` | 0.98 | шлепок; низкий, до 2 с, широкое стерео | mixkit-cartoon-blood-and-gore-hit-726.wav |
| `toon_splat_low_02` | 0.34 | шлепок; хвост обрезан в исходнике, низкий, до 0,6 с | mixkit-cartoon-quick-splat-2890.wav |
| `toon_spring_warm_01` | 0.52 | пружина, боинг; хвост обрезан в исходнике, с ударом, до 0,6 с, тёплый | mixkit-boing-hit-sound-2894.wav |
| `toon_spring_warm_02` | 1.35 | пружина, боинг; до 2 с, плавный вход, тёплый | mixkit-cartoon-spring-sound-736.wav |
| `toon_success_low_01` | 2.88 | успех; до 6 с, низкий, несколько ударов, плавный вход, длинный хвост | mixkit-cartoon-positive-sound-2255.wav |
| `toon_tension_bright_01` | 2.34 | напряжение; яркий, до 6 с, несколько ударов, плавный вход, длинный хвост, широкое стерео | mixkit-cartoon-suspense-674.wav |
| `toon_tension_low_01` | 4.44 | напряжение; до 6 с, низкий, несколько ударов, длинный хвост | mixkit-cartoon-clarinet-suspense-742.wav |
| `toon_tension_low_02` | 2.62 | напряжение; до 6 с, низкий, длинный хвост, тональный, широкое стерео; нота G2 -9c | mixkit-cartoon-surprise-suspense-676.wav |
| `toon_voice_bright_01` | 0.54 | голос; яркий, хвост обрезан в исходнике, до 0,6 с, плавный вход | mixkit-angry-cartoon-kitty-meow-94.wav |
| `toon_voice_bright_02` | 0.37 | голос; воздух, яркий, хвост обрезан в исходнике, сухой, шумовой, до 0,6 с, плавный вход | mixkit-cartoon-friendly-kiss-2194.wav |
| `toon_voice_bright_03` | 0.69 | голос; яркий, до 2 с, плавный вход, широкое стерео | mixkit-cartoon-robot-sound-3172.wav |
| `toon_voice_bright_04` | 0.54 | голос; яркий, до 0,6 с | mixkit-funny-cartoon-laugh-2874.wav |
| `toon_voice_bright_05` | 0.54 | голос; воздух, яркий, шумовой, до 0,6 с | mixkit-funny-critter-laugh-2875.wav |
| `toon_voice_bright_06` | 0.89 | голос; яркий, сухой, до 2 с, плавный вход | mixkit-long-loving-kiss-2195.wav |
| `toon_voice_warm_01` | 0.75 | голос; хвост обрезан в исходнике, до 2 с, плавный вход, тёплый | mixkit-cartoon-character-cute-sneeze-2210.wav |
| `toon_voice_warm_02` | 0.38 | голос; хвост обрезан в исходнике, сухой, до 0,6 с, плавный вход, тёплый | mixkit-cartoon-character-sneeze-2209.wav |
| `toon_voice_warm_03` | 0.44 | голос; хвост обрезан в исходнике, до 0,6 с, тональный, тёплый; нота C5 +23c | mixkit-cartoon-clown-fun-nose-sound-528.wav |
| `toon_voice_warm_04` | 0.20 | голос; сухой, до 0,6 с, тёплый | mixkit-cartoon-surprise-gasp-967.wav |
| `toon_voice_warm_05` | 0.60 | голос; хвост обрезан в исходнике, до 2 с, тональный, тёплый; нота F#5 +0c | mixkit-cartoon-wolf-howling-1774.wav |
| `toon_voice_warm_06` | 1.44 | голос; до 2 с, плавный вход, тональный, тёплый; нота D#5 +29c | mixkit-fairy-cartoon-success-voice-344.wav |
| `toon_voice_warm_07` | 2.94 | голос; хвост обрезан в исходнике, сухой, до 6 с, несколько ударов, плавный вход, тёплый | mixkit-laughing-cartoon-creature-414.wav |
| `toon_voice_warm_08` | 2.19 | голос; сухой, до 6 с, несколько ударов, плавный вход, тёплый | mixkit-small-cartoon-character-laughing-739.wav |
| `toon_whistle_warm_01` | 2.52 | свисток; до 6 с, несколько ударов, плавный вход, тональный, тёплый; нота C6 -44c | mixkit-cartoon-falling-whistle-395.wav |
| `toon_whistle_warm_02` | 2.86 | свисток; хвост обрезан в исходнике, до 6 с, плавный вход, тональный, тёплый; нота G#5 +11c | mixkit-cartoon-whistle-game-over-606.wav |
| `toon_whistle_warm_03` | 1.29 | свисток; до 2 с, плавный вход, тональный, тёплый; нота A#6 -44c | mixkit-spinning-whistle-toy-2647.wav |
| `toon_whoosh_bright_01` | 1.99 | свиш, пролёт; яркий, сухой, игровой, до 2 с, несколько ударов, шумовой, плавный вход | mixkit-game-blood-pop-slide-2363.wav |
| `toon_whoosh_warm_01` | 0.36 | свиш, пролёт; хвост обрезан в исходнике, игровой, до 0,6 с, тёплый | mixkit-funny-video-game-slide-2888.wav |
| `toon_whoosh_warm_02` | 0.39 | свиш, пролёт; до 0,6 с, тёплый, широкое стерео | mixkit-quick-rope-throw-730.mp3 |

## cine — кино и трейлер: удары, бумы, взрывы, райзеры, свеллы, пролёты

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `cine_boom_sub_01` | 1.99 | бум, взрыв; низкий, до 2 с, саб, длинный хвост, широкое стерео | Elegant_Explosion.mp3 |
| `cine_boom_sub_02` | 2.00 | бум, взрыв; до 6 с, низкий, несколько ударов, саб, широкое стерео | Ravishing_Boom.mp3 |
| `cine_boom_sub_03` | 10.04 | бум, взрыв; низкий, несколько ударов, саб, длиннее 6 с | Refined_Boom.mp3 |
| `cine_boom_sub_04` | 1.84 | бум, взрыв; низкий, до 2 с, несколько ударов, саб, длинный хвост, широкое стерео | Striking_Atmosphere.mp3 |
| `cine_boom_sub_05` | 1.87 | бум, взрыв; низкий, до 2 с, несколько ударов, саб, плавный вход, широкое стерео | Striking_Boom.mp3 |
| `cine_boom_sub_06` | 2.25 | бум, взрыв; до 6 с, низкий, саб, широкое стерео | Visual_Explosion.mp3 |
| `cine_drop_sub_01` | 0.34 | падение; низкий, шумовой, до 0,6 с, саб, широкое стерео | Dramatic_Drop.mp3 |
| `cine_echo_bright_01` | 0.80 | эхо; воздух, яркий, хвост обрезан в исходнике, до 2 с, шумовой, плавный вход, широкое стерео | Striking_Resonance.mp3 |
| `cine_echo_sub_01` | 2.92 | эхо; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Striking_Echo.mp3 |
| `cine_echo_warm_01` | 1.96 | эхо; до 2 с, длинный хвост, тёплый, широкое стерео | Powerful_Reverberation.mp3 |
| `cine_glitch_sub_01` | 0.72 | глитч; низкий, до 2 с, фантастика, саб | mixkit-cinematic-sci-fi-glitch-1022.wav |
| `cine_hit_bright_01` | 0.76 | удар; яркий, до 2 с, широкое стерео | Dramatic_Impact.mp3 |
| `cine_hit_bright_02` | 2.00 | удар; яркий, разрушение, до 6 с, резкая атака, широкое стерео | Epic_Crash.mp3 |
| `cine_hit_low_01` | 2.00 | удар; до 6 с, низкий, длинный хвост, широкое стерео | Charming_Hit.mp3 |
| `cine_hit_low_02` | 1.39 | удар; сухой, низкий, до 2 с, широкое стерео | Cinematic_Collision.mp3 |
| `cine_hit_low_03` | 3.00 | удар; до 6 с, низкий, плавный вход, широкое стерео | Euphoric_Impact.mp3 |
| `cine_hit_low_04` | 2.07 | удар; разрушение, до 6 с, низкий, несколько ударов | Vivid_Crash.mp3 |
| `cine_hit_low_05` | 0.33 | удар; хвост обрезан в исходнике, низкий, кулак, до 0,6 с | mixkit-soft-quick-punch-2151.wav |
| `cine_hit_mid_01` | 1.54 | удар; разрушение, до 2 с, плавный вход | Enchanting_Slam.mp3 |
| `cine_hit_sub_01` | 2.95 | удар; сухой, до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Cinematic_Strike.mp3 |
| `cine_hit_sub_02` | 0.89 | удар; низкий, до 2 с, кулак, саб, широкое стерео | Dramatic_Punch.mp3 |
| `cine_hit_sub_03` | 2.00 | удар; разрушение, до 6 с, низкий, саб, плавный вход, широкое стерео | Epic_Collision (1).mp3 |
| `cine_hit_sub_04` | 2.00 | удар; разрушение, до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Epic_Collision.mp3 |
| `cine_hit_sub_05` | 3.00 | удар; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Grand_Impact.mp3 |
| `cine_hit_sub_06` | 2.08 | удар; до 6 с, низкий, саб | Impactful_Resonance.mp3 |
| `cine_hit_sub_07` | 5.67 | удар; до 6 с, низкий, несколько ударов, саб, плавный вход, длинный хвост | Impressive_Impact.mp3 |
| `cine_hit_sub_08` | 2.04 | удар; до 6 с, низкий, несколько ударов, саб, широкое стерео | Magnificent_Hit (1).mp3 |
| `cine_hit_sub_09` | 1.99 | удар; низкий, до 2 с, саб, плавный вход, широкое стерео | Magnificent_Hit.mp3 |
| `cine_hit_sub_10` | 1.00 | удар; разрушение, низкий, до 2 с, саб, плавный вход, широкое стерео | Powerful_Smash.mp3 |
| `cine_hit_sub_11` | 1.82 | удар; низкий, до 2 с, несколько ударов, саб, плавный вход, широкое стерео | Radiant_Hit.mp3 |
| `cine_hit_sub_12` | 2.08 | удар; до 6 с, низкий, саб, тональный, широкое стерео; нота A1 +22c | Striking_Effect.mp3 |
| `cine_hit_sub_13` | 2.08 | удар; хвост обрезан в исходнике, до 6 с, низкий, несколько ударов, саб | Visual_Strike.mp3 |
| `cine_hit_sub_14` | 2.07 | удар; разрушение, до 6 с, низкий, несколько ударов, резкая атака, саб | Vivid_Collision.mp3 |
| `cine_hit_sub_15` | 4.16 | удар; стекло, до 6 с, низкий, несколько ударов, саб, длинный хвост, широкое стерео | mixkit-cinematic-glass-hit-suspense-677.wav |
| `cine_hit_sub_16` | 5.12 | удар; сухой, до 6 с, низкий, несколько ударов, саб, плавный вход | mixkit-cinematic-mystery-trailer-drum-hit-546.mp3 |
| `cine_hit_sub_17` | 3.46 | удар; до 6 с, низкий, несколько ударов, саб, плавный вход | mixkit-deep-cinematic-subtle-drum-impact-549.wav |
| `cine_hit_sub_18` | 2.48 | удар; до 6 с, низкий, несколько ударов, саб, широкое стерео | mixkit-drum-deep-impact-563.wav |
| `cine_hit_sub_19` | 8.41 | удар; низкий, несколько ударов, саб, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | mixkit-movie-logo-intro-impact-2900.wav |
| `cine_hit_warm_01` | 3.51 | удар; до 6 с, плавный вход, длинный хвост, тёплый, широкое стерео | Atmospheric_Hit.mp3 |
| `cine_hit_warm_02` | 0.73 | удар; до 2 с, резкая атака, тёплый, широкое стерео | Ethereal_Strike.mp3 |
| `cine_hit_warm_03` | 1.33 | удар; разрушение, хвост обрезан в исходнике, сухой, до 2 с, плавный вход, тёплый, широкое стерео | Grand_Collision.mp3 |
| `cine_knock_bright_01` | 1.16 | стук; яркий, сухой, до 2 с | Knock_Sound_Effect.mp3 |
| `cine_knock_bright_02` | 1.05 | стук; воздух, яркий, сухой, до 2 с, шумовой, резкая атака, мягкий, широкое стерео | Nudge_Sound_Effect (1).mp3 |
| `cine_knock_sub_01` | 6.77 | стук; низкий, несколько ударов, саб, плавный вход, длиннее 6 с | Intense_Knock.mp3 |
| `cine_knock_warm_01` | 2.83 | стук; до 6 с, мягкий, длинный хвост, тональный, тёплый; нота C5 +2c | Jerk.mp3 |
| `cine_knock_warm_02` | 0.76 | стук; до 2 с, мягкий, тональный, тёплый; нота G5 +2c | Nudge (1).mp3 |
| `cine_riser_sub_01` | 2.29 | райзер, нарастание; хвост обрезан в исходнике, сухой, до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | mixkit-cinematic-trailer-riser-790.wav |
| `cine_shock_sub_01` | 0.78 | ударная волна; низкий, до 2 с, саб, плавный вход, широкое стерео | Rich_Shockwave.mp3 |
| `cine_shock_sub_02` | 2.16 | ударная волна; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Vivid_Shockwave.mp3 |
| `cine_snap_warm_01` | 2.19 | щелчок; до 6 с, тональный, тёплый; нота A#5 -23c | Snap_Sound_Effect.mp3 |
| `cine_spin_sub_01` | 2.86 | вращение; до 6 с, низкий, несколько ударов, саб, плавный вход | Эффект вращения - Вот ещё.mp3 |
| `cine_stutter_sub_01` | 2.23 | заикание, ретриггер; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | mixkit-cinematic-whoosh-stutter-787.wav |
| `cine_stutter_sub_02` | 6.47 | заикание, ретриггер; хвост обрезан в исходнике, сухой, низкий, несколько ударов, саб, плавный вход, широкое стерео, длиннее 6 с | mixkit-short-space-stutter-intro-riser-1144.mp3 |
| `cine_swell_low_01` | 11.15 | свелл, накат; низкий, несколько ударов, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | mixkit-cinematic-suspense-swell-786.wav |
| `cine_swell_sub_01` | 11.83 | свелл, накат; низкий, несколько ударов, саб, длинный хвост, тональный, широкое стерео, длиннее 6 с; нота A#1 -47c | mixkit-trailer-cinematic-suspense-swell-678.wav |
| `cine_thump_bright_01` | 1.36 | глухой удар; яркий, до 2 с, шумовой, плавный вход, широкое стерео | Spectacular_Thud.mp3 |
| `cine_thump_sub_01` | 6.07 | глухой удар; низкий, несколько ударов, саб, длинный хвост, длиннее 6 с | Vibrant_Thump.mp3 |
| `cine_thump_warm_01` | 2.77 | глухой удар; до 6 с, плавный вход, длинный хвост, тональный, тёплый, широкое стерео; нота A5 +0c | Thump.mp3 |
| `cine_whoosh_low_01` | 10.53 | свиш, пролёт; низкий, несколько ударов, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | mixkit-whoosh-transition-explosion-echo-1695.wav |
| `cine_whoosh_mid_01` | 1.01 | свиш, пролёт; до 2 с, шумовой, плавный вход | mixkit-flying-fast-swoosh-1469.wav |
| `cine_whoosh_sub_01` | 5.92 | свиш, пролёт; до 6 с, низкий, несколько ударов, саб, плавный вход, длинный хвост, широкое стерео | mixkit-cinematic-tunnel-reverb-woosh-1486.wav |
| `cine_whoosh_sub_02` | 3.11 | свиш, пролёт; огонь, до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Летящий огненный шар звук пламени для перехода.mp3 |
| `cine_whoosh_sub_03` | 4.96 | свиш, пролёт; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Переход. Звук пролёта 3.mp3 |
| `cine_whoosh_sub_04` | 5.78 | свиш, пролёт; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Эффект пролета, или перехода № 11.mp3 |
| `cine_whoosh_sub_05` | 13.38 | свиш, пролёт; хвост обрезан в исходнике, низкий, несколько ударов, саб, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | Эффект пролета, или перехода № 12.mp3 |
| `cine_whoosh_sub_06` | 5.43 | свиш, пролёт; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Эффект пролета, или перехода № 13.mp3 |
| `cine_whoosh_sub_07` | 4.96 | свиш, пролёт; до 6 с, низкий, несколько ударов, саб, плавный вход, широкое стерео | Эффект пролета, или перехода № 9.mp3 — **дубль `cine_whoosh_sub_03`** |

## dark — хоррор и саспенс: тёмные удары, фоны, сердцебиение

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `dark_bell_warm_01` | 2.61 | колокол; до 6 с, плавный вход, длинный хвост, тёплый, широкое стерео | mixkit-horror-bell-cartoon-transition-598.wav |
| `dark_drone_low_01` | 61.55 | фон, гул; низкий, несколько ударов, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | mixkit-cinematic-suspense-ambience-2510.wav |
| `dark_hit_sub_01` | 6.25 | удар; низкий, несколько ударов, саб, плавный вход, длинный хвост, широкое стерео, длиннее 6 с | mixkit-cinematic-horror-trailer-long-sweep-561.wav |
| `dark_hit_sub_02` | 2.95 | удар; до 6 с, низкий, несколько ударов, резкая атака, саб | mixkit-hard-horror-hit-drum-565.wav |
| `dark_horn_warm_01` | 7.86 | рог; несколько ударов, плавный вход, длинный хвост, тёплый, широкое стерео, длиннее 6 с | mixkit-war-horn-ambience-2785.wav |
| `dark_pulse_low_01` | 2.12 | пульс, сердце; с ударом, до 6 с, низкий, несколько ударов, широкое стерео | mixkit-deep-heartbeat-impact-498.wav |
| `dark_pulse_low_02` | 33.55 | пульс, сердце; сухой, низкий, несколько ударов, плавный вход, широкое стерео, длиннее 6 с | Звуки биения и стуки сердца Звуки и пульс бьющегося сердца.mp3 |
| `dark_pulse_sub_01` | 5.75 | пульс, сердце; хвост обрезан в исходнике, сухой, до 6 с, низкий, несколько ударов, саб, плавный вход | mixkit-cinematic-heartbeat-ambience-497.wav |

## mech — механика и оружие: затворы, сборка, металл

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `mech_assembly_bright_01` | 31.13 | сборка, механизм; воздух, яркий, сухой, металл, несколько ударов, шумовой, плавный вход, длиннее 6 с | Сборка разборка оружия механические звуки.mp3 |
| `mech_assembly_bright_02` | 0.40 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, до 0,6 с, нарезка | Сборка разборка оружия м_01.wav |
| `mech_assembly_bright_03` | 0.15 | сборка, механизм; воздух, яркий, сухой, металл, до 0,15 с, шумовой, резкая атака, нарезка | Сборка разборка оружия м_02.wav |
| `mech_assembly_bright_04` | 0.28 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_03.wav |
| `mech_assembly_bright_05` | 0.83 | сборка, механизм; воздух, яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_04.wav |
| `mech_assembly_bright_06` | 0.48 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_05.wav |
| `mech_assembly_bright_07` | 2.08 | сборка, механизм; яркий, сухой, до 6 с, металл, несколько ударов, шумовой, резкая атака, нарезка | Сборка разборка оружия м_06.wav |
| `mech_assembly_bright_08` | 1.26 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_07.wav |
| `mech_assembly_bright_09` | 3.19 | сборка, механизм; воздух, яркий, сухой, до 6 с, металл, несколько ударов, шумовой, резкая атака, нарезка | Сборка разборка оружия м_08.wav |
| `mech_assembly_bright_10` | 1.85 | сборка, механизм; яркий, сухой, до 2 с, металл, несколько ударов, шумовой, нарезка | Сборка разборка оружия м_09.wav |
| `mech_assembly_bright_11` | 0.64 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_10.wav |
| `mech_assembly_bright_12` | 0.96 | сборка, механизм; яркий, до 2 с, металл, резкая атака, нарезка | Сборка разборка оружия м_11.wav |
| `mech_assembly_bright_13` | 0.80 | сборка, механизм; воздух, яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_12.wav |
| `mech_assembly_bright_14` | 1.01 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, нарезка | Сборка разборка оружия м_13.wav |
| `mech_assembly_bright_15` | 1.04 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_14.wav |
| `mech_assembly_bright_16` | 1.46 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_15.wav |
| `mech_assembly_bright_17` | 0.46 | сборка, механизм; яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_16.wav |
| `mech_assembly_bright_18` | 0.34 | сборка, механизм; яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_17.wav |
| `mech_assembly_bright_19` | 0.63 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_18.wav |
| `mech_assembly_bright_20` | 0.69 | сборка, механизм; воздух, яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_19.wav |
| `mech_assembly_bright_21` | 0.75 | сборка, механизм; воздух, яркий, сухой, до 2 с, металл, шумовой, нарезка | Сборка разборка оружия м_20.wav |
| `mech_assembly_bright_22` | 0.46 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, до 0,6 с, нарезка | Сборка разборка оружия м_21.wav |
| `mech_assembly_bright_23` | 0.52 | сборка, механизм; яркий, сухой, металл, шумовой, до 0,6 с, нарезка | Сборка разборка оружия м_22.wav |
| `mech_assembly_bright_24` | 0.83 | сборка, механизм; воздух, яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_23.wav |
| `mech_assembly_bright_25` | 1.32 | сборка, механизм; воздух, яркий, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_24.wav |
| `mech_assembly_bright_26` | 0.12 | сборка, механизм; воздух, яркий, сухой, металл, до 0,15 с, шумовой, нарезка | Сборка разборка оружия м_25.wav |
| `mech_assembly_bright_27` | 1.91 | сборка, механизм; яркий, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_26.wav |
| `mech_assembly_bright_28` | 0.17 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, до 0,6 с, нарезка | Сборка разборка оружия м_27.wav |
| `mech_assembly_bright_29` | 0.16 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_29.wav |
| `mech_assembly_bright_30` | 1.60 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_30.wav |
| `mech_assembly_bright_31` | 0.19 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, резкая атака, до 0,6 с, нарезка | Сборка разборка оружия м_31.wav |
| `mech_assembly_bright_32` | 0.71 | сборка, механизм; яркий, сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_32.wav |
| `mech_assembly_bright_33` | 0.19 | сборка, механизм; воздух, яркий, сухой, металл, шумовой, до 0,6 с, нарезка | Сборка разборка оружия м_33.wav |
| `mech_assembly_bright_34` | 0.98 | сборка, механизм; яркий, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_34.wav |
| `mech_assembly_mid_01` | 1.94 | сборка, механизм; сухой, до 2 с, металл, шумовой, резкая атака, нарезка | Сборка разборка оружия м_28.wav |
| `mech_bolt_bright_01` | 0.13 | затвор; воздух, яркий, сухой, металл, до 0,15 с, шумовой | Звук затвора автомата Калашникова.mp3 |
| `mech_bolt_bright_02` | 0.39 | затвор; воздух, яркий, хвост обрезан в исходнике, сухой, металл, шумовой, до 0,6 с, плавный вход | Оружие готово к бою.mp3 |

## soft — эталон мягкого интерфейса: Bencho и cuelume, синтез, исходный уровень (SOUND_DIRECTION.md §7)

| Код | Сек | Описание | Исходник |
|---|---|---|---|
| `soft_bencho_attention` | 0.65 | notifications; beacon, bencho, notifications, мягкий, эталон | bencho.dev/sounds/attention — «Beacon», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_boot` | 0.41 | system; bencho, boot, мягкий, system, эталон | bencho.dev/sounds/boot — «Boot», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_bubbletap` | 0.11 | actions; actions, bencho, plop, мягкий, эталон | bencho.dev/sounds/bubbleTap — «Plop», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_buzz` | 0.07 | feedback; bencho, buzz, feedback, мягкий, эталон | bencho.dev/sounds/buzz — «Buzz», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_clack` | 0.21 | selection; bencho, clack, selection, мягкий, эталон | bencho.dev/sounds/clack — «Clack», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_click` | 0.20 | selection; bencho, selection, мягкий, tick, эталон | bencho.dev/sounds/click — «Tick», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_crinkle` | 0.17 | actions; actions, bencho, crinkle, мягкий, эталон | bencho.dev/sounds/crinkle — «Crinkle», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_deny` | 0.17 | feedback; bencho, bump, feedback, мягкий, эталон | bencho.dev/sounds/deny — «Bump», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_drag` | 0.30 | movement; bencho, drift, movement, мягкий, эталон | bencho.dev/sounds/drag — «Drift», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_drape` | 0.27 | movement; bencho, drape, movement, мягкий, эталон | bencho.dev/sounds/drape — «Drape», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_drone` | 0.34 | system; bencho, drone, мягкий, system, эталон | bencho.dev/sounds/drone — «Drone», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_float` | 0.37 | movement; bencho, float, movement, мягкий, эталон | bencho.dev/sounds/float — «Float», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_glide` | 0.26 | navigation; bencho, glide, navigation, мягкий, эталон | bencho.dev/sounds/glide — «Glide», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_glint` | 0.08 | selection; bencho, glint, selection, мягкий, эталон | bencho.dev/sounds/glint — «Glint», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_hail` | 0.41 | notifications; bencho, hail, notifications, мягкий, эталон | bencho.dev/sounds/hail — «Hail», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_landed` | 0.78 | feedback; bencho, feedback, landed, мягкий, эталон | bencho.dev/sounds/landed — «Landed», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_latch` | 0.14 | selection; bencho, latch, selection, мягкий, эталон | bencho.dev/sounds/latch — «Latch», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_lift` | 0.09 | movement; bencho, movement, мягкий, wisp, эталон | bencho.dev/sounds/lift — «Wisp», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_lull` | 0.26 | movement; bencho, lull, movement, мягкий, эталон | bencho.dev/sounds/lull — «Lull», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_off` | 0.14 | system; bencho, hush, мягкий, system, эталон | bencho.dev/sounds/off — «Hush», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_paid` | 0.60 | feedback; bencho, feedback, paid, мягкий, эталон | bencho.dev/sounds/paid — «Paid», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_perk` | 0.41 | notifications; bencho, notifications, perk, мягкий, эталон | bencho.dev/sounds/perk — «Perk», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_presscount` | 0.79 | progress; bencho, dial, progress, мягкий, эталон | bencho.dev/sounds/pressCount — «Dial», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_purr` | 0.40 | system; bencho, purr, мягкий, system, эталон | bencho.dev/sounds/purr — «Purr», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_sigh` | 0.08 | feedback; bencho, feedback, sigh, мягкий, эталон | bencho.dev/sounds/sigh — «Sigh», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_step` | 0.36 | navigation; bencho, navigation, мягкий, step, эталон | bencho.dev/sounds/step — «Step», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_till` | 1.67 | feedback; bencho, feedback, мягкий, till, эталон | bencho.dev/sounds/till — «Till», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_toss` | 0.22 | movement; bencho, movement, мягкий, toss, эталон | bencho.dev/sounds/toss — «Toss», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_wander` | 0.38 | movement; bencho, movement, мягкий, wander, эталон | bencho.dev/sounds/wander — «Wander», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_bencho_whisk` | 0.18 | navigation; bencho, navigation, мягкий, whisk, эталон | bencho.dev/sounds/whisk — «Whisk», бесплатный план; рендер движка Bencho (K), 44,1 → 48 кГц |
| `soft_cuelume_bubble_attention` | 0.65 | attention; attention, bubble, cuelume, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал attention, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_close` | 0.45 | close; bubble, close, cuelume, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал close, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_count` | 1.22 | count; bubble, count, cuelume, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал count, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_error` | 0.58 | error; bubble, cuelume, error, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал error, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_loading` | 1.65 | loading; bubble, cuelume, loading, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал loading, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_navigate` | 0.45 | navigate; bubble, cuelume, navigate, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал navigate, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_open` | 0.54 | open; bubble, cuelume, open, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал open, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_ready` | 0.65 | ready; bubble, cuelume, ready, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал ready, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_select` | 0.38 | select; bubble, cuelume, select, мягкий, эталон | cuelume 0.2.9 — тема bubble, сигнал select, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_success` | 0.68 | успех; bubble, cuelume, мягкий, success, эталон | cuelume 0.2.9 — тема bubble, сигнал success, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_tap` | 0.41 | тап; bubble, cuelume, мягкий, tap, эталон | cuelume 0.2.9 — тема bubble, сигнал tap, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_toggle` | 0.43 | toggle; bubble, cuelume, мягкий, toggle, эталон | cuelume 0.2.9 — тема bubble, сигнал toggle, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_type` | 0.37 | type; bubble, cuelume, мягкий, type, эталон | cuelume 0.2.9 — тема bubble, сигнал type, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_bubble_warning` | 0.53 | warning; bubble, cuelume, мягкий, warning, эталон | cuelume 0.2.9 — тема bubble, сигнал warning, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_attention` | 0.95 | attention; attention, cuelume, default, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал attention, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_close` | 0.46 | close; close, cuelume, default, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал close, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_count` | 1.22 | count; count, cuelume, default, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал count, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_error` | 0.49 | error; cuelume, default, error, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал error, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_loading` | 1.67 | loading; cuelume, default, loading, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал loading, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_navigate` | 0.58 | navigate; cuelume, default, navigate, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал navigate, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_open` | 0.56 | open; cuelume, default, open, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал open, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_ready` | 0.85 | ready; cuelume, default, ready, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал ready, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_select` | 0.37 | select; cuelume, default, select, мягкий, эталон | cuelume 0.2.9 — тема default, сигнал select, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_success` | 0.74 | успех; cuelume, default, мягкий, success, эталон | cuelume 0.2.9 — тема default, сигнал success, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_tap` | 0.53 | тап; cuelume, default, мягкий, tap, эталон | cuelume 0.2.9 — тема default, сигнал tap, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_toggle` | 0.39 | toggle; cuelume, default, мягкий, toggle, эталон | cuelume 0.2.9 — тема default, сигнал toggle, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_type` | 0.38 | type; cuelume, default, мягкий, type, эталон | cuelume 0.2.9 — тема default, сигнал type, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_default_warning` | 0.52 | warning; cuelume, default, мягкий, warning, эталон | cuelume 0.2.9 — тема default, сигнал warning, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_attention` | 0.59 | attention; attention, cuelume, mech, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал attention, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_close` | 0.39 | close; close, cuelume, mech, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал close, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_count` | 1.10 | count; count, cuelume, mech, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал count, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_error` | 0.42 | error; cuelume, error, mech, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал error, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_loading` | 1.67 | loading; cuelume, loading, mech, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал loading, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_navigate` | 0.50 | navigate; cuelume, mech, navigate, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал navigate, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_open` | 0.40 | open; cuelume, mech, open, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал open, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_ready` | 0.53 | ready; cuelume, mech, ready, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал ready, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_select` | 0.39 | select; cuelume, mech, select, мягкий, эталон | cuelume 0.2.9 — тема mech, сигнал select, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_success` | 0.50 | успех; cuelume, mech, мягкий, success, эталон | cuelume 0.2.9 — тема mech, сигнал success, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_tap` | 0.37 | тап; cuelume, mech, мягкий, tap, эталон | cuelume 0.2.9 — тема mech, сигнал tap, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_toggle` | 0.38 | toggle; cuelume, mech, мягкий, toggle, эталон | cuelume 0.2.9 — тема mech, сигнал toggle, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_type` | 0.36 | type; cuelume, mech, мягкий, type, эталон | cuelume 0.2.9 — тема mech, сигнал type, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_mech_warning` | 0.45 | warning; cuelume, mech, мягкий, warning, эталон | cuelume 0.2.9 — тема mech, сигнал warning, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_attention` | 2.80 | attention; attention, cuelume, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал attention, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_close` | 0.72 | close; close, cuelume, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал close, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_count` | 1.09 | count; count, cuelume, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал count, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_error` | 0.95 | error; cuelume, error, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал error, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_loading` | 1.60 | loading; cuelume, loading, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал loading, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_navigate` | 0.45 | navigate; cuelume, navigate, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал navigate, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_open` | 1.29 | open; cuelume, open, press, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал open, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_ready` | 2.24 | ready; cuelume, press, ready, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал ready, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_select` | 0.45 | select; cuelume, press, select, мягкий, эталон | cuelume 0.2.9 — тема press, сигнал select, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_success` | 1.97 | успех; cuelume, press, мягкий, success, эталон | cuelume 0.2.9 — тема press, сигнал success, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_tap` | 1.82 | тап; cuelume, press, мягкий, tap, эталон | cuelume 0.2.9 — тема press, сигнал tap, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_toggle` | 0.78 | toggle; cuelume, press, мягкий, toggle, эталон | cuelume 0.2.9 — тема press, сигнал toggle, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_type` | 0.46 | type; cuelume, press, мягкий, type, эталон | cuelume 0.2.9 — тема press, сигнал type, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
| `soft_cuelume_press_warning` | 1.36 | warning; cuelume, press, мягкий, warning, эталон | cuelume 0.2.9 — тема press, сигнал warning, обычная сила, нажатие и отпускание; soft.py (по отсчётам как scripts/sound.mjs) |
