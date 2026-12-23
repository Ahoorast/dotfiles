---
name: adversarial-review
description: Run an adversarial review loop over finished subagent work - one reviewer for all branches of the change, given only the diffs, read-only access to the repos and the problem context, its messages relayed verbatim to the implementers, looped until reviewer and implementers agree, then pushed for the user's final review. Use when the user says /adversarial-review, asks to "adversarially review" or "review loop" delegated work, or when implementer subagents finish on a task where the user asked for this.
---

# Adversarial review loop

The point is a review that is not anchored on my framing, and no filtering between reviewer and implementers. I am the relay and the orchestrator, not a participant in the review.

## Rules

- **One reviewer for the whole change**, across every repo and branch it touches. Cross-repo contracts (one side calls the other) are where bugs hide; separate reviewers can't see them.
- **The reviewer gets exactly three things**: the diffs, read-only access to the repos, and the problem context. Nothing else from me — no design rationale, no summary of what the implementers did, no hints about where to look, no implementer reports.
  - Diffs: `git -C <repo> diff <base>...<branch>` per branch, written to files in the scratchpad, one per repo, named by repo and branch.
  - Repos: the path and branch of each. Many real bugs are wrong only against code outside the diff.
  - Problem context: the user's intent. Their goal and the decisions they explicitly agreed to, under `## The user's words` as `> ` quotes from their messages (the brief hook checks them), plus measured facts and the line estimate per repo. Nothing paraphrased into their mouth, no design of mine. Write it once at the start and don't edit it during the loop.
  - The user's standing rules (`~/.claude/CLAUDE.md`, the repo's CLAUDE.md) are already loaded in every session, so don't copy them. But a loaded rule only gets applied when the task points at it: the reviewer prompt below names them as review criteria. Without that, every *true* test passes review and the `# tests` rule is never applied.
- **Intent questions go through conversation.** When the reviewer asks what something is for or what the user wanted, I answer that reviewer directly in its session. I never pre-empt questions by adding context to the packet or to relayed messages.
- **Verbatim relay, both directions.** Every reviewer message goes unchanged to every implementer (each handles what's in its repo). Every implementer reply goes unchanged to the reviewer. No summarising, trimming, reordering or softening. Prefix only with a one-line header naming the sender, e.g. `[reviewer]` / `[implementer: api]`.
- **Loop until agreement**: the reviewer says it has no remaining findings (ask it to end with `VERDICT: APPROVED` or `VERDICT: CHANGES REQUESTED`) and no implementer is disputing a finding. A finding an implementer rejects goes back to the reviewer with the implementer's reasoning, verbatim, until one side concedes.
- **Later rounds only block.** Round 1 is the full review. From round 2 the reviewer checks the fixes and raises a new finding only if it should stop the merge. New behaviour or a changed requirement is not a fix: that part gets a full review again, even after an approval.
- **Deadlock or a call that's the user's** (a product, security or scope trade-off neither side can settle from the problem context): stop that thread and notify the user with both positions quoted, then wait. Everything else keeps moving.
- **I still verify.** After agreement, I read the final diffs myself and run any e2e checks the user asked for. A failing check is relayed to the implementers like a finding.
- **Intent first.** The reviewer's first pass checks the change against the problem context: does the design serve the user's stated goal, or a goal the author assumed? Anything built that is not one of the user's agreed decisions (a new mechanism, a component, where logic lives) is challenged before any line-level review. For each part it also asks: is this the simplest path to the outcome, or the path that felt most thorough?
- **Size tripwire.** The problem context carries a line estimate per repo. If a branch grows past it, during implementation or from review changes, stop the loop and ask the user before another round.
- **Removing counts as much as adding.** The reviewer hunts for what to delete with the same weight as for defects: logic duplicated across services or already in the framework, stdlib or repo, hand-rolled plumbing, speculative defences, tests that don't earn their place. A finding that adds code has to say why existing code or the framework doesn't already cover it, and the smallest fix wins. Without this the loop only adds, and every round grows the diff.
- **Before each round I read the whole diff myself** for size and hand-rolled code, as an engineer, not only for correctness. A passing e2e says the code works, not that it should exist.
- **When the user changes a requirement mid-task**, I re-read every brief and relayed decision for instructions that no longer fit, and tell the implementers which to drop.

## Naming

The user may have several reviews and implementations running at once, so a tab must say what it does at a glance.

- Tab label: `<role>: <task>, <scope>`, e.g. `review: csv export, api + worker diffs`, `impl: csv export, api (csv-export)`. Never a bare `reviewer`.
- Agent name (herdr limit: lowercase, digits, `-`/`_`, max 32 chars): `<role>-<task>-<scope>`, e.g. `review-csv-export-both-repos`, `impl-csv-export-api`.
- Set both when creating (`--label` on `tab create`, the name on `agent start`); `herdr tab rename` / `herdr agent rename` fix existing ones. A rename makes a running `herdr agent wait` fail: re-arm it.

## Steps (inside herdr, `HERDR_ENV=1`; otherwise the same flow with whatever subagent mechanism is allowed)

1. Wait until every implementer reports done (`herdr agent wait <name>` in the background; `herdr agent wait` can return on a momentary idle before work starts, so confirm with `herdr agent read <name>`).
2. Write the problem-context file and the diff files to the scratchpad.
3. Start the reviewer in its own tab:
   ```bash
   pane=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <already-trusted dir> --label "review: <task>, <scope>" | jq -r .result.root_pane.pane_id)
   herdr agent start review-<task>-<scope> --kind claude --pane "$pane"
   herdr agent prompt review-<task>-<scope> "Adversarially review this change. Problem context: <file>. Diffs: <files>. Repos, read only: <path> at <branch>, one per diff. Read surrounding code and callers at that branch (\`git show <branch>:<file>\`, \`git grep <pattern> <branch>\`), since the checkout may be on another one. Do not edit, commit or switch branches. First check the change against the user's intent in the problem context: does it serve their stated goal or one the author assumed, and is anything built that they did not agree to? Is each part the simplest path to the outcome, or the one that felt most thorough? Then find what is wrong, unsafe or missing, and with equal weight what should be removed: duplicated across services, already done by the framework, stdlib or existing code, hand-rolled, speculative or unjustified. A finding that adds code must say why nothing existing covers it. Judge every line, committed tests included, against the rules in your loaded CLAUDE.md files as well as the problem context; ask me if intent is unclear. Cite file:line for every finding, or mark it as a guess. End each message with VERDICT: APPROVED or VERDICT: CHANGES REQUESTED."
   ```
   That prompt is the whole brief. Don't extend it with task-specific guidance. The cwd must be a folder Claude Code already trusts (e.g. the session's working directory): a new folder such as the scratchpad stops the agent on a "Trust this folder?" prompt that only the user may answer. The diff and context files can still live in the scratchpad; pass absolute paths.
4. Relay: `herdr agent read reviewer` → paste its message unchanged into `herdr agent prompt <implementer> "..."` for each implementer (for long messages, write it unchanged to a scratchpad file and prompt "Reviewer message, verbatim: <file>"). Implementers push follow-up commits to the same branches; regenerate the diff files and tell the reviewer which files were refreshed, along with the implementers' replies verbatim. End that message with: "Check the fixes. Raise a new finding only if it should block the merge. Review any new behaviour in full."
5. Repeat until agreement.
6. Final verification (my own read of the diffs, the e2e checks), then make sure every branch is pushed (`git push -u origin <branch>`), and report to the user: branches, rounds taken, what the reviewer found and how each item ended, check results, anything left for their decision.
