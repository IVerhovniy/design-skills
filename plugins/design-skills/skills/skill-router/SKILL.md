---
name: skill-router
description: "Load first, before any other skill, on every request about design, product, interface, mockups, Figma, UI copy, marketing text, code, pages, prototypes, animation, video, sound for video, accessibility, SEO, UI audits, interviews, metrics, hypotheses, backlog, unless the «Skill router» table is already in the conversation. Picks the skills of the design-skills plugin for the task, so the user never has to name one. Triggers in any language, matched by meaning, including Russian: «дизайн», «интерфейс», «макет», «экран», «фигма», «компонент», «текст», «код», «сверстай», «почини», «проверь», «анимация», «моушен», «видео», «звук», «демо», «доступность», «SEO», «аудит», «сделай страницу», «прототип»."
---

# Skill router

Pick the design-skills plugin's skills before any work, on every new message: the task can change midway. If this text is already in the conversation, do not load skill-router again.

1. No skills: small talk, questions about Claude and its settings, git operations, short follow-ups on finished work.
2. Otherwise take every row whose situation matches; a matching word alone is not a match. Add skills in the order decide → write → build → check, each loaded before its stage.
3. A skill is loaded once per conversation. Already loaded above: follow it, do not load it again.
4. Do not name skills in the reply, unless the user's instructions ask for it.

| Task | Skills |
|---|---|
| Design or product question, even a short one: layout, sizes, color, states, mockup or screenshot review, metrics, hypotheses, interviews, specs, backlog | brain; + knowledge-base for a contested question, fact or norm |
| Russian text: interface, marketing, documentation, README | god-writer |
| Code: write, fix, simplify, review, audit | clean-code |
| Figma mockup to code | verstak → clean-code → fixing-accessibility |
| UI code without a mockup: page, demo, prototype, component | clean-code + baseline-ui → fixing-accessibility; first brain if the design is not decided, god-writer if there is Russian text |
| Animation in code, or it stutters | + fixing-motion-performance |
| Public page: title, Open Graph, favicon, SEO | + fixing-metadata |
| Audit of an existing interface in code, plan for another agent | improve-ui + brain |
| Describe a product's visual style as DESIGN.md | create-design-md |
| Compare variants side by side on a canvas | create-canvas |
| Showcase of the project's existing components | component-canvas |
| Video about a feature from mockups; sound for any video | feature-motion; + fx for a ready effect (wave, liquid, text by letter, glide, voice), god-writer for Russian on-screen text |
| Demo video of a working iOS app in Simulator | showtime |
| Promo from a ready iPhone screen recording | telegram-style-video |
| New clip, storyboard, visual concept or image prompts; the user asks for references or past decisions | + design-references: asks before downloading |

Video: the source decides, not the word «видео». Source unclear or several at once: read `references/video.md`. Any finished video goes through the shared compression, feature-motion §7.6.

Conflict: the user's data, mockup, brand and stack win; then brain, knowledge-base and god-writer; then verstak, clean-code, feature-motion and fx; then the rest. Stack rules of baseline-ui and the like (Tailwind, motion/react, Base UI) apply only in a project on that stack; their bans (no gradients, no animation unless asked) do not override a brand brief or a video.
