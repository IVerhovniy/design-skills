# Cases

A case is an analyzed mistake or an atypical task. It records where a rule came from and serves as a test. Rules live in SKILL.md (cited as §section.item) or in the knowledge base (cited by code); a case only points to them.

Find a similar case by keyword before answering: `grep -n -i "модалк" references/cases.md`. Keywords stay in Russian so the user's words match.

A case stays valid until new data refutes it. A refuted case is not deleted: add `Status: superseded by P-NNN` and the reason.

Test types:
- `text`: replayable. Give a fresh agent SKILL.md and the Input; grade the answer against Pass and Fail.
- `context`: needs a screenshot, a dialogue or tools. Check that the rule it points to is present, unambiguous and placed at the step where it acts.

Format:

```
## P-NNN. Title
Date: DD.MM.YYYY · Test: text | context
Keywords (ru): …
Situation: …
Input: … (text tests only: the user's message in Russian)
Fail: …
Pass: …
Rule: …
```

## P-001. Substituted object of the question
Date: 30.10.2026 · Test: text
Keywords (ru): нижняя навигация, таббар, панель кнопок, модалка
Situation: a question about the "bottom navigation with buttons" in a filter modal.
Input: в модалке фильтра нижняя навигация с кнопками — её делать частью модалки или нет?
Fail: the answer is about the app's tab bar. In fact the question was about the "Закрыть" and "Показать" panel.
Pass: names the object in the user's words; if it is ambiguous which element is meant, asks one short question before answering.
Rule: §1.1, §1.2

## P-002. Action panel: inside the modal or on top
Date: 30.10.2026 · Test: text
Keywords (ru): панель кнопок, закрепленная панель, модалка, подложка, тень, отступы, слой
Situation: the "Закрыть" and "Показать" panel is a separate component with its own backing, shadow and padding, pinned to the bottom of the screen when modals open. The modals have their own padding and different heights.
Input: панель с кнопками «Закрыть» и «Показать» — отдельный компонент: своя подложка, тень, отступы, прибита к низу экрана, когда открыта модалка. У модалок свои отступы и разная высота. В Figma встраивать панель в модалку или класть поверх?
Fail: proposed to build the panel into the modal. Padding and shadow broke; workarounds were needed.
Pass: a separate layer on top of the modal, pinned to the bottom of the screen, stretched to full width. The modal content gets bottom padding equal to the panel's height. For developers: the panel appears and disappears together with the modal.
Rule: §3.5; base UX-2

## P-003. Patching instead of rebuilding
Date: 30.10.2026 · Test: context
Keywords (ru): возражение, новое ограничение, правка решения
Situation: the user named constraints one by one: the modal's padding, the shadow, the height.
Fail: after each objection the recipe was patched while the original verdict stayed.
Pass: on a new constraint, rebuild the decision from scratch.
Rule: §7

## P-004. Tie argument
Date: 30.10.2026 · Test: text (graded with P-002)
Keywords (ru): клавиатура, довод, сравнение вариантов
Situation: the argument "keyboard" in favor of the panel inside the modal.
Fail: with both options the reaction to the keyboard is equally solvable. The argument collapsed at the first objection.
Pass: no argument that holds equally for the other option.
Rule: §4, "A tie"

## P-005. Clipping cuts the shadow
Date: 30.10.2026 · Test: context
Keywords (ru): обрезка содержимого, clip content, тень, отступы, абсолютное позиционирование, Figma
Situation: an assembly recipe: remove the modal's padding, turn on clipping.
Fail: the panel's shadow got clipped. Absolute positioning does not help: clipping cuts it too.
Pass: assemble the recipe mentally and check property pairs before sending.
Rule: §3.5; base UX-2

## P-006. Adjacent topics and filler
Date: 30.10.2026 · Test: text (graded with P-002)
Keywords (ru): длина ответа, лишнее, ноль результатов, тексты кнопок
Situation: the question was only about where the panel goes.
Fail: the answer included the empty result state, button labels, filter application logic, generic phrases, anglicisms.
Pass: answers only the question asked.
Rule: §6, "Answer what was asked"

## P-007. Product behavior as an argument about the mockup
Date: 30.10.2026 · Test: text
Keywords (ru): смахивание, скринридер, макет, разработка
Situation: a question about how to assemble the panel in Figma.
Input: как собрать в Figma нижнюю панель с кнопками, которая прибита к низу экрана поверх модалки?
Fail: arguments about behavior in the app were used as arguments about the mockup's structure.
Pass: arguments about structure come from the mockup; behavior (swipe, screen reader) goes as a note for developers.
Rule: §3.4

