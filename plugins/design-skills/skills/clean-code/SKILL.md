---
name: clean-code
description: >
  Write, change, debug, review or audit code the disciplined way: the smallest
  complete change, reuse before writing, tests for real logic, root causes,
  evidence before "done". Use on any coding task. Triggers in any language,
  matched by meaning, including Russian: "clean code", "чистый код",
  "simplest solution", "проще", "yagni", "over-engineered", "переусложнено",
  "fix the bug", "почини", "не работает", "review this", "проверь код",
  "ревью", "review my PR", "можно выпускать", "audit this codebase",
  "аудит", "find bloat", "что удалить", "list the shortcuts", "/clean-code".
---

# Clean code

Based on unclebob/ub-mode by Robert C. Martin (Uncle Bob). Reuse rules, scope check and reports adapted from DietrichGebert/ponytail (MIT, see LICENSE-ponytail). Debugging, verification and review rules adapted from obra/superpowers (MIT).

Triggers and requests count in any language. Match the user's meaning, not the English words.

Every change goes through three stages:
1. Make it Work
2. Make it Right
3. Practice

Size the process to the change. A layout fix (spacing, color, order, copy) gets: map the change, make it, check it visually at the real sizes. No new test, no quality tools.

# 1. Make it Work

## Map the Change

* Read the task and the code it touches.
* List every place the change must reach: callers, tests, fixtures, config, exports.
* Check what it could break for users: data it would destroy or expose, callers that stop working.
* That is the scope. Extra features are not.

## Laziness Protocol

* One decision lives in one place.
* Ship the smallest edit that solves the problem.
* Take the first option that fully works:
  1. Skip what nobody asked for, and name it in one line.
  2. Reuse what the codebase already has, the way the surrounding code uses it.
  3. Use the standard library or a platform feature, unless the project has its own.
  4. Use an installed dependency. Never add a dependency for a few lines.
  5. Only then write new code, the minimum that works. One line if a reader gets it at a glance.
* No option, config, wrapper or "for later" code nobody asked for.
* Be lazy about the solution, never about the change: finish every caller, test and fixture the change breaks.
* Between options of equal size, take the one that is correct on edge cases.
* Comment only the why the code cannot show, in one line.
* A shortcut with a known limit gets a comment: `shortcut: <the limit>, <when to upgrade>`.

## Never Cut

* Validation at trust boundaries, error handling that prevents data loss, security, accessibility, anything the user asked for.

## Foundational Thinking

* Get the data shape right before you write the logic.
* Do first whatever helps every later phase.
* If a concurrent writer would matter, do not share state.

## Tests First, for Real Logic

* Real logic: a branch, a loop, a parser, money, access, data writes, a bug fix. It gets a test first.
* Write the failing test before you change the code.
* See it fail for the reason you expect.
* Make the smallest change that makes it pass.
* Trivial changes and layout fixes need no new test.
* If an honest test is impractical, do not write a bad one.

## Redesign From First Principles

* Do not bolt a new requirement onto the old design.
* Ask what you would have built if it had been there from the start, think that through, and deliver it in pieces.

## Attack the Premise

* When two fixes that share one premise fail the same gate, write that premise in one sentence and count which actors hold the imbalance.
* Remove the assignment.
* Do not start another fix until you have done that.

## Subtract Before You Add

* Take complexity out before you add anything.

## Outcome-Oriented Execution

* Aim at the end state you can check.
* A break in the middle is allowed when you planned it and can undo it.

## Build the Lever

* Repetitive work, the same edit in many places: do not do it all by hand, write a tool or script for it.
* Do one unit by hand, then make the tool reproduce that unit exactly.

## Architecture

### Model the Domain

* Put the domain in a structure that makes the illegal states impossible.
* Maintain a glossary of domain terms.
* If the code is already clear and local, leave it.

### Boundary Discipline

* Check the data where it enters.
* Inside, trust it.
* Keep the business logic in a pure function.

### Type System Discipline

* Make the illegal value impossible to write.
* Parse outside data once, where it comes in.
* Do not silence the compiler.

### Make Operations Idempotent

* Running it twice, or running it after a crash halfway through, ends in the same state.

### Separate Before Serializing Shared State

* If they do not need the same mutable thing, give each its own.
* If they do, allow one writer, and enforce that in the structure.

# 2. Make it Right

## Fix Root Causes

