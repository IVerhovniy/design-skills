---
name: design-references
description: "The owner's archive of design references: clips by other designers, own finished clips, storyboards, ChatGPT image prompts, and what was approved or rejected and why. Use before new visual work (a clip, storyboard, visual concept, image prompts) to ask whether the references are needed, and whenever the user asks for them. Triggers in any language, matched by meaning: «референсы», «подними референсы», «что мы делали раньше», «как в прошлом ролике», «промпты для картинок», «что я отклонял», «/design-references»."
---

# Design references

The archive is not in the plugin: it is a zip of about 40 MB in the `references` release of `IVerhovniy/design-skills`. Download it only after the user says yes.

## Ask first

Before new visual work, ask one question together with the other briefing questions: «Поднять референсы и решения из прошлых роликов?»

- The user asked for the references: do not ask, download.
- Already answered in this conversation, or a fix to work in progress: do not ask.
- The user said no: work without them and do not return to it.
- The download fails, for example the chat has no network: say so in one line and offer to attach the zip.

## Download

```bash
mkdir -p ~/.cache/design-references && cd ~/.cache/design-references &&
curl -fsSLO https://github.com/IVerhovniy/design-skills/releases/download/references/design-references.zip &&
unzip -qo design-references.zip
```

The files are in `~/.cache/design-references/design-references/`, outside the user's project.

## Use

1. Read `README.md`, the catalog, and `DECISIONS.md`, what was approved and rejected.
2. Look at `preview/`: 8 frames of each clip in one picture. Open a clip only when the motion matters.
3. Image prompts: the template and the working examples are in `PROMPTS.md`.
4. Tell the user in one or two lines which references you took and what from each.

- The current request wins over old decisions. «Rejected» means rejected in that clip; the general rules apply to all.
- Take the technique, not the work: do not copy another author's plot, characters or layout.
- `challenge/` and `brand/` belong to other people. Study them, do not put them into a deliverable.
