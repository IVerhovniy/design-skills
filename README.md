# design-skills

Плагин Claude с четырьмя скиллами:

- **brain** — дизайн и продуктовые решения с доводами
- **clean-code** — написание, отладка, ревью и аудит кода
- **verstak** — верстка по макету Figma пиксель в пиксель
- **knowledge-base** — общая база знаний 2025–2026 для всех трех

Ответы на русском все скиллы пишут по скиллу god-writer. Он установлен отдельно.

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

- Claude правит файлы в этом репозитории и отправляет изменения в main. Claude подтягивает их сам
- Номер версии не указан намеренно: плагин следит за коммитами, валидатор об этом предупреждает
- Журнал — `CHANGELOG.md`

## Устройство

```
.claude-plugin/marketplace.json
plugins/design-skills/
  .claude-plugin/plugin.json
  skills/
    brain/            SKILL.md, references/precedents.md
    clean-code/       SKILL.md, references/review.md, audit.md, debt.md
    verstak/          SKILL.md, references/
    knowledge-base/   SKILL.md — оглавление и правила, references/ — разделы
```
