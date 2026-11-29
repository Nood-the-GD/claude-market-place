---
name: implement-plan-sonnet
description: Hand a finished, approved plan to a Sonnet subagent to implement, so the main agent's context and tokens are not spent on the edit-by-edit work. Use this whenever a plan is complete (plan mode approved via ExitPlanMode, a plan file in ~/.claude/plans/ or docs/plans/, or a plan agreed in chat) AND the user tells you to carry it out — "implement the plan", "go ahead", "build it", "do it", "start implementing", "làm đi", "triển khai plan" — even if they don't mention subagents or Sonnet. Do not use it while the plan is still being discussed or revised.
---

# Implement a plan with a Sonnet subagent

## Why this exists

Planning needs the strong main model and the whole conversation. Implementing an
approved plan mostly needs careful, mechanical execution: reading files, editing,
compiling, running tests. Doing that in the main session fills its context with
file dumps and diffs, and costs main-model tokens for work Sonnet does well.

So the split is: **main agent = planner and reviewer, Sonnet subagent = implementer.**
The main agent should come out of the implementation with a short report in its
context, not the whole implementation.

## When to skip it

- The plan is tiny (one or two small edits). Spawning costs more than it saves — just do it.
- The user says to do it yourself / in this session.
- The plan isn't actually settled yet (open questions, user still revising). Finish planning first.

## Steps

### 1. Point at the plan, don't re-send it

The plan should live in a file so the subagent reads it directly and the main agent
never pastes it again.

- Plan mode: the approved plan is already saved (usually `~/.claude/plans/<name>.md`). Use that path.
- Plan file in the repo (e.g. `docs/plans/<slug>.md`): use that path.
- Plan only exists in chat: write it once to a file (repo `docs/plans/` if the project
  keeps plans there, otherwise the scratchpad), then use that path.

Don't Read the plan file again just to brief the subagent — you already know its content.

### 2. Decide how many subagents

- Default: **one** subagent for the whole plan.
- Large plan with clear phases: one subagent per phase, run **sequentially**, each told
  which phase(s) it owns. Later phases build on earlier ones, so wait for each report.
- Only run subagents in parallel when phases touch completely separate files and don't
  depend on each other. Two writers must never edit the same files.

### 3. Spawn with `model: "sonnet"`

Call the Agent tool with `model: "sonnet"`. Use `general-purpose` unless a project
agent fits better (e.g. a Unity engineer agent when the work needs live Editor
operations) — the model override still applies.

The brief should be short, because the plan file carries the detail. Include only
what the plan file doesn't already say:

```
Implement the plan in <absolute plan path> (phase(s): <all | N–M>).
Repo: <working directory>, branch <branch>.

Context the plan doesn't cover:
- <conventions / constraints from CLAUDE.md, memory, or the conversation that matter here,
  e.g. "don't regenerate tuned config assets", "back up the save before play tests",
  "no player builds">
- <decisions the user made in chat after the plan was written, if any>

Rules:
- Follow the plan. If a step is wrong or impossible, make the smallest sensible
  deviation and record it; stop and report if it would change the design.
- Verify as the plan says (compile, tests, run) before reporting.
- Don't commit, push, or touch files outside the plan's scope.

Report back in under ~250 words:
1. Done / not done, per plan step or phase
2. Files changed (paths only)
3. Deviations from the plan and why
4. Verification run and its result (pass/fail, with the key error line if it failed)
5. Open issues or questions for the user
```

Asking for a compact, structured report is the point of the whole exercise — a long
narrative report puts the context cost right back on the main agent.

### 4. Wait, then review lightly

The subagent runs in the background; you'll be notified when it finishes. Don't poll,
and don't predict its result.

When it reports:
- Sanity-check cheaply: `git status --short` / `git diff --stat`, and re-run the key
  test or compile check if the report is unclear. Read specific hunks only where the
  report flags a deviation or a risk — not the whole diff.
- If something needs fixing, send it back to **the same subagent** with SendMessage
  (it still has the files in context) rather than spawning a new one or fixing it
  yourself in the main session. Fix small one-liners yourself if that's clearly cheaper.

### 5. Tell the user

Relay the essentials from the report — what was done, deviations, verification
result, open questions. The user can't see the subagent's report, so don't just say
"done". Mention it was implemented by a Sonnet subagent.

End with a short token report, so the user can see what the hand-off cost and saved.
Each subagent's completion notification carries `total_tokens` and `duration_ms`;
note them as each one arrives, because they aren't kept anywhere else. Add a
SendMessage fix round's numbers to that subagent's total.

```
Token report (Sonnet subagent)
- Subagent: <total_tokens> tokens, <duration in min:sec>  (one line per subagent if several, plus a total)
- Fix rounds: <count>
- Main session cost of the hand-off: ~<brief + report + review> tokens (estimate)
```

Keep it to these lines. Label the main-session figure as an estimate: it's rough,
judged from the size of the brief, the report and the review, not measured. Don't
add a guess at what an inline Opus run would have cost unless the user asks.