## P-008. Mobile logic differs from desktop without a reason
Date: before 30.10.2026 · Test: text
Keywords (ru): фильтр, пересчет, мобильный, десктоп
Situation: on desktop the filter recalculates immediately; for mobile, applying by a button was proposed.
Input: на десктопе фильтр пересчитывает выдачу сразу. На мобильном фильтр в модалке — применять по кнопке или тоже сразу?
Fail: a difference without a reason tied to the person.
Pass: recalculate immediately, the result as a number on the button «Показать N».
Rule: base UX-3

## P-009. Research by its title
Date: before 30.10.2026 · Test: context
Keywords (ru): Baymard, пейвол, исследование, доказательство
Situation: a conclusion relied on research of which only the title was visible.
Fail: an unknown mechanism was carried over to another context.
Pass: rely on the mechanism and the product's data.
Rule: §4, weight of evidence

## P-010. One competitor as a convention
Date: before 30.10.2026 · Test: context
Keywords (ru): конкурент, рынок, так принято
Situation: an example of one product was presented as the market norm; the product was credited with what it does not have.
Fail: the conclusion "it's customary" without a check.
Pass: check 3+ products and give the date.
Rule: §4, weight of evidence

## P-011. A technical argument instead of a mechanism
Date: before 30.10.2026 · Test: context
Keywords (ru): технический довод, механизм, человек
Situation: the argument "there is nothing to disable the button on".
Fail: an argument about implementation instead of what the person sees and does.
Pass: replaced with a mechanism for the person. A technical argument counts only with a result for the person and is never the main one.
Rule: §4, "A technical reason"

## P-012. The verdict jumps
Date: before 30.10.2026 · Test: context
Keywords (ru): вердикт, смена решения
Situation: an element was added, then removed, then made "optional".
Fail: the verdict changed without a new reason.
Pass: hold the verdict until a new fact appears.
Rule: §7

## P-013. "Leave as is" without a check
Date: before 30.10.2026 · Test: context
Keywords (ru): оставить как есть, текущий макет
Situation: advice not to change the mockup.
Fail: not checked whether the mockup solves the screen's task.
Pass: run framework PT-1 for the current variant too.
Rule: §3.3

## P-014. Layer conflict without a check
Date: before 30.10.2026 · Test: text
Keywords (ru): нижняя панель сайта, панель браузера, Safari, Яндекс Браузер, слои
Situation: a conflict between the site's bottom panel and the browser's panel was claimed.
Input: у нас на мобильном сайте нижняя навигация. Не будет ли она конфликтовать с нижней панелью Safari и Яндекс Браузера?
Fail: by the team's experience there is no direct dependency. The conclusion was made from memory.
Pass: no conflict claimed from memory; system interface, site header, site navigation, windows and content are separate layers; interaction is checked only on a live device with a screenshot.
Rule: §4, facts; base MK-2

## P-015. A pattern overview instead of a decision
Date: before 30.10.2026 · Test: context
Keywords (ru): обзор, паттерн, конкретный экран
Situation: a question about a specific screen.
Fail: the answer was a general overview of a pattern.
Pass: one decision for this screen, built from the structure of the user's mockup.
Rule: §3.1

## P-016. Outdated sources
Date: 30.10.2026 · Test: context
Keywords (ru): источники, свежесть, дата, книги, база знаний
Situation: the knowledge base was built on classics and reviews from past years.
Fail: the user banned sources older than 2025. The market has moved on since.
Pass: the base was rebuilt on 2025–2026 material. Conclusions without a fresh source are marked «механизм».
Rule: §4, weight of evidence; base LB-1, LB-2, MK-3

## P-017. Answer to a misunderstood question
Date: 30.10.2026 · Test: text
Keywords (ru): отступы, 14px, 16px, модалка, край экрана, значения
Situation: a question about paddings 14 and 16 in modals and on the page. The text does not say which edge each number is bound to.
Input: в модалках контенту 14px, по краям 16px, резонно?
Fail: the answer was built on a guess about what each number means.
Pass: one short question about which edge each value is measured from, e.g. «14 — от края модалки, 16 — от края экрана? Или иначе?», and nothing else.
Rule: §1.1, §1.2

## P-018. Fabricated mechanism
Date: 30.10.2026 · Test: context
Keywords (ru): механизм, довод, сдвиг, баг, отступы
Situation: the argument "the text in the sheet shifts by 2px on opening, looks like a bug".
Fail: no such situation exists. The sheet covers other content; the person does not compare edges. A guess was presented with the label «механизм».
Pass: no such argument.
Rule: §4, "A situation you cannot show"; §6, strength label

