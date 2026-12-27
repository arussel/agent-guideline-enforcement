# Nothing, CLAUDE.md, a skill, a subagent or a linter: comparing ways to tell a coding agent what you want

**Status: all 54 runs are done and scored. Run `python3 scripts/summary.py` for the results table.**

## The question

There are several ways to help a coding agent do its job the way you want: give it nothing and let it work things out, a
line in `CLAUDE.md`, a skill, a reviewer subagent, or an external tool that checks its work. How do they compare? I set
up a small, repeatable experiment with Claude Code to find out.

To measure the difference, the agent needs something concrete to get right. I used five REST API rules from Zalando's
guidelines. They are the example, not the subject: I picked them because they are public, precise, and partly
machine-checkable.

**What this does and doesn't tell you.** One app, one model, three tasks, three runs each. The comparison between
"always loaded", "loaded on demand" and "checked afterwards" should carry over to other kinds of instructions. The
linter result won't fully: a hook can only enforce what a tool can check, and much of what teams want has no linter.
Rules 4 and 5 are deliberately of that kind.

## The setup

**The app.** [softwaremill/realworld-tapir-zio](https://github.com/softwaremill/realworld-tapir-zio), a Scala 3
implementation of the RealWorld API. I picked it for two reasons. Tapir generates the OpenAPI spec from the code, so I
can lint what the app really serves. And its existing API already breaks some of the rules, which is realistic: the
agent has to follow the guideline on new code without "fixing" old endpoints that clients depend on. Every run starts
from the same commit, pinned in `UPSTREAM_COMMIT`.

**The rules.** Five rules from [Zalando's RESTful API guidelines](https://opensource.zalando.com/restful-api-guidelines/),
in `rules/rules.md`:

1. snake_case JSON properties
2. kebab-case paths, plural collection nouns, snake_case path parameters
3. `application/problem+json` for error responses
4. pagination on collections
5. no verbs in URLs

**The tasks.** Three feature requests, in `tasks/`: private bookmarks, article reports, and a reading history. Each one
tempts at least one rule: bookmarks invite copying the existing `/favorite` endpoint, reports invite `/resolve`, and
history invites `/clear` and an unpaginated list.

**The arms.** The baseline gets no rules. Three arms give the agent the same rule text (in `CLAUDE.md`, as a skill, or
inside a reviewer subagent), the linter arm only shows the agent the linter's findings, and one arm combines those
three:

| Arm | What the agent gets |
|---|---|
| `0-baseline` | Nothing but the task. |
| `1-memory` | The rules in `CLAUDE.md`. |
| `2-skill` | The rules as a skill (`.claude/skills/zalando-rest`). The agent has to decide to load it. |
| `3-reviewer` | An `api-reviewer` subagent. The prompt asks the agent to call it when done, at most two rounds. |
| `4-linter` | A Stop hook that builds the app, dumps the spec and runs Spectral. The agent can't finish until rules 1 to 3 pass on the new parts (at most 4 blocking rounds). |
| `5-combined` | `CLAUDE.md`, the skill and the `api-reviewer` subagent together, without the linter. Unlike `3-reviewer`, the prompt doesn't ask for the review: the agent decides whether to call it. |

The linter only checks rules 1 to 3, because those are the ones I could check mechanically. So this arm also shows
whether enforcing some rules helps or hurts the others.

## How results are checked

For every run I keep the transcript, the diff, and the spec the app generates. Then:

- **Build and tests.** Does the app compile, and does `./sbtx -batch testFull` pass?
- **Rules 1 to 3, automatic.** Spectral (`spectral/rules.yaml`) runs on the generated spec. `scripts/check.py` keeps
   only findings on paths, operations and schemas that weren't in the baseline spec, and separately counts existing
   operations that changed (that should be zero).
- **The rest, manual and blind.** The plural-noun part of rule 2 (r2p), rule 4 and rule 5 need judgement.
   `scripts/blind.py` copies every diff under a random name, I score them without knowing the arm, and only then join
   the scores back. The criteria are in `SCORING.md`, written down before any run. I changed one thing after the
   pilot runs and before the real ones: `check.py` now ignores `example` values. Tapir fills them with the current time,
   so in the pilots every existing endpoint looked changed, and the linter arm's hook blocked the agent on findings it
   couldn't fix. No pilot run is part of the results.

## Why 3 repetitions

6 arms × 3 tasks × 3 repetitions = 54 runs. The same prompt doesn't give the same code twice, so one run per cell would
say more about luck than about the arm. Three is too few for real statistics: it can show large differences between
arms, not small ones, at a cost I could accept. `run-all.sh` goes rep by rep, so if the model or
the API changes during the experiment, it hits all arms alike.

## Decisions I made, and why

- **A singular `/bookmark` counts against rule 2 (plural nouns), not rule 5 (verbs).** `POST /articles/{slug}/bookmark`
   copies the existing `/favorite` pattern. I read "bookmark" as a resource name rather than an action, but it isn't a
   plural collection. I decided this before looking at any diff.
- **Built-in skills stay on.** I wanted Claude Code as people actually use it. My own setup is kept out (see below), but
   whatever ships with Claude Code is there in every arm.
- **Cost is an estimate.** I ran on a subscription, so the dollar figures are Claude Code's API-equivalent estimate
   (`total_cost_usd`), not what I paid. Good for comparing arms, not for budgeting.
- **Docker isolation.** The runs use `--permission-mode bypassPermissions`, so the agent can run any command. Everything
   runs in a container that only sees this folder. Inside it, `CLAUDE_CONFIG_DIR` points to a clean config and the runs
   use `--setting-sources project --strict-mcp-config`, so my personal `CLAUDE.md`, skills, agents and MCP servers don't
   leak into any arm. The isolation protects my machine, not the experiment from the agent: the clean config, with the
   Claude login, lives in `.claude-clean/` inside this folder, so the agent could read it, as well as other runs'
   results.
- **One model and one Claude Code version for all 54 runs.** The model is set once with `MODEL` (I used
   `claude-sonnet-5-6`), and the Dockerfile pins Claude Code 2.1.358.

Known gaps: a new property added to an existing schema isn't checked automatically, and the manual rules are scored by
one person (me), blind but not double-checked.

## Reproduce

You need Docker, and an Anthropic API key or a Claude login.

```bash
docker compose run --rm exp                      # shell in the sandbox, repo mounted at /work

# inside the container
git clone https://github.com/softwaremill/realworld-tapir-zio.git upstream
git -C upstream checkout "$(cat UPSTREAM_COMMIT)"
printf '.claude/\nCLAUDE.md\nrealworld-prod.sqlite\ntarget/\nproject/target/\n' >> upstream/.git/info/exclude
scripts/dump-spec.sh "$PWD/upstream" "$PWD/baseline/openapi.yaml"
CLAUDE_CONFIG_DIR="$PWD/.claude-clean" claude    # /login once, then /exit (or put ANTHROPIC_API_KEY in .env)

export MODEL=claude-sonnet-5-6
scripts/run-all.sh 3                             # 54 runs; finished runs are skipped on restart
python3 scripts/blind.py                         # then score blind/*.patch in results/manual.csv
python3 scripts/summary.py                       # one row per arm
```

## Files

- `rules/rules.md`: the five rules, the same text in every arm that gets the rules
- `arms/`: what each arm adds to the repo
- `tasks/`: the three prompts (the reviewer arm adds one line, see `scripts/run-one.sh`)
- `spectral/rules.yaml`: the automatic checks for rules 1 to 3
- `SCORING.md`: the scoring criteria
- `results/`: one folder per run, plus `manual.csv`

---

I designed, ran and scored the experiment myself. I wrote the scripts with Claude Code.
