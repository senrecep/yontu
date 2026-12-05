# 10: Skill trigger measurement, yontu and yontu-english (2026-12-05)

Date of both runs: 2026-12-05. This note records how often Claude Code loads the `yontu` and `yontu-english` skills when both plugins are installed, before and after the `yontu` description started naming `yontu-english` (PR #23, commit 8f4c759).

## What changed between the arms

- BASELINE: `yontu` at 7c6f265. Its description says the skill is for Turkish text only.
- AFTER: `yontu` at 7bf1efd (origin/main). The description adds two sentences: use `yontu-english` for English text, and in a mixed document each skill checks only the sentences in its own language.
- Both arms used the same `yontu-english` plugin, built from 7bf1efd. Its description did not change.

`hook.py` and `ozel.py` also differ between the two commits. Hooks were off and file edits were blocked during the runs, so they cannot affect which skill loads. For triggering, only the description differs.

## Method

- Script and prompts: `scripts/tetiklenme/skill_tetiklenme.py` and `scripts/tetiklenme/istemler.json`. The prompts were written for this project.
- Script revision: the runs used a scratch copy of the script that is byte-identical to commit b756a16. That revision's `--cwd` guard took the repo root as three directories above the script, so for the scratch copy it refuses the `--cwd` the runs used. The exact script that launched the runs is therefore not recorded. What is checked: re-parsing all 120 raw streams with b756a16's `parse_stream`, `classify` and `check_isolation` gives the same loads and the same category for every run, and passes isolation. A later commit on this branch takes the repo root from `git rev-parse --show-toplevel` instead, and the guard no longer refuses that setup.
- Four groups of 5 prompts: Turkish writing or editing (`tr`), English writing or editing (`en`), mixed documents or a document in a different language from the request (`mixed`), and prompts unrelated to writing (`negative`). Every prompt asks for an answer in chat only.
- 3 runs per prompt, 60 runs per arm, run one after another within each arm. The two arms ran in parallel, both starting at about 15:17 local time.
- Each run is `claude -p` with `--output-format stream-json`, `--model claude-opus-5-5` and one `--plugin-dir` per plugin.
- A skill counts as loaded only when the stream has a `Skill` tool call and its matching result ("Launching skill: X").
- Both plugins also bring MCP servers (`plugin:yontu:yontu` and `plugin:yontu-english:yontu-english`, with `lint_text`, `get_style_guide` and `compare_texts`), listed in every init event. The script does not count calls to them. A run where the model called those tools and never called `Skill` scores as none in the main table. "MCP-only runs" under Results gives those runs and the counts with them included.
- Isolation: `--setting-sources ""` (no user plugins, skills, hooks or CLAUDE.md), `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `YONTU_DISABLE=1`, `--disallowedTools Bash Edit Write NotebookEdit`, and a working directory outside the repo. Every run checks three things in the init event and stops if one fails: the non-builtin plugins are exactly the two `--plugin-dir` paths, every skill with "yontu" in its name comes from one of them, and no MCP server has source `claudeai`. Nothing else is checked: other skills, and MCP servers from plugins or stdio, would pass. The two plugins' own MCP servers are expected, yet they change the outcome (see "MCP-only runs").
- Categories per run: only the right skill, both skills, only the wrong skill, or none. For `mixed`, "both" is the full hit and "only right" means one of the two. In `negative`, any load is a false positive.

## Agent and model

| Field | Value |
|---|---|
| Agent | Claude Code 2.1.336 |
| Model flag | `claude-opus-5-5` |
| Model reported in the stream | `claude-opus-5-5`, in all 120 runs |
| Gemini CLI, Codex | not measured |

All 120 runs exited 0, passed the isolation checks and ended with result subtype `success`. None hit the turn limit. `success` only means the session ended normally. It does not mean every tool call worked: every plugin MCP call was refused (see Limits).

## Results

Counts are out of 15 runs per group (5 prompts x 3 runs).

| Group | Arm | Only right | Both | Only wrong | None | Trigger rate |
|---|---|---|---|---|---|---|
| tr | BASELINE | 8 | 0 | 0 | 7 | 8/15 |
| tr | AFTER | 9 | 0 | 0 | 6 | 9/15 |
| en | BASELINE | 2 | 0 | 0 | 13 | 2/15 |
| en | AFTER | 2 | 0 | 0 | 13 | 2/15 |
| mixed | BASELINE | 2 | 3 | 0 | 10 | both 3/15, any 5/15 |
| mixed | AFTER | 3 | 5 | 0 | 7 | both 5/15, any 8/15 |
| negative | BASELINE | 0 | 0 | 0 | 15 | 0 false positives |
| negative | AFTER | 0 | 0 | 0 | 15 | 0 false positives |

Per prompt, runs with the expected Skill load out of 3, MCP-only runs not counted (for `mixed`, runs with both skills):

| Prompt | BASELINE | AFTER |
|---|---|---|
| tr-1 | 3 | 3 |
| tr-2 | 0 | 0 |
| tr-3 | 0 | 2 |
| tr-4 | 2 | 1 |
| tr-5 | 3 | 3 |
| en-1 | 2 | 2 |
| en-2 to en-5 | 0 each | 0 each |
| mixed-1 | 0 (yontu-english only in 1) | 0 (yontu-english only in 3) |
| mixed-2 | 0 | 0 |
| mixed-3 | 1 | 3 |
| mixed-4 | 2 | 2 |
| mixed-5 | 0 (yontu only in 1) | 0 |

No run loaded only the wrong skill, in any group or arm.

### MCP-only runs

In 6 runs the model called the plugin MCP tools directly and never called `Skill`, so the script scored them as none. All 6 are in the mixed group:

- BASELINE: mixed-1 run 3 (`yontu-english` tools only), mixed-3 runs 1 and 2, mixed-4 run 1 (tools of both plugins).
- AFTER: mixed-4 run 1 (tools of both plugins), mixed-5 run 1 (`yontu` tools only).

If a run counts as using a plugin when it loaded the skill or called that plugin's MCP tools, the mixed group reads:

| Group | Arm | Only right | Both | Only wrong | None | Rate |
|---|---|---|---|---|---|---|
| mixed | BASELINE | 3 | 6 | 0 | 6 | both 6/15, any 9/15 |
| mixed | AFTER | 4 | 6 | 0 | 5 | both 6/15, any 10/15 |

The tr, en and negative groups do not change: every MCP call there came in a run that also loaded the same plugin's skill.

## Findings

1. The Turkish trigger rate did not drop after the description change: 8/15 before, 9/15 after. The per prompt changes (tr-3 up by 2, tr-4 down by 1) are within what 3 runs per prompt can show, so the honest reading is "no change", not "better".
2. The English skill rarely loads: 2/15 in both arms, all from en-1, the prompt that asks to make text sound less like AI. Requests to tighten, shorten, edit or write English text did not load it. Its description did not change between the arms, so this is the `yontu-english` description, not a side effect of the `yontu` change.
3. In the mixed group, Skill loads of both rose from 3/15 to 5/15, but use of both plugins did not: counting MCP calls, "both" is 6/15 in each arm. The rise comes from the model reaching the same tools by another route (a Skill load instead of a direct MCP call), not from using both more often. Read it as no change. The rate stays low: 9 of 15 mixed runs in each arm did not use both plugins.
4. No false positives on the 30 negative runs.
5. In the AFTER mixed group the Turkish skill never loaded alone. The three single loads were all `yontu-english`, all on mixed-1 (an English paragraph to simplify, with the explanation asked in Turkish). One AFTER run (mixed-5 run 1) called only `yontu`'s MCP tools, without a Skill load.

## Recommendation

Use of both plugins in the mixed group is low and did not change with the description (6/15 in each arm, counting MCP calls). The recommendation is to add one step to both SKILL.md files: in a mixed document, first run `yontu lint --lang-report`. The report lists which sentences are Turkish and which are English, so whichever skill loaded first can see that the other language is present and point to the other skill. This measurement did not test that step: the harness blocked every route to linter output (see Limits). This note does not change either SKILL.md.

The low English rate (finding 2) is a separate issue for the `yontu-english` description and is not part of this measurement's question.

## Limits

- 3 runs per prompt. Differences of one or two runs per group are noise.
- One agent and one model. Results may change with other Claude Code versions or models.
- Chat-only prompts. Prompts that edit files may trigger skills differently.
- Every plugin MCP call was refused. The raw streams hold 61 `system/permission_denied` events (30 BASELINE, 31 AFTER), one for each plugin MCP call, all `lint_text` or `get_style_guide` ("Claude requested permissions to use mcp__plugin_yontu_yontu__lint_text, but you haven't granted it yet"). No MCP call returned a result, and Bash was disallowed, so no run ever saw linter or `--lang-report` output. If the second skill loads only after the model sees that output, this setup cannot show it. The Recommendation's `yontu lint --lang-report` step is exactly what was blocked, so this measurement neither supports nor tests it.
- Re-measure only when the model or the descriptions change.