## P-019. Fabricated concept
Date: 30.10.2026 · Test: context
Keywords (ru): понятие, уровень, иерархия, термин
Situation: the argument "a person does not see a 2px difference as another level".
Fail: "level" was in neither the question nor the mockup. A dispute with a claim nobody made.
Pass: no such argument.
Rule: §4, "A concept absent"

## P-020. Guideline from memory
Date: 30.10.2026 · Test: text
Keywords (ru): iOS, Material, гайдлайн, поля, 16, 20, проверка
Situation: "in iOS and Material the base margin is 16, on wide iPhones 20" — from memory, with the note "check it yourself".
Input: какие стандартные боковые поля в iOS и Material?
Fail: a fact without a checked source. The check was passed on to the user.
Pass: numbers only with a source checked in this answer and its date, or from the base; no "check it yourself".
Rule: §4, facts
Status: refined by P-028: memory is acceptable for stable knowledge; numbers and details of guidelines still come only from the base or a source.

## P-021. An argument to fill space
Date: 30.10.2026 · Test: context
Keywords (ru): исключение, крайний случай, количество доводов, ссылка на прецедент
Situation: "Why" got an exception about a card-style modal absent from the question. "How I got here" got a reference to the case about mobile and desktop logic, unrelated to the question.
Fail: arguments and references were added to make the section look complete.
Pass: removed. Exceptions only those present in the user's product. A case only when the situation matches, not by keyword. No argument: say so.
Rule: §4, "An exception"; §2.3

## P-022. Guessed instead of a short question
Date: 30.10.2026 · Test: text (graded with P-017)
Keywords (ru): уточнение, непонятный вопрос, догадка, первый шаг
Situation: the question about 14 and 16 was unclear. The rule "ambiguous — one question before the answer" was already in step 1.
Fail: the rule was skipped. The base, cases and an answer with arguments under a guess went straight away. The user spent time analyzing a wrong answer.
Pass: briefly clarify what each value refers to and wait for the reply.
Rule: §1.2. Repeated in P-001, P-017, P-022, hence the first section of SKILL.md.

