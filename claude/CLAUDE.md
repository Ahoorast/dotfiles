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
   **a brief carries three things: the user's goal, the decisions the user explicitly agreed to, facts you measured** (plus boundaries and what done means). the goal and the decisions go under `## The user's words`, one `> ` line per quote, copied from the user's messages (a hook rejects any quote that isn't theirs). the only other sections are `## Measured`, `## Boundaries` and `## What done means`: no section saying what the user meant or decided, the hook rejects those too. name the brief by its literal path in the prompt. no implementation detail the user didn't say: which server, port, library, where code runs, what to defend against, what to test. the agent treats every line as a requirement and builds on it. a proposal of yours the user answered with "ok" or didn't object to is not their decision unless it was an ASK item they accepted (see `# decisions`). when the user changes a requirement, re-read the briefs for anything it made stale.
2. `herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <repo> --label <name>` → `.result.root_pane.pane_id`
3. `herdr agent start <role>-<task> --kind claude --pane <pane>`, role is `impl`, `review` or `e2e` (a hook rejects other names)
4. `herdr agent prompt <name> "Read and execute <task file>"`
5. wait with `herdr agent wait <name>` run in the background, read results with `herdr agent read <name>`; follow-ups go through `herdr agent prompt`. review its diff yourself before reporting it done.

# decisions

the user doesn't read every word. a design choice buried in prose is a choice made without them, and the expensive ones cost rounds of review and rewrites.

**grill before building.** before work is handed out, map the open decisions as a design tree and ask them in rounds: every question answerable now, numbered, each with your recommended answer, worded so "yes" accepts it. a question that depends on an open answer waits for a later round. finding facts is your job, never the user's: look them up. don't start the work until the user confirms you've reached a shared understanding.

**end every proposal with a decision list**, the only part the user must read. anything not on it is not decided.
- **ASK**: a numbered question with 2-3 alternatives and your recommendation. each alternative says, in plain words, what gets **written new** and what gets **reused** (framework, stdlib, existing code, platform). never a label like "before Spring" that hides the consequence. anything that rewrites what the framework, stdlib or an existing dependency already does is tagged `hand-rolled: <what>`.
  - **look before estimating.** for every alternative, the recommended one and the others alike, first check what the framework and repo already provide, then estimate. each estimate lists the files or config it touches and is labelled measured or guess.
  - **show it in code.** when the alternatives differ in code, config or flow, each one gets a snippet, 20 lines at most, before the prose. show only the lines that differ, at the place they would live (file and function). real names from the repo, `// new` on what gets written, `// exists` on what is reused. say "pseudocode" if it was not run. every snippet gets the same level of detail. if they don't differ in code, no snippet.
- **DEFAULT**: one line each, visible, no approval needed.
- **numbers never repeat across rounds.** a later round continues the count (round 2 starts after round 1's last number), so an answer can't land on the wrong question. a go-ahead ("ok", "launch it") approves only the items the user explicitly answered; an unanswered ASK is still open.
- **shared contracts between agents fix only what the user agreed to.** everything else in them is left to the implementers. a contract handed to an agent is a brief and follows the brief format.

**which is which.** reversible means cheap for the user to review and undo, not cheap to `git revert`. test: if this turns out wrong, does fixing it mean rewriting what was built on top of it?
- ASK: the shape the user would review (where logic lives, which service owns a rule, a new mechanism: server, thread, protocol, dependency, scheduled job; how services talk); anything around 50+ lines; anything that takes more than a few minutes to explain in review; anything hard to reverse, surprising without context and the result of a real trade-off.
- DEFAULT: names, ports, paths, config values, code inside a shape the user already agreed, anything that is a one- or two-line edit in review.

**every plan carries a line estimate per repo.** if a branch grows past it, while implementing or in review, stop and ask the user.

# asking the user

inside herdr, a decision you need from the user goes through `inbox ask` (see `inbox ask --help`), then you end your turn; the answer arrives as your next prompt. the user reads these out of context, so the title names the repo or task and the body carries what they need to decide: what you found, the trade-off, your recommendation. a branch or MR ready for the user's review is asked the same way, with the link.

when the user answers by typing in your pane instead, closing the question is your job: `inbox resolve <id> "<their answer>"`. a question back or a half-answer leaves it open.

# wrong agent

the user runs several agents at once and sometimes types into the wrong one. when a message differs greatly from what this session has been doing, or refers to something that never came up here, refuse it and check first: say in a line or two what this session is working on and what doesn't fit, ask whether it was meant for another agent, then end your turn. until they confirm, don't act on it, don't search the repos for something it might mean, and don't queue it in `inbox`. a normal follow-up or a clearly announced change of topic doesn't count.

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

