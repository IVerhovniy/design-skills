# design-skills

Плагин Claude с девятнадцатью скиллами. Писать «используй такой-то скилл» не нужно: **skill-router** выбирает подходящие под задачу и собирает их по очереди: решить → текст → собрать → проверить. Остальные скиллы не загружаются. В Claude Code его таблица видна с начала разговора, в чате claude.ai он загружается первым.

Свои скиллы:

- **skill-router** — выбор и сочетание скиллов под задачу
- **brain** — дизайн и продуктовые решения с доводами
- **clean-code** — написание, отладка, ревью и аудит кода
- **verstak** — верстка по макету Figma пиксель в пиксель
- **knowledge-base** — общая база знаний 2025–2026 для brain, clean-code и verstak
- **god-writer** — русский текст для интерфейсов, маркетинга и документации: принципы, компоненты, ошибки, типографика, линтер
- **feature-motion** — моушен-ролик про фичу для любого бренда: бриф бренда, раскадровка, HTML + GSAP, рендер в 4K. Звук: библиотека из 250 звуков (164 записи и 86 эталонов мягкого интерфейса — Bencho и cuelume), импакты из слоёв, синтез из сэмплов, сведение по кадрам. Что умеет и как решает, простым языком — [feature-motion/GUIDE.md](plugins/design-skills/skills/feature-motion/GUIDE.md)
- **fx** — библиотека готовых эффектов для моушена: реакция-волна Distortion Waves, жидкость в форме, текст волной снизу, перенос элемента со смазом, волна записи голоса. Эффекты идут от времени сцены и сочетаются между собой; удачный эффект из нового ролика добавляется сюда
- **showtime** — демо живого iOS-приложения: запись в симуляторе, рамка iPhone, тапы, MP4 1920×1920. Нужен Mac с Xcode. Из mishanaer/showtime
- **telegram-style-video** — промо из готовой записи экрана iPhone: макет телефона, плавные зумы камеры, круги тапов, квадрат 1080. Работает прямо в чате. Из moondiel/telegram-style-video
- **design-references** — референсы, раскадровки, промпты и решения из прошлых роликов. Перед новой визуальной работой спрашивает, нужны ли они, и только тогда скачивает [архив](https://github.com/IVerhovniy/design-skills/releases/tag/references), около 40 МБ

Любой ролик, каким бы скиллом он ни был сделан, в конце проходит одно сжатие: до 5 МБ, до 2048 px, 60 к/с, с проверкой, что файл потянет телефон.

UI Skills из ibelick/ui-skills, MIT:

- **baseline-ui** — полировка UI-кода: отступы, иерархия, типографика
- **fixing-accessibility** — доступность в коде: подписи, фокус, клавиатура, контраст
- **fixing-metadata** — мета-теги, Open Graph, фавиконы
- **fixing-motion-performance** — тормозящие анимации
- **improve-ui** — аудит интерфейса в коде и план правок для другого агента
- **create-design-md** — DESIGN.md с дизайн-языком продукта из репозитория или сайта
- **create-canvas** — холст, чтобы сравнивать варианты рядом
- **component-canvas** — витрина компонентов проекта и их вариантов

Инструкции brain написаны на английском, ответы — на русском. Текст ответа идет по скиллу god-writer; если его нет в сессии — по разделу «Answer» в brain.

## Установка — один раз

1. claude.ai → **Настроить → Плагины → Добавить → Добавить маркетплейс**
2. Введите `IVerhovniy/design-skills`
3. Включите **Синхронизировать автоматически**
4. Установите плагин **design-skills**
5. Удалите отдельные скиллы brain, clean-code и verstak, если они были загружены раньше, и UI Skills, если ставили их через `npx`. Иначе будут дубли

В Claude Code — одной командой:

```
/plugin install design-skills --marketplace IVerhovniy/design-skills
```

## Как обновляется

- Claude правит файлы в этом репозитории и отправляет изменения в main
- В чат плагин приходит копией из claude.ai, а не напрямую из main. Копия обновляется, когда claude.ai синхронизирует маркетплейс, и может отставать: 10.11.2026 в чат пришла версия от 31.10. Перед правкой brain сверяет копию с main
- Номер версии не указан намеренно: плагин следит за коммитами, валидатор об этом предупреждает
- Журнал — `CHANGELOG.md`

## Устройство

```
.claude-plugin/marketplace.json
plugins/design-skills/
  .claude-plugin/plugin.json
  hooks/hooks.json    в Claude Code показывает таблицу skill-router в начале разговора
  skills/
    brain/            SKILL.md, references/cases.md — разобранные случаи и тесты
    clean-code/       SKILL.md, references/review.md, audit.md, debt.md
    verstak/          SKILL.md, references/
    knowledge-base/   SKILL.md — оглавление и правила, references/ — разделы
    god-writer/       SKILL.md, references/ — правила и примеры, scripts/ — сбор строк и линтер, tests/
    feature-motion/   SKILL.md — правила и процесс; GUIDE.md — что умеет и как решает, для пользователя; kit/ — код кита: движение, рендер, 3D-телефон iPhone 17 Pro Max, выдача под площадки; sound/ — звуковой кит на Python, библиотека SFX во FLAC, рецепты, тесты
    fx/               SKILL.md — каталог эффектов и правила; lib/ — эффекты, демо и проверка в браузере, lib/vendor/ — Distortion Waves (MIT); tests/ — тесты логики
    skill-router/     SKILL.md — таблица «задача → скиллы» и правила; references/video.md — какой видеоскилл брать; tests/
    showtime/         SKILL.md, docs/, scripts/, assets/ — рамки iPhone, фоны, кольцо тапа; из mishanaer/showtime
    telegram-style-video/ SKILL.md, scripts/ — рендер и поиск тапов, example/; из moondiel/telegram-style-video
    design-references/ SKILL.md — когда спросить, как скачать архив и что в нём; сам архив — в релизе references
    baseline-ui/, fixing-accessibility/, fixing-metadata/, fixing-motion-performance/,
    improve-ui/, create-design-md/, create-canvas/, component-canvas/ — из ibelick/ui-skills
  LICENSE-ui-skills
```