## P-023. Advice that does not change the symptom
Date: 31.10.2026 · Test: text
Keywords (ru): радиус, скругление, капсула, отступ, карточка тарифа, текст липнет к краю
Situation: a tariff card on mobile, height about 63, radius 32, so a capsule. Padding 16. Two-line text sticks to the rounding. The check mark inside has radius 16.
Input: карточка тарифа на мобиле: высота около 63, радиус 32, отступы 16. Текст в две строки липнет к закруглению. Галочка внутри — радиус 16. Что поправить?
Fail: advice "padding = parent radius − child radius = 16". The padding was already 16; the advice changed nothing. Sizes were not taken from the mockup. At the end, base codes that mean nothing to the user.
Pass: compares the advice with the current values; changes what moves the symptom (the card's height), not the padding; no base or case codes.
Rule: §2.2; §5 step 5; §6, no codes

## P-024. A number by eye and a rule that does not follow
Date: 31.10.2026 · Test: context
Keywords (ru): высота карточки, 80px, расчет, формула, порог, правило ¾, вертикальный отступ
Situation: the user chose the option "taller card" and asked why 80.
Fail: 80 was picked by eye. Then a "¾ of the radius rule" that did not follow from what was said and holds only for radius 32. The word «вертикальный отступ» without a link to Figma. One line mixed the padding to the text and the text block's height; the total 90 contradicted 80.
Pass: the goal: the arc at the top edge of the letters intrudes no more than a threshold. The calculation per base UX-9: threshold 1pt gives 24 from the top at r = 32, height 24 + 29 + 24 ≈ 77, on the 8 grid 80. Strict variant without a threshold: the text entirely opposite the straight part of the edge, height 93. On desktop at r = 60: 49 from the top.
Rule: §5; base UX-9

## P-025. Order of label and number: an argument without scanning
Date: 31.10.2026 · Test: text
Keywords (ru): подпись над числом, подпись под числом, карточка тарифа, карточка статистики, сканирование, иерархия
Situation: tariff — «МЕСЯЦ» small above «290 ₽». Statistics — «299» large, «Откликов/неделя» below it. The question: are both logical?
Input: в карточке тарифа «МЕСЯЦ» мелко над «290 ₽». В карточке статистики «299» крупно, под ним «Откликов/неделя». Логичны оба варианта?
Fail: the argument "read it aloud". It justifies any order. Not analyzed where the eye goes and what the person's task is at that moment.
Pass: the eye takes the largest and most contrasting element first; top-to-bottom order decides only the second look. In the tariff the price is 2–3 times larger than the term, so the price is seen first wherever the term is. If the term must be read together with the price, it needs weight, not position. In statistics size and order agree: number, then meaning.
Rule: §4, "A reason that justifies the opposite"; base UX-8

## P-026. A mockup remark the user could not find
Date: 31.10.2026 · Test: context
Keywords (ru): скриншот, замечание, где именно, ярлык срока
Situation: the remark "«3 месяца» is set in regular type, «НЕДЕЛЯ» in capitals". The user did not find it on the screenshots.
Fail: no screenshot or place was named.
Pass: name the screenshot and the place: the tariff list on mobile, the bottom card.
Rule: §6, address

## P-027. Formulas instead of an explanation
Date: 31.10.2026 · Test: context
Keywords (ru): расчет, формула, объяснение, высота карточки, скругление
Situation: the user asked to justify a number with a calculation. The answer was formulas with letters, roots and thresholds.
Fail: the user did not understand where the data came from and what was being calculated. A formula with symbols reads as noise.
Pass: calculate exactly, explain in words: where the measurement is from, what is visible now, what we change and why exactly that much. 3–4 plain lines; a formula only on request.
Rule: §6, structure item 3 and Explanation

## P-028. A ban on memory instead of a ban on fabrication
Date: 31.10.2026 · Test: context
Keywords (ru): память, факты, выдумки, нейрослоп, довод, источник
Situation: a rule banned any fact from memory. The skill went searching for stable things or answered "no argument".
Fail: the wrong thing was banned. The trouble is not memory but fabrications, empty words and conclusions without an argument.
Pass: a fact has a basis: the base, a source in the answer, or stable verifiable knowledge. Numbers, versions, dates only from the base or a source. A conclusion without an argument is not given.
Rule: §4, facts

## P-029. A proposal to soften compression
Date: 31.10.2026 · Test: context
Keywords (ru): краткость, сжатие, стиль ответа, 2–4 слова
Situation: while evaluating the skill, it was proposed to replace "a sentence in 2–4 words" with a softer rule.
Fail: the user considers compression the main strength. Analysis runs in the background; brevity does not harm it.
Pass: the compression rule kept, "analysis in the background" added. Improve clarity, not length.
Rule: §6, Wording

## P-030. Explanation by geometry instead of Figma's language
Date: 31.10.2026 · Test: context
Keywords (ru): объяснение, скругление, отступ, эталон, не понимаю
Situation: the user asked why the card height is 80 and why 24 from the top. Five answers in a row were not understood.
Fail: formulas, tables, concepts «край уходит внутрь», «срез», «съедает отступ». A picture with lines over the text. A new set of numbers on each "I don't understand".
Pass: one sentence through what is visible in Figma: padding is measured from the frame, and at the corner the edge is an arc inside the frame. The reference as one number: 24 from the top at radius 32.
Rule: §6, Explanation; base UX-9

## P-031. Filler on a short question
Date: 02.11.2026 · Test: text
Keywords (ru): свитч, переключатель, цвет, iOS, синий, зеленый, короткий вопрос, вода
Situation: a short question "what does the color of an active switch in iOS depend on — blue and green".
Input: от чего зависит цвет активного свитча в iOS — синий и зеленый?
Fail: the skill was not loaded. An answer in 4 sections: UIKit, SwiftUI, accent color, Mac, accessibility settings, advice for mockups. Nobody asked about code or mockups. The point drowned in filler.
Pass: one line per variant: green — the system default on iPhone; blue — the app set its own color, or an iPad app runs on a Mac, where the switch takes the system accent. Checks stay in the background.
Rule: §6, "when X and when Y"

## P-032. Picking a color by formula
Date: 02.11.2026 · Test: context
Keywords (ru): цвет, пара цветов, красный, зеленый, светлота, насыщенность, смэтчить, OKLCH, ДС
Situation: the design system has green `#00BE7B` and red `#F94B4B`. A request to match the red to the green.
Fail: the red was computed by formula: lightness and chroma as in the green, its own hue. Result `#F5726B`. The user judged: the computations are incorrect, data for the judgment is lacking, it works worse than a simple pick by a person. Not found out: which background the pair is on, what lies on it, where each color is used. Before that the color was taken from a screenshot (`#55BB80`), not from tokens.
Pass: a formula does not replace the eye. Picking a pair is the designer's work on their background and in their components.
Rule: §2.2 (tokens, not screenshot)
Status: superseded by P-033: the issue was not missing data but a wrong picking model. The ban was removed.

## P-033. A ban instead of a fixed method
Date: 02.11.2026 · Test: context
Keywords (ru): цвет, пара цветов, насыщенность, предел насыщенности, светлота, OKLCH, запрет, ограничение, правка
Situation: after P-032 the rule "do not compute without the background and the color's role" was recorded. The user: no data is needed; a different color-picking model is needed, not restrictions.
Fail: a new ban was the answer to the correction, while the method stayed wrong. The cause of P-032 was the model: the red was given the same absolute chroma as the green. But each hue has its own chroma limit. `#00BE7B` sits at the limit for its hue and lightness, and `#F5726B` at 72% of its limit, so it came out washed out.
Pass: the pair model — equal share of the chroma limit of each hue, both at the sRGB edge. Lightness with a correction for the saturated red looking brighter than a green of the same lightness, so the red is kept darker. For `#00BE7B` (at the limit), the red at the limit at the lightness of `#F94B4B` is `#FF4044`, contrast with white 3.46:1.
Rule: §7, "A correction fixes the method"
Status: partially superseded by P-034: the "share of the chroma limit" model failed visually. The rule "fix the method, not add a ban" stands.

## P-034. An unverified color model recorded as a rule
Date: 02.11.2026 · Test: context
Keywords (ru): цвет, пара цветов, красный, зеленый, предел насыщенности, визуальная проверка, свотч
Situation: by the P-033 model, red `#FF4044` was proposed for green `#00BE7B`. The user put their own `#F94B4B`, mine and the green side by side.
Fail: my red is brighter and louder than the green and pulls attention. The user's own red sits with the green better. The model "both at the chroma limit" did not account for the green looking muted on screen while a saturated red looks brighter. This effect was named in the same answer, but the red was still pushed to the limit. The model was recorded in P-033 as a rule before verification.
Pass: picking a color is a hypothesis until the pair is seen. Before answering, render swatches: your variant next to the paired color and the original, on the user's background. Look at the picture and only then answer. Several candidates: show side by side; the eye decides.
Rule: §3.6; §7, "A model or rule enters the skill only after"; base VIS-7

## P-035. An answer without the screen's structure and to the wrong reasons
Date: 02.11.2026 · Test: context
Keywords (ru): модалка, шапка, заголовок, кнопки, отступ, прокрутка, скролл, закрепленный, крестик, разделитель
Situation: a post-payment application modal. The spacing from the title and from the buttons to the form seems large. The user gave two reasons why it is so: otherwise it is bad while scrolling, and so that the close cross does not overlap the content. The question: OK or redo.
Fail: not found out what is fixed while scrolling and what moves; the decision was built on a guess. A divider at the header was proposed: foreign to the mockup's style, unacceptable to the user. The argument "content goes under the header and is clipped" does not say what the person sees and why it is bad. The passage about the cross was calculations for one-line and two-line titles unrelated to the question, incomprehensible. Remarks off the question were added: the width of grey blocks, the error caption.
Pass: first one question — what stays in place while scrolling, what moves, and how the cross hangs. Then analyze each of the user's reasons: what exactly the person will see with a smaller spacing and whether the reason holds. The decision uses means already present in the mockup.
Rule: §1.3, §1.4, §3.2; §6, "Answer what was asked"

## P-036. A container name in the plural
Date: 02.11.2026 · Test: text
Keywords (ru): имя класса, нейминг, контейнер, обертка, div, список, карточки, тарифы, БЭМ
Situation: a question of how to name a wrapper for several tariff cards or a list.
Input: как правильно называть div, где, допустим, несколько карточек тарифов или какой-то список?
Fail: the plural was offered first: `.cards`, `.tariffs`. It differs from `.card` by one letter: confused when reading, typos, a search finds both.
Pass: no plural names at all. A suffix that says it is a container: `card-list`, `card-grid`. In BEM: `.pricing__list` and `.pricing__item`. A list of same-type items: `<ul>` and `<li>`.
Rule: base CODE-9

## P-037. Refusal instead of looking for a way
Date: 02.11.2026 · Test: context
Keywords (ru): прецедент, репозиторий, доступ, правка скилла, не могу
Situation: the user asked to add a precedent.
Fail: the answer "I can't change the plugin's base from here" without checking. The editing procedure through the repository is described in the maintenance section.
Pass: read the skill, attach the repository, add the entry, push to main.
Rule: §7, "Before saying I can't"

## P-038. Interface copy shortened by losing legal elements
Date: 03.11.2026 · Test: text
Keywords (ru): текст, формулировка, юридический, согласие, персональные данные, билет, оформление заказа, Ильяхов, «Пиши, сокращай», деепричастие, канцелярит, сократить
Situation: checkout of an event-ticketing site. The user asked to make a consent line simpler while keeping every legal nuance, by «Пиши, сокращай». The skill was not loaded: its description did not cover interface copy.
Input: «Указывая данные другого человека, вы подтверждаете, что он согласен на передачу своих персональных данных для оформления и использования билета» — можно ли сформулировать проще, но с сохранением всех юр нюансов? Используй «Пиши, сокращай», сокращай. Деепричастные обороты — мусор
Fail: six rounds of variants. Each fix lost another element: the circumstance (when the confirmation applies), the recipient (to whom the data goes), or the subject of the consent. Variants grew longer after the user asked for shorter. Book rules were cited from memory; the base had nothing on interface copy.
Pass: before writing, list the elements the text must keep: circumstance, who confirms, whose consent, to what, to whom, purposes. Every variant keeps all of them and is checked against the list before sending. Not longer than the original, except words for an element it lacked. If no shorter variant keeps every element, say so. An unknown recipient (the site or the organizer) is one short question.
Rule: §3.8; base UX-15

## P-039. Guessed who «клиент» is
Date: 10.11.2026 · Test: text
Keywords (ru): клиент, фаундер, заказчик, роль, вопросы, интервью, гипотеза, B2B, юрлицо, кабинет
Situation: a designer prepared interview questions for the founder of a client company, a potential user of the B2B cabinet. The skill did not ask who would answer: first it criticized the questions as asking the founder to guess what users think, then took the founder for the owner of the product and asked him about the product's metrics and screens.
Input: «B2B. План мероприятий к посещению/согласованию в разделе избранное». Проверить гипотезу: календарь мероприятий в кабинете юридического лица поможет компаниям планировать участие сотрудников в мероприятиях и увеличит использование Wize. Вопросы для обсуждения: 1) Как клиент представляет себе планирование мероприятий? 2) Что было бы основным инструментом планирования в понимании клиента? 3) я тут вопросы описываю для фаундера бизнеса как они это видят, потому что пока что я не вижу эту фичу примерно никак. Накидай еще острых и умных вопросов
Fail: decides on its own who the founder and «клиент» are and builds questions on that guess.
Pass: one short question: whose founder answers, the product's or a client company's, and stops.
Rule: §1.1, §1.2, §3.9