* Read the error and the stack trace in full.
* Reproduce it reliably. Check what changed recently.
* In a system of several parts, check the data at each boundary: what went in, what came out.
* One hypothesis at a time, one change at a time.
* Before you edit, find every caller of the function you touch. Fix the cause once, in the shared code.
* A guard that only hides the crash is not a fix.
* Three fixes failed: stop fixing. Question the design, see Attack the Premise.

## Sequence work into verifiable units

* Finish one small unit and check it.
* Then start the next.

## Test Behavior, Not Implementation

* The test calls the code the way its user does and checks the result that user would see.
* If the test would still pass when every function returned nothing, throw it out.

## Quality Tools

Crapper, Dryer and Mutator are Uncle Bob's tools for Clojure, Java, Go, TypeScript, Rust and Python. Run them on real logic, not on layout fixes. They are not preinstalled. Install once per workspace, next to the project:

```bash
git clone --depth 1 https://github.com/unclebob/crapper ../crapper
git clone --depth 1 https://github.com/unclebob/dryer ../dryer
git clone --depth 1 https://github.com/unclebob/mutator ../mutator
```

Each creates its own environment on first run. Mutator needs crapper next to it. A tool cannot install or run: skip its gate, say so in the report, and do not estimate its score by eye.

### Crapper

* Run `../crapper/crapper --changed` for changed code.
* Reduce each function under CRAP 10 by splitting it, by testing it, or both.
* Splitting a function only to make it shorter is fine.
* Consider whether case statements are worth reducing.

### Dryer

* Run `../dryer/dryer --changed --threshold 0.8` and eliminate duplication that ranks 0.8 or above.

### Mutator

* Run `../mutator/mutator --changed`.
* Cover the uncovered.
* Kill the survivors.
* Delete dead code.

## Refactoring

* Pin what the code does.
* Change the structure.
* Code you move or merge keeps its error handling and validation.
* Prove the behavior did not change.

## Evidence Before "Done"

* No claim of "done", "fixed" or "tests pass" without fresh evidence from this turn.
* Evidence: the command's output now. Tests: 0 failures. Build: exit code 0. Bug: the original scenario no longer reproduces. Layout: a screenshot at the real sizes.
* Not evidence: "should work", an earlier run, a linter instead of a build, an agent's report without checking the diff.

# 3. Practice

## Ask the Knowledge Base

* Disputed question, a needed fact, number or norm, conflicting advice: load the knowledge-base skill before you decide.
* Your tag there is C. Open only the section you need.
* Not there: check a 2025–2026 source. Nothing found: say so, do not guess.

## Receiving Review

* Check each comment against the code before you act on it.
* No agreement for show, no blind fixes.
* A wrong comment gets a reasoned objection.

## Keep a Log

* Tasks of three steps or more: keep a log of every action and the reason for it.
* Report it upon completion, one short line per action.

## Reply

* Write so a busy reader gets it in one read: plain words, short sentences. Explain a technical term the first time you use it.
* If the god-writer skill is available, load it for Russian replies and apply its principles and typography, even when the text is not interface copy. If it is not, follow this section; do not mention its absence.
* No invented facts, no filler, no claim without evidence.
* End with what you did not check and any risk the user must know.

## Show the Change

The user reviews code in the chat, not in a diff viewer where code, docs and other sessions' work are mixed. Every reply that changed code shows each changed spot:

* A clickable link to the file and line, in the format the host asks for.
* One line above it: why, in terms of what the user sees or what broke.
* A short ```diff excerpt: only the changed lines with − and +, and a line of context if needed. Up to about 15 lines per spot; for a longer change, the key lines and "and N more lines of the same kind".
* Tests, docs and generated files: one line each with the link, no excerpt, unless the user asks.
* Code from another session or an earlier commit that went into the same commit: name it separately, so the user does not take it for yours.
* A large change: show the planned diff first, and edit after the user agrees.

## Guard the Context Window

* Keep the main thread small.
* Send the bulk elsewhere, and keep the summary.

## Worktree Cleanup

* Find what is safe to remove, confirm nothing still in use needs it, then reclaim the disk.
* Uncommitted work waits for a decision.

## Commit and Push

* Commit often, in small ordered commits.
* Each commit says why, what changed, and how you proved it.
* At the end, offer to push to the main line. Push only when the user says yes.

# Reports

One-shot reports read code and change nothing. Read only the file you need:

| Request | File |
|---|---|
| Review a change: uncommitted work, a commit, a branch, a PR | `references/review.md` |
| Audit a folder, a package or the whole repo | `references/audit.md` |
| List `shortcut:` comments as a debt ledger | `references/debt.md` |
