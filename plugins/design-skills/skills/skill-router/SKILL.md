---
name: skill-router
description: "Load first, before any other skill, on every request about design, product, interface, mockups, screenshots, Figma, design system, UI copy, interface or marketing text, code, layout in code, pages, demos, prototypes, canvases, animation, motion and video, sound design and SFX for video, app demos, accessibility, SEO and metadata, DESIGN.md, UI audits and handoffs, interviews, metrics, hypotheses, backlog. Picks every skill of the design-skills plugin that matches the task and combines them in one pass, so the user never has to name a skill. Triggers in any language, matched by meaning, including Russian: «дизайн», «интерфейс», «макет», «экран», «скриншот», «фигма», «компонент», «дизайн-система», «текст», «код», «сверстай», «почини», «проверь», «анимация», «моушен», «видео», «звук», «саунд-дизайн», «демо», «доступность», «SEO», «аудит», «сделай страницу», «демо», «прототип»."
---

# Skill router

The user should never have to write "use skill X". This file decides which skills of the plugin to load for a task and in what order to combine them. Answer in the user's language.

Once loaded, it governs the rest of the conversation: run the selection again on every new message, because the task can change (a question, then a document, then code, then a demo).

## Protocol

1. Restate the task to yourself in one line: what the user wants to get at the end.
2. Go through the whole table below. Mark every skill whose situation matches. A matching word alone is not a match; the situation must match.
3. Order the marked skills by stage: decide → write text → build → check.
4. Load each marked skill with the Skill tool before its stage. Load all of them; do not stop at one.
5. Run the stages. The output of one stage is the input of the next: the decision from brain sets what is built, god-writer sets the text inside it, the check skills audit the built result.
6. If two skills conflict, apply the priority below.
7. Do not name skills in the reply. Write the result in your own words.

No skill matches (small talk, a question outside the plugin): answer without skills.

## Skills

| Skill | Stage | Situation and typical phrases |
|---|---|---|
| brain | decide | Any design or product question, even a short one: layout, spacing, sizes, color, type, components, states, screens, mockups, screenshots, design system, metrics, hypotheses, interviews, specs, backlog, priorities. «как лучше», «что выбрать», «резонно?», «посмотри макет», «неверно» |
| knowledge-base | decide | A fact, number or norm is needed; a contested question; brain, clean-code or verstak refer to the base |
| god-writer | text | Russian text for an interface, marketing or documentation: buttons, errors, onboarding, landing pages, emails, README. «перепиши текст», «сократи», «как назвать кнопку» |
| verstak | build | A ready Figma mockup to code. «сверстай по Figma», «сделай как в макете», «верстка расходится с макетом» |
| clean-code | build / check | Writing, changing, debugging or reviewing code; deciding whether an element is needed at all. «почини», «не работает», «проверь код», «можно выпускать», «упрости» |
| baseline-ui | build / check | UI code written or reviewed without a Figma mockup: pages, demos, prototypes, artifacts, components. «причеши», «выглядит шаблонно», «почисти верстку» |
| fixing-accessibility | check | Any built UI with controls, forms, dialogs; «доступность», «контраст», «фокус», «клавиатура», «WCAG» |
| fixing-motion-performance | check | Animation in code: «анимация тормозит», «дергается», «плавность». Also after building any CSS or JS animation |
| fixing-metadata | check | A public page or site: title, meta, Open Graph, favicon. «SEO», «превью ссылки» |
| improve-ui | check | Audit of an existing interface in code and a plan for another agent. «аудит интерфейса», «что поправить», «расхождения с дизайн-системой», «хэндофф» |
| create-design-md | build | Describe a product's design language as DESIGN.md from a repo or a public site. «вытащи токены», «опиши стиль продукта» |
| create-canvas | build | A freeform canvas to compare variants side by side. «разложи варианты рядом», «холст» |
| component-canvas | build | A canvas of the project's existing components and variants. «витрина компонентов» |
| feature-motion | build | A promo or motion video about a feature, assembled in code from mockups, Figma screens and assets: transitions, micro-animations, music, final title. Also sound for such a video: SFX from the skill's library of recordings, layered impacts, synthesis from samples, mixing to frames. «моушен», «промо», «ролик про фичу», «шоурил», «звук для ролика», «саунд-дизайн», «SFX», «импакт», «реверберация», «шиммер», «под трек», «под бит», «синхрон с музыкой», «мокап», «3D-айфон», «полосы на градиенте», «экспорт под площадки» |
| fx | build | A ready effect for a motion scene on the GSAP timeline: the Distortion Waves reaction wave, liquid inside a shape, text rising letter by letter, an element gliding whole with motion blur, a voice-recording waveform. Also saving an accepted effect from a video into the library and combining effects. «эффект», «fx», «библиотека эффектов», «волна», «реакция», «искажение», «жидкость», «заливка формы», «текст волной», «перелёт», «смаз», «запись голоса», «сохрани эффект» |
| showtime | build | A demo video of a real working iOS app recorded in iOS Simulator: real taps, an iPhone frame, no captions. «запиши демо», «демо приложения», «запись с симулятора». Needs a Mac with Xcode; from a cloud chat only through the shell on the user's Mac |
| telegram-style-video | build | A ready iPhone screen recording the user attaches, turned into a square promo: phone mockup, calm camera zooms, tap circles, sped-up typing. «сделай видео из записи экрана», «скринкаст», «меньше зумов». Works in the chat |