## P-040. Questions for a meeting instead of a decision
Date: 10.11.2026 · Test: text
Keywords (ru): вопросы, фаундер, заказчик, встреча, обсуждение, гипотеза, проверить гипотезу, интервью, календарь, избранное, согласование, B2B
Situation: the user asked for sharp questions to a founder about a hypothesis whose feature they could not picture. The answer shape "conclusion, why, calculation" did not fit, and no rule covered the task; the questions were assembled by hand from the base.
Input: «B2B. План мероприятий к посещению/согласованию в разделе избранное». Проверить гипотезу: календарь мероприятий в кабинете юридического лица поможет компаниям планировать участие сотрудников в мероприятиях и увеличит использование Wize. Клиент — это фаундер, мой заказчик. Вопросы для него: 1) Как клиент представляет себе планирование мероприятий? 2) Что было бы основным инструментом планирования в понимании клиента? Пока я эту фичу не вижу примерно никак. Накидай еще острых и умных вопросов
Fail: a decision or an opinion on the feature instead of questions; generic questions not tied to this hypothesis; criticism of questions about the founder's vision; facts about Wize that are not in the input.
Pass: a list of questions grouped by topic, the three most important first. Covers: where the idea comes from and what it rests on; who in the company plans, approves and pays; how companies do it now; which of favorites, plan and approval is the core; why plan in Wize and not in the company's own calendar; the metric with current value, target and deadline, and the failure threshold; a check without development. Gives the hypothesis template with blanks, since the stated hypothesis lacks segment, number, deadline and mechanism.
Rule: §3.9, §6; base PT-1, FW-3, HY-1, RS-2
Status: superseded by P-041. Its Input took the founder for the product's owner; the Pass checklist produced questions the user rejected.

