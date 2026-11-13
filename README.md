# design-skills

Плагин Claude с шестью скиллами:

- **brain** — дизайн и продуктовые решения с доводами
- **clean-code** — написание, отладка, ревью и аудит кода
- **verstak** — верстка по макету Figma пиксель в пиксель
- **knowledge-base** — общая база знаний 2025–2026 для brain, clean-code и verstak
- **god-writer** — русский текст для интерфейсов, маркетинга и документации: принципы, компоненты, ошибки, типографика, линтер
- **dodo-feature-motion** — моушен-ролик про фичу в языке шоурилов Додо: раскадровка, HTML + GSAP, рендер в 4K

Инструкции brain написаны на английском, ответы — на русском. Текст ответа идет по скиллу god-writer; если его нет в сессии — по разделу «Answer» в brain.

## Установка — один раз

1. claude.ai → **Настроить → Плагины → Добавить → Добавить маркетплейс**
2. Введите `IVerhovniy/design-skills`
3. Включите **Синхронизировать автоматически**
4. Установите плагин **design-skills**
5. Удалите отдельные скиллы brain, clean-code и verstak, если они были загружены раньше. Иначе будут дубли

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
  skills/
    brain/            SKILL.md, references/cases.md — разобранные случаи и тесты
    clean-code/       SKILL.md, references/review.md, audit.md, debt.md
    verstak/          SKILL.md, references/
    knowledge-base/   SKILL.md — оглавление и правила, references/ — разделы
    god-writer/       SKILL.md, references/ — правила и примеры, scripts/ — сбор строк и линтер, tests/
    dodo-feature-motion/  SKILL.md — правила, процесс и код кита
```
