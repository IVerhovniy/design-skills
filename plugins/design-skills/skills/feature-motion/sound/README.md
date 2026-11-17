# Звук для feature-motion

Саунд-дизайн роликов в коде: библиотека записей с кодовыми именами, превращения (тон, темп, тембр, реверс,
пространство, динамика), синтез из записей (сэмплер, гранулы, волновые таблицы, резонаторы), сборка импактов из слоёв,
таймлайн по кадрам и мастер с контролем низа, верха и громкости.

- Карта модулей и рабочие сценарии — [kit/SOUND_KIT.md](kit/SOUND_KIT.md)
- Обработка: теория и цифры — [kit/SOUND_DESIGN.md](kit/SOUND_DESIGN.md)
- Подача: кино, трейлеры, моушен, интерфейсы — [kit/SOUND_DIRECTION.md](kit/SOUND_DIRECTION.md)
- Пространство: импульсы реальных мест, режимы реверберации, шиммер — [kit/SOUND_SPACE.md](kit/SOUND_SPACE.md)
- Каталог звуков — [sfx-library/CATALOG.md](sfx-library/CATALOG.md), импульсов — [sfx-library/ir/IR_CATALOG.md](sfx-library/ir/IR_CATALOG.md)

Нужны Python 3.9+, numpy, scipy (`requirements.txt`) и ffmpeg. Команды запускаются из этой папки:

```bash
python3 kit/brief.py genres                              # 1. жанр — первый вопрос пользователю
python3 kit/brief.py ask product_calm                    # 2. уточнения под жанр с ответами по умолчанию
python3 kit/brief.py apply brief.json ~/проект/sfx       # 3. звуки под метки кита + sound_config.json
python3 kit/space.py ir-fetch                            # один раз: скачать импульсы реальных мест у авторов (~40 МБ)
python3 kit/library.py find удар низкий хвост            # найти звук
python3 kit/mixer.py pack ~/проект/sfx --character calm  # звуки под метки кита ролика
python3 kit/mixer.py stack sfx-library/recipes/imp_steel_slam.json ~/проект/out/hit.wav --sheet ~/проект/out/hit.png
python3 tests/test_sound.py                              # проверка кита
```

Библиотека лежит в папке плагина и перезаписывается при обновлении. Свои звуки — в копию:
`cp -r sfx-library ~/проект/sfx-library`, затем `export SFX_LIBRARY=~/проект/sfx-library` и `python3 kit/library.py scan`.

Рабочая копия кита — в проекте concept-weapon (`motion/kit`, `motion/sfx-library`); сюда она переносится
командой `python3 kit/export_skill.py <папка скилла>`. Правки вносить там, а не здесь.