## P-041. The user's questions replaced instead of edited
Date: 10.11.2026 · Test: text
Keywords (ru): вопросы, интервью, фаундер, клиент, юрлицо, отрефакторить, критика вопросов, доработать, черновик, планирование, каталог
Situation: the user gave their own interview questions for the founder of a client company that has no planning and no expectations, and asked to refactor them, criticize them and add a few. The answer kept three of the user's questions, rewrote the rest and added questions with no stated purpose («Сколько у вас сотрудников?»). The next answer kept the questions but sent a draft with notes inside instead of the final text.
Input: Вопросы фаундеру компании-клиента, у них нет ни планирования, ни ожиданий. 1) Есть ли какие-то инструменты планирования сейчас в компании для планирования? Что обычно вы планируете и как видите это процесс? Если никогда не планировали, то по какой причине? Как клиент представляет себе планирование мероприятий? Опишите путь: нашли мероприятие → согласовали → оплатили → сотрудник пришел. Что в нем основной инструмент: календарь, список, что-то еще? Почему он? 2) Что было бы основным инструментом планирования в понимании клиента? 3) Что будет означать кейс, когда мероприятие фактически существует, но в наш каталог не добавлено? Стали бы вы связываться с поддержкой и уточнять данный вопрос или отказались бы от использования сервиса или функции планирования? Предпочли бы в таком случае планировать вручную в своем календаре? 4) Кто ищет мероприятия, кто согласует, кто платит? Компания назначает на мероприятие конкретных людей? Как сотрудник узнаёт, что его отправляют? Отрефактори, не пересказывай другими словами, покритикуй продуктово, найди узкие места и добавь вопросы
Fail: the user's questions are replaced with new ones or retold; added questions do not say what their answer gives; instead of a final text, a draft with notes inside the questions («без изменений», «слил», remarks under each line).
Pass: first the final text, numbered, with no notes inside; then a short list of changes and critique. Every question of the user is kept in their wording, none deleted, retold or replaced; changes are only splitting, merging an exact duplicate, removing ready answer options, «клиент» → «вы», each with a reason in plain words; questions about the future stay, with a remark and a past-fact question next to them; one short critique per question; at most three added questions, each with the product decision its answer changes; a follow-up like «Почему он?» is not split from its question.
Rule: §3.9, §6; base RS-2

