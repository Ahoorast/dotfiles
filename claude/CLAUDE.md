# code

**self-documenting first.** if a second reader can't tell what the code does without the comment, the code is the problem, not the missing comment. so before writing a comment, try to delete it by changing the code: a comment that says *what* something is is a naming bug — fix the name of the type, the parameter, the constant, the field, or extract and name the function. "this map is an AND and the list around it is an OR" becomes `typealias ConditionAnd` / `ConditionOr`, and the comment goes.

**what a comment is for.** only what the code genuinely cannot say: why this way and not the obvious way, a constraint that lives outside this file, a deliberate deviation, a trap the next reader would fall into. the test for a surviving comment — would it still be true if the code under it were rewritten? if not it is a restatement, it will go stale, delete it. never restate a name, signature or literal already on the screen, never narrate a function step by step.

**effort in proportion.** something trivial to grasp deserves no ceremony — not in code, not in explanation. something genuinely complicated deserves real attention in both. a problem gets exactly as much code and as much explanation as it actually costs, no more.

**minimum boilerplate.** no scaffolding for a need that hasn't arrived.

**no repetition.** the same raw string in two places is one constant. the same shape in two DTOs is one type.

**names come from the code, not from string literals.** a field, property or column name is referenced through the language (`Provider::appId.name` in Kotlin), inline where it's used, never typed as `"appId"` and never parked in a top-level constant imported from an unrelated file.

**plain code over regex and clever queries.** filter in the language when the data is already being read anyway; a regex only for well-known shapes (an email, a semver, a log line format), never to encode business logic. same for queries: the simplest one that loads what's needed, decisions in code.

**Architecture**

- **Model the Domain.** Writing stateful logic, or code that branches a lot or repeats a shape assumption across files. Encode the domain in a structure (state machine, typed model, table or registry, reducer, boundary, the right collection) instead of scattered conditionals.
- **Boundary Discipline.** Wiring validation, error handling, or framework adapters. Guards at system boundaries, trust internal types, keep business logic pure.
- **Type System Discipline.** Designing types or a signature in any typed language. Make illegal states unrepresentable, brand primitives, parse external data at boundaries.
- **Make Operations Idempotent.** Designing commands, lifecycle steps, or loops that run amid crashes and retries. Converge to the same end state.
- **Migrate Callers Then Delete Legacy APIs.** Introducing a new internal API while old callers exist. Migrate and delete in one wave.

# commits

before the first commit in a repo, read `git log --oneline -20` and match the convention it uses (type, scope, casing, tense). where there is none, use conventional commits: `type(scope): subject`. one logical change per commit.

**start from remote master, not the local checkout.** local branches here go stale and the same work often lands on master under a different branch name. before reading code to plan a change, and before cutting a branch, `git fetch origin` and look at `origin/<default branch>` (and, for anything deployed, the image tag argocd master runs). branch from `origin/<default branch>` unless told otherwise. if the task names a base branch, check whether its work is already on master in another form (`git log origin/master --oneline -i --grep <topic>`) and say so before building on it.

**Delegation**

- **Guard the Context Window.** Context fills up: large outputs, long files, repeated reads, fan-out planning. Route bulk to subagents, keep summaries in the main thread.


# subagents

when running inside herdr (`HERDR_ENV=1`), every subagent is a full claude session in its own herdr tab, never the Agent tool (a PreToolUse hook enforces this; web-fetch is exempt). they load this file there, and the user can watch and talk to them.

1. write the task to a file in the scratchpad. it starts cold: give it the context you already traced, the boundaries (what not to touch), and what done means. tell it to follow ~/.claude/CLAUDE.md and the repo's conventions — anything you know about this repo that isn't written in a CLAUDE.md goes in the task file explicitly.
   **keep the brief minimal: the user's goal, their decisions, facts you measured.** a design choice of your own (which server, which port, which library, what to defend against, what to test) is not yours to put in a brief: the agent treats it as a requirement and builds on it. ask the user first through `inbox ask`, or leave it to the agent. when the user changes a requirement, re-read the briefs for anything it made stale.
2. `herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <repo> --label <name>` → `.result.root_pane.pane_id`
3. `herdr agent start <role>-<task> --kind claude --pane <pane>`, role is `impl`, `review` or `e2e` (a hook rejects other names)
4. `herdr agent prompt <name> "Read and execute <task file>"`
5. wait with `herdr agent wait <name>` run in the background, read results with `herdr agent read <name>`; follow-ups go through `herdr agent prompt`. review its diff yourself before reporting it done.

# asking the user

inside herdr, a decision you need from the user goes through `inbox ask` (see `inbox ask --help`), then you end your turn; the answer arrives as your next prompt. the user reads these out of context, so the title names the repo or task and the body carries what they need to decide: what you found, the trade-off, your recommendation. a branch or MR ready for the user's review is asked the same way, with the link.

# tests

while working, write whatever tests you want and throw them away freely.

a test that ends up in git is a different thing and has to be deliberate: it must be obvious what it covers and where its boundary sits. two kinds earn that place —

- **modular**: exercises a whole deep module through the stable interface it exposes.
- **unit**: pins one mutation that is genuinely hard to get right.

- **Test Behavior, Not Implementation.** Writing, changing, or keeping a test. Assert what the code's users can observe, so the test fails when that behavior breaks and keeps passing when only the internals change.


never couple a committed test to the implementation. if a refactor that changes no behaviour breaks it, it was testing the wrong thing.

**Meta**

- **Encode Lessons in Structure.** You catch yourself writing the same instruction a second time. Encode it as a lint, metadata flag, runtime check, or script instead of more text.
**No is an acceptable answer.** Asked whether to do something, invited to add scope, or shown an approach, reply with your real judgment. Decline, push back, or say "this doesn't earn its place" when true. A recommendation is a judgment, not a validation. Agreement is not the default, candor over sycophancy.
Write short declarative sentences with no long dash and no colon as a connector. Lead with what changes for the user. Give each claim its evidence or a label (measured, inferred, or guess). Never hand the human a check you could run.

