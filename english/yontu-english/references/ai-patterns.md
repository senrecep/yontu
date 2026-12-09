# AI patterns in English: source record

When to read: to explain an `ai` finding, to check where a rule comes from, or to decide whether a match is a real tell. The ids match the rule ids in `data/rules_en.json`.

A pattern is not proof on its own. One match in a long text is normal; what counts is density and several patterns together. Every rule here is `info` except EAI-09, which is `warning` and drops to `info` in the `neutral` register. Rules marked `hipotez` stay at `info` until plan 05 measures them on human text.

## Sources

All Wikipedia rules point to one revision of the project page Signs of AI writing: https://en.wikipedia.org/w/index.php?title=Wikipedia:Signs_of_AI_writing&oldid=1389557581, read on 2026-12-05. Rule messages and examples are our own words; no text is copied from the page (CC BY-SA). Primary studies cited by that page support only the `hakem` label here. None of them gives a rule the `veri` label, which needs a measurement file from plan 05.

`model_era` gives the years in which the pattern was reported in model output. `2023+` means it is still reported; a closed range such as `2023-2024` means the page lists it as a historical sign, so a match in recent text is weaker evidence.

## Rules

| Rule | What it flags | Section of the page | Read | Evidence | model_era and why |
|---|---|---|---|---|---|
| EAI-01 | Several overused words close together, such as `delve`, `intricate`, `tapestry`, `showcase`, `underscore`, `meticulous` | High density of AI vocabulary words | 2026-12-05 | hakem | `2023-2025`: the page dates most of these words to 2023 through mid-2025 |
| EAI-02 | `serves as` and `stands as` used where a plain `is` would do | Avoidance of basic copulatives | 2026-12-05 | hakem | `2023+`: listed as a current sign |
| EAI-03 | A trailing clause such as `, highlighting ...` or `, underscoring ...` that comments on significance | Superficial analyses | 2026-12-05 | hakem | `2023+`: listed as a current sign. `reflecting on` is left alone |
| EAI-04 | A claim given to an unnamed group, such as `experts say` or `some critics argue` | Vague attributions and overgeneralization of opinions | 2026-12-05 | hakem | `2023+`: listed as a current sign |
| EAI-05 | A closing formula built on `despite these challenges` | Outline-like conclusions about challenges and future prospects | 2026-12-05 | hakem | `2023+`: listed as a current sign |
| EAI-06 | More than one list of three in a paragraph | Rule of three | 2026-12-05 | hipotez | `2023+`: listed as a current sign; the label matches the Turkish AI-C8 |
| EAI-07 | The aside `it's important to note` and its close variants | Hedging disclaimers, 2023-2024 subsection | 2026-12-05 | hakem | `2023-2024`: the page names the phrase under that subsection. The `crucial`, `essential`, `it was`, `remember` and `keep in mind` variants are our extension |
| EAI-08 | Repeated negative parallelism, such as `not just X but Y` | Negative parallelisms | 2026-12-05 | hipotez | `2023+`: listed as a current sign |
| EAI-09 | Chatbot reply text left in a document: `I hope this helps`, `as an AI language model`, a note about a knowledge cutoff | Collaborative communication; Statements about knowledge cutoffs and Prompt refusal under Historical indicators | 2026-12-05 | hakem | `2023+`: the reply phrase is current; the cutoff and refusal phrases are older and the range covers both |
| EAI-10 | List items that open with a bold label and a colon | Style (inline-header vertical lists, boldface) | 2026-12-05 | hipotez | `2023+`: listed as a current sign; pattern and label match the Turkish AI-C13 |
| EAI-11 | A paragraph that opens with a summary phrase such as `In conclusion,` or `Overall,` | Section summaries under Historical indicators | 2026-12-05 | hipotez | `2023-2024`: the page lists it as a historical sign |
| EAI-12 | A clause that ends with a correction, such as `a lesson, not a failure` (`blog` only) | Negative parallelisms (the `X, not Y` form) | 2026-12-05 | hipotez | `2026+`: mined from the 2026 English calibration answers, where 6 of 7 model families use it; idioms such as `not to mention` and `not a single` are left alone |
| EAI-13 | A comma and an `-ing` clause that tack the effect onto a sentence, such as `, causing stale pages` (`commit` only) | none; Reinhart et al., PNAS 2025, arXiv:2410.16107 | 2026-12-06 | hipotez | `2026+`: mined from the 2026 English calibration answers, where all 7 families use it. The verbs differ from EAI-03, which covers comments on significance |
| EAI-14 | A purpose clause on a bare `so`: `Wrap the fields so they stay in one column` (`commit` only) | none | 2026-12-07 | hipotez | `2026+`: mined from the 2026 English calibration answers; `so that`, `, so this`, `so far` and degree uses (`was so slow`) are left alone |
| EAI-15 | A sentence that opens with `Every ...` (`blog` only) | none | 2026-12-07 | hipotez | `2026+`: mined from the 2026 English calibration answers; `Every time` is left alone; no human held-out text fired |
| EAI-16 | Points laid out as `Second, ...`, `Third, ...` (`blog` only) | none | 2026-12-07 | hipotez | `2026+`: mined from the 2026 English calibration answers; no human held-out text fired |
| EAI-17 | A verdict that opens with `None of this`, `Nobody`, `Nothing` (`blog` only) | none | 2026-12-07 | hipotez | `2026+`: mined from the 2026 English calibration answers; no human held-out text fired |
| EAI-18 | One negative parallelism, such as `It isn't just a tool, it's a partner` (`blog` only) | Negative parallelisms | 2026-12-05 | hipotez | `2026+`: in the 2026 English calibration answers it fired in 18 of 350 model blog texts and 1 of 68 human ones. After `it's not` it needs `just`, `only`, `merely` or `simply`, so a bare `It's not a tool, it's a movement` is left alone. A post with two of them also gets one EAI-08 finding |
| EAI-19 | A chatbot sign-off or praise for the question: `Let me know if you have any other questions`, `Great question!`, `Here is the commit message you asked for` | Collaborative communication | 2026-12-05 | hipotez | `2023+`: none of these phrases is in the 2026 calibration corpus on either side, so the rule is unmeasured and stays at `info`. A bare `Let me know if you'd like the logs` is left alone |

The `style` and `density` rules (EST, EDN) have no model era and no Wikipedia source; they are plain writing advice and stay at `info`.

## How compare differs from the Turkish gate

The English `compare` keeps the ids SD-01 to SD-16 and their meaning, with two differences.

Number words. A removed number word (`five` replaced by `six`) is an SD-06 warning with the message `Removed number: five`. It is never an SD-01 error, because `one` and `no` are often pronouns; the contexts `no one`, `one of`, `the one`, `a second` and `one another` are skipped. The Turkish gate does not report number words at all. A changed digit is an SD-01 error and an SD-06 warning in both languages.

Negation. A change in the number of negations (SD-07) is an error, so deleting `will not` stops the edit. In the Turkish gate it is a warning. `can not` and `cannot` count the same, and `will not` and `won't` count the same. The `not` of a `not just X but Y` frame (also `only`, `merely`, `simply`) is not counted: it asserts X, so the EAI-08 rewrite `X and Y` reverses nothing.

Dates. A bare month or weekday name (`June`, `Monday`) counts as a date, so changing it is an SD-02 error. `May` and `March` count only next to a digit, because alone they are often a modal or a verb.

Direction. SD-15 also reads the irregular past forms `rose`, `grew` and `fell`.