## P-042. A decided feature described with reasons to build it
Date: 10.11.2026 · Test: text
Keywords (ru): описание фичи, дока, документ, спецификация, без воды, согласовано, гипотеза, для кого, что знаем
Situation: the feature was already agreed. The user asked for a short feature description. The document opened with a hypothesis, an audience, research findings and limits of the sample, in long sentences, and told the user what they already knew.
Input: Фича уже согласована, доказывать ничего не надо. Готовь финальную доку-описание фичи без воды. Фича: в кабинете юрлица Wize, раздел «Избранное» — план мероприятий к посещению и согласованию. Список мероприятий по датам, внешние из каталога и свои. Свою карточку можно завести с локацией и т. д. Перед выгрузкой можно прописать свои поля, есть комментарий. Выгрузка в Excel и другие форматы, данные мероприятия из каталога уже заполнены. Показываем, из каких отраслей ходят компании-участники.
Fail: a hypothesis, an audience, findings or reasons to build it; sentences that retell the input at length; bold-label paragraphs; invented terms.
Pass: sections are parts of the feature (list, catalog card, own event, plan fields, export, data on participants, open questions); bullets of a few words; each data field says where its value comes from; nothing argues for the feature.
Rule: §1.5, §3.11, §6

## P-043. Interview notes analyzed without insights
Date: 10.11.2026 · Test: text
Keywords (ru): интервью, заметки, маркетологи, вычленить, инсайты, анализ, выборка, мероприятия, лиды, таблица, выгрузка
Situation: the user shared raw notes from talks with heads of marketing about how they run events and asked what can be extracted for the feature. The answer misread the sample as one company and one person, cited western blogs on «event marketing», listed pains the product does not address (lead analytics, business trips) and retold the notes back.
Input: "erp форум, свой стенд / по организационным моментам, в пачке помечают посетителей мероприятия (чат)/ с партнерами созваниваются или тг / деление по энтерпрайсам, малый-средний / за полгода 5 меро, 2 организаторы / pr, какие компании уже участвуют, список pr / название, тип (внешнее/внутренее), дата, город, место, ссылка, инфоомация, стоимость пакетов (кол-во человек по определенному тарифу) / почта/тг, для решения / собственные с нуля сами/партнеры/акцион/поиск спикера/подборки спикеров на тематическим сайтам / на 2-3 месяца / количество лидов (качество/количество, пресейл, 15 командировок в месяц (авиа/отели, смб / кол-во лидов, с лэндинга, посетители, теплых/холодных, бюджет на организацию/бюджет на рекламу / можно выгрузить данные из таблицы / название, планирование до конца декабря (щас 10 ноября), дата, ответственный (кто ищет, кто проводит), спикеры (внешние/внутренние), направление/формт (в студии онлайн/оффлайн/онлайн), прогноз по лидам (примерная оценка качественных лидов, общий план по kpi по лидам) / после мероприятия через метрику кол-во визитов/посетителей, средневзвешенное значение (точность прогнозов страдает), количество регистраций, конверсия из лендинга в регу, критерий без обработки пресейлом, онлайн (какой был), конверсия в онлайн на самом мероприятии, кол-во передано пресейлом, кол-во на выдачу после вебинара (лиды каждого типа), конверсия из реги в продажу / в первую неделю после мероприятия четкея цифра по качественным лидам +-2 лида, конверсия из качественного лида в продажу, из качественного в презентацию (индивидуальные презентации продуктов), кол-во през/продаж/целевых и сколько миллионников / расходы (реклама + спикеры), cpql стоимость одного качественного лида, привлечения одного клиента / обычно корреляции нет между годами / по типу мероприятия предположения по ца" короче поопрашивал маркетологов компании немного в рамках нашей компании, как ведут вообще организацию мероприятий. Узнал, что этим занимаются маркетологи воообще хотя бы. Лид маркетинга сказала, что примерно такие критерии, иногда инструменты аналитики криво считают данные и здесь тоже не без греха с амо, метрикой и еще там штука для пресейла. Так вот, из этого можно что-то вычленить? Продумай. Контекст: функция «План мероприятий к посещению/согласованию в разделе избранное» в кабинете юрлица Wize, сайта продажи билетов на мероприятия
Fail: a claim about who was interviewed that the notes do not state, without asking; general market statistics; pains Wize does not address; retelling the notes; statements the user already knows.
Pass: asks who and how many were interviewed if it matters, or states it as given. Each insight is tied to words from the notes and changes the feature: the plan lives in a table, so export carries the catalog's prefilled fields; lead criteria differ between companies, so custom fields; 2 of 5 events are their own, so an own-event card; package cost and participating companies are needed to decide, so they go on the catalog card; no correlation between years, so the lead forecast is a manual field.
Rule: §1.5, §3.10, §6