## Common combinations

- Design question about a mockup: brain + knowledge-base when contested; + god-writer when the answer touches interface text.
- Page, demo or prototype from scratch: brain (decision) → god-writer (copy) → baseline-ui (build) → fixing-accessibility (check); + fixing-metadata when the page is public; + fixing-motion-performance when it animates.
- Figma mockup to code: verstak → clean-code → fixing-accessibility; + god-writer when the mockup has Russian text to check.
- Bug or review in UI code: clean-code + baseline-ui; + fixing-accessibility or fixing-motion-performance when the bug is about focus or animation.
- Audit of a live interface: improve-ui + brain for the verdicts + knowledge-base for facts.
- Video about a feature. Pick by the source, not by the word «видео»:
  - Mockups, Figma screens or no working build; music, transitions, titles wanted: feature-motion + god-writer for the on-screen text; + fx when the scene needs a ready effect (a reaction wave, liquid, text rising, a glide, a voice waveform).
  - A working iOS build and the goal is to show how it really behaves: showtime alone. Its on-screen text is the app's own text, so god-writer does not touch it.
  - A ready screen recording is attached: telegram-style-video. The app text is the app's own here too. Needs a moving camera on a showtime video: telegram-style-video takes the showtime capture as its input.
  - Real behavior inside a promo: showtime records the clip, feature-motion places it on the phone screen as footage in its original resolution.
  - The request does not say which and nothing is attached: ask one question, «Есть запись экрана, рабочая сборка в симуляторе или только макеты?», and stop.

## Last step of every video

Whichever skill made the video, the file for the user goes through one script, `feature-motion/kit/deliver.py`: up to 5 MB, up to 2048 px, 60 fps, H.264 level 5.1 at most, no B-frames. The rule and its reasons live in feature-motion §7.6. Skip it only when the user asks for another format or for the original file.

## Priority when skills conflict

1. The user's data and instructions: their mockup, brand, design system, stack.
2. brain and knowledge-base for design decisions; god-writer for Russian text.
3. verstak, clean-code, feature-motion, fx.
4. baseline-ui, fixing-*, improve-ui and the canvas skills. Their stack rules (Tailwind, motion/react, Base UI) apply only when the project already uses that stack. Their design bans (no gradients, no animation unless asked) do not override a brand brief, a feature-motion task or a showtime or telegram-style-video video.

## Origin

telegram-style-video is copied from moondiel/telegram-style-video, commit c466ac8, 15.10.2026; its description is rewritten with triggers and boundaries; the body is unchanged except the shared compression in step 5.

showtime is copied from mishanaer/showtime, commit 0fde55c, 14.11.2026, without the example videos; its description is rewritten with triggers and the boundary with feature-motion; the body is unchanged except the shared compression before delivery.


baseline-ui, component-canvas, create-canvas, create-design-md, fixing-accessibility, fixing-metadata, fixing-motion-performance and improve-ui are copied from ibelick/ui-skills (MIT, commit 65cc0ed, 14.11.2026) with descriptions extended by triggers. The original ui-skills-root router is not copied: it loads skills through `npx ui-skills`, which needs the network. This file replaces it.