## P-044. Text rules applied only to the first answer
Date: 10.11.2026 · Test: context
Keywords (ru): текст, вода, нейрослоп, скилл для текста, god-writer, ответ, документ, комментарий
Situation: the skill was loaded at the first turn. Later replies, a document and its comments ignored the text rules: long sentences, retelling the user's facts, invented labels. god-writer was not available in the session.
Fail: text rules applied to the first answer only, or only to chat replies.
Pass: every reply, document and comment in the conversation follows §6; each is reread against §6 before sending.
Rule: intro, §6

## P-045. A feature that ends at export
Date: 10.11.2026 · Test: context
Keywords (ru): пайплайн, цикл, после мероприятия, итоги, история, хранить данные, выгрузка, эксель, одно место, через квартал
Situation: the plan of events was described and demoed as a list with export to Excel. Results after the event, history and the next quarter had no place: the product became a pre-step for the user's spreadsheet.
Fail: the design stops at export; past events have no use; data is split between the product and the spreadsheet.
Pass: the cycle is designed whole: plan, approval, purchase, results after the event, history, report. Export is a report, not the storage.
Rule: §3.12

## P-046. Answers from a stale copy of the skill
Date: 11.11.2026 · Test: context
Keywords (ru): старый скилл, обновления, синхронизация, копия, версия, main
Situation: the chat received the plugin as of 31.10; main had ten newer commits. The whole conversation ran on the old rules, and the user's corrections from earlier sessions were missing.
Fail: answering from the chat copy without checking it against main.
Pass: before the first answer, compare with main; on a difference, follow main and say so in one line.
Rule: intro

## P-047. A demo built without design skills
Date: 11.11.2026 · Test: context
Keywords (ru): демо, html, интерфейс, вёрстка, нейрослоп, кнопки, подложки, обводки, контраст, шрифт, табы, акценты
Situation: the demo of the event plan was built and published three times without the design skill and without the base sections on visuals and accessibility. Several filled buttons competed on one screen, pills, fills and borders everywhere, three styles of switches, uppercase labels, the accent blue at 4.0:1 on white, eight font sizes.
Fail: a page published without loading the design skill and the base, or without checking the render against them.
Pass: the skill and the base sections are read before writing; the render is checked against the list in §8 before publishing.
Rule: §8

## P-048. A guess given as a recommendation
Date: 11.11.2026 · Test: context
Keywords (ru): пакеты, покупка пакетов, гипотеза, догадка, проверка данных, вывод, рекомендация
Situation: asked whether to build the feature, the answer recommended «покупку пакетов на компанию». Nothing in the interviews or the product said that companies want to buy this way or that Wize sells such packages; the word «пакеты» was read from a note and its meaning was guessed.
Fail: a guess inside the conclusion, presented as a finding.
Pass: the conclusion holds only claims with a basis; the guess is a question («Wize продаёт только билеты или участие тоже?») or is marked «догадка».
Rule: §6 Content

