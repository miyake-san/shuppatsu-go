# shuppatsu-go

A spec-driven Golang starter template pre-configured for Kiro, featuring opinionated project layout, steering rules, and automated workflows.

A **cloud-agnostic Go expert kit** (skills including a teaching skill and design-pattern skills, custom agents, steering, quality hooks and an MCP configuration) plus **cloud-provider packs**, one per provider (`shp-aws-*` today; `shp-gcp-*`, `shp-azure-*` and others can be added without touching the Go set).

It runs in **Kiro, Claude Code, Antigravity** and any other tool that reads [Agent Skills](https://agentskills.io) (Codex, Cursor, Gemini CLI, ...). The skills in [`skills/`](skills/) are the single source of truth; everything else for other harnesses is generated from the repo by [`scripts/build.py`](scripts/build.py). It also works offline through the zips in `dist/`, which makes it usable in restricted corporate environments.

## Install in any harness

| Harness | Command | You get |
|---|---|---|
| Claude Code, Antigravity, Kiro, Codex, Cursor, Gemini CLI, ... | `npx skills add miyake-san/shuppatsu-go --skill '*' -a claude-code -a antigravity -a kiro-cli` | the 24 skills, in each tool's own skills folder |
| Claude Code (plugin) | `claude plugin marketplace add miyake-san/shuppatsu-go` then `claude plugin install shuppatsu-go@shuppatsu-go` | skills + the 4 specialist subagents |
| Restricted environment | unzip `dist/shuppatsu-go-kit-claude-antigravity.zip` and follow its `INSTALL.md` (or `npx skills add <local-folder>`) | skills, subagents and rules, no network needed |
| Kiro | clone as a template, or the Kiro zips below | everything, including steering, hooks and MCP |

Notes:

- Use `--skill '*' -a <agent>` as above. `--all` installs into **every** agent the CLI knows, not just yours. Add `-g` for user level instead of the current project, and `--copy` to copy instead of symlink. The CLI needs Node 22.20+ and, for `owner/repo`, GitHub access.
- Skills are installed per harness; the always-on rules are in [`AGENTS.md`](AGENTS.md). Claude Code reads `AGENTS.md` only when there is no `CLAUDE.md`; if you have one, make it contain `@AGENTS.md`.
- Subagents and rules are not part of the Agent Skills format, so `npx skills` does not install them. Use the Claude plugin (subagents) or the bundle zip (subagents, rules, Antigravity workflows). In Antigravity the `/rules` and `/workflows` formats are documented separately; check them after copying.
- Skills that mention Kiro specs mean "your spec or ticket" in other tools.

## Contents

```text
skills/                             # SOURCE OF TRUTH: Agent Skills (SKILL.md folders)
├── shp-router/                     # entry point: which skill and agent for which phase
├── shp-go-verify/                  # validate work against go doc and trusted sites
├── shp-teach/                      # explains WHY code is written that way, with sources
├── shp-tdd/  shp-incremental-build/  shp-debugging/  shp-doubt-check/  shp-simplify/  shp-adr/
├── shp-patterns-select/  shp-api-design/  shp-observability/
├── shp-go-review/
├── shp-patterns-{creational,structural,behavioral,concurrency,architecture,resilience}/
└── shp-aws-{conventions,sdk,lambda,resilience,observability}/   # AWS pack
AGENTS.md                           # always-on rules for any agent
.claude-plugin/                     # Claude Code plugin + marketplace manifests
agents/                             # GENERATED: Claude Code subagents (from .kiro/agents)
.kiro/
├── shp-kit.md                      # kit summary (also shipped inside the Kiro zips)
├── skills/                         # GENERATED: copy of skills/ so the repo works as a Kiro template
├── steering/
│   ├── product.md                  # project: product context (fill in)
│   ├── tech.md                     # project: stack, toolchain, commands
│   ├── structure.md                # project: layout and dependency rules
│   ├── shp-go-style.md             # Go idioms, errors, concurrency, version-gated features
│   ├── shp-go-testing.md           # testing conventions
│   └── shp-security.md             # security baseline
├── agents/
│   ├── shp-go-expert.md            # cloud-agnostic Go expert builder, validates against docs
│   ├── shp-go-mentor.md            # read-only teacher (uses shp-teach), validates claims
│   ├── shp-go-reviewer.md          # read-only reviewer (uses shp-go-review), validates findings
│   └── shp-aws-builder.md          # AWS pack: AWS specialist with AWS guardrails
├── hooks/
│   └── shp-go-quality.json         # gofmt on save; go vet + go test on Stop; optional extras
├── providers/
│   └── aws/mcp.aws.json            # AWS pack: MCP servers to merge into settings/mcp.json
└── settings/
    └── mcp.json                    # gopls, disabled by default
scripts/
└── build.py                        # syncs .kiro/skills, generates agents/ and the zips; --check for CI
dist/
├── shuppatsu-go-kiro-kit-project.zip
├── shuppatsu-go-kiro-kit-global.zip
└── shuppatsu-go-kit-claude-antigravity.zip   # skills + subagents + rules for Claude Code, Antigravity, claude.ai
docs/
└── references.md                   # research, links, complementary materials, v1.1 changelog
THIRD_PARTY_NOTICES.md              # credits and MIT notices for the projects that inspired v1.1 skills
```

## Quick start (Kiro)

### Option A: use this repository as a template

Clone it (or use it as a GitHub template), open the folder in Kiro, then:

1. Fill in `.kiro/steering/product.md` and pick your IaC tool in `.kiro/steering/tech.md`.
2. Run `go mod init <module-path>`: the Stop hooks run `go vet` and `go test` and expect a `go.mod` at the workspace root.
3. Optionally enable MCP servers in `.kiro/settings/mcp.json` (see below).

### Option B: restricted environment (unzip the kit)

Download the zips from [`dist/`](dist/) (for example `https://github.com/miyake-san/shuppatsu-go/raw/main/dist/shuppatsu-go-kiro-kit-project.zip`). Each zip's root maps directly onto a `.kiro` folder.

| Zip | Unzip into | What you get |
|---|---|---|
| `shuppatsu-go-kiro-kit-project.zip` | `<your-project>\.kiro\` | Everything: steering, skills, agents, hooks, `settings/mcp.json` |
| `shuppatsu-go-kiro-kit-global.zip` | `%USERPROFILE%\.kiro\` | Only `shp-*` skills, agents and generic steering. No hooks, no `mcp.json`, no product-specific steering |

```powershell
# Project level, from the project root
Expand-Archive .\shuppatsu-go-kiro-kit-project.zip -DestinationPath .\.kiro

# User level (all projects)
Expand-Archive .\shuppatsu-go-kiro-kit-global.zip -DestinationPath $HOME\.kiro
```

Every file in the global zip is named `shp-*`, so it never overwrites your existing global files. The project zip also contains `product.md`, `tech.md`, `structure.md` and `settings/mcp.json`; avoid `-Force` if your project already has them. Restart Kiro or open a new chat after unzipping.

## What the kit provides

### Skills

| Skill | Use it when |
|---|---|
| `shp-teach` | You want to understand **why** code is written a certain way. Classifies each decision (language rule, idiom, pattern, platform guidance, project convention, trade-off), researches `go doc` and official Go docs, cites sources, and ends with a comprehension check. |
| `shp-router` | Start of a task, or unsure which skill applies. Maps phases (define, design, build, verify, review, ship) to skills and typical flows. |
| `shp-tdd` | Implementing behaviour or fixing a bug test-first: red-green-refactor, table-driven tests, fakes, fuzz and benchmarks, `go test` evidence gate. |
| `shp-incremental-build` | Delivering a spec task as thin, always-green slices (~100 lines) with scope discipline. |
| `shp-debugging` | A test fails, a goroutine hangs, a deployed function errors: reproduce, localize, reduce, fix, guard, with `-race`, Delve, pprof and logs. |
| `shp-doubt-check` | High-stakes or irreversible changes: state the claim, attack the assumptions, test the cheapest, record a verdict. |
| `shp-simplify` | Behaviour-preserving cleanup of working code, guarded by tests and Chesterton's Fence. |
| `shp-adr` | Recording a lasting architecture decision (`docs/adr`) with options, consequences and a revisit trigger. |
| `shp-patterns-select` | Before adding an interface, layer or pattern: reuse, refactor first, introduce a pattern, or do nothing (Rule of Three); verdicts for over-engineering. |
| `shp-api-design` | Designing exported Go APIs, HTTP/JSON endpoints and event schemas; error semantics, versioning, compatibility checks. |
| `shp-observability` | Adding `log/slog` logging, RED/USE metrics, OpenTelemetry traces, health checks and SLO alerts (provider backends live in the provider packs). |
| `shp-go-review` | Reviewing a diff, PR or spec task output with a severity-ranked checklist, five axes, change-size rules and an optional pattern-verdict audit. |
| `shp-patterns-creational` | Constructors, functional options, builder, factory, `sync.Once`, pools, `iota` enums, `init()` and global state, panic vs error. |
| `shp-patterns-structural` | Adapter, decorator/middleware, facade, proxy, composite, embedding. |
| `shp-patterns-behavioral` | Strategy, observer, command, chain of responsibility, state, template method, `iter.Seq` iterators, visitor. |
| `shp-patterns-concurrency` | errgroup, worker pools, pipelines, fan-out/fan-in, semaphores, timeouts, shutdown. |
| `shp-patterns-architecture` | Hexagonal/ports and adapters, service layer, repository, DI, unit of work, CQRS-lite, mapping to Kiro specs. |
| `shp-patterns-resilience` | Timeouts, retries with jitter, idempotency, circuit breaker, bulkhead, outbox, saga, dead-letter queues, partial batch failures. |

**AWS pack** (use only in projects on AWS):

| Skill | Use it when |
|---|---|
| `shp-aws-conventions` | Baseline AWS conventions for Go: SDK v2, Lambda handlers, IAM, config, secrets and ops (was Kiro steering before v1.4.0). |
| `shp-aws-sdk` | Writing or explaining code that uses the AWS SDK for Go v2 (config, clients, paginators, waiters, errors, testing, v1 migration). |
| `shp-aws-lambda` | Building, packaging (including Windows) and deploying Go Lambda functions on `provided.al2023`; API Gateway and event-source contracts. |
| `shp-aws-resilience` | AWS SDK retry modes, conditional-write idempotency, SQS partial batch responses, DLQ redrive, outbox with DynamoDB Streams, Step Functions sagas. |
| `shp-aws-observability` | CloudWatch Logs and Insights, Embedded Metric Format, X-Ray/ADOT, `otelaws`, Lambda and SQS metrics. |

The process, design and quality skills (`shp-router`, `shp-tdd`, `shp-incremental-build`, `shp-debugging`, `shp-doubt-check`, `shp-simplify`, `shp-adr`, `shp-patterns-select`, `shp-api-design`, `shp-observability`) were added in v1.1.0. They are original texts inspired by MIT-licensed projects, credited in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and in each skill's `metadata.inspired_by`; the full list of changes is in [`docs/references.md`](docs/references.md#what-changed-in-v110).

Try it: *"Use shp-teach to explain why `internal/order/service.go` is written this way"* or select code and ask *"why is this idiomatic?"*.

`shp-go-verify` (added in v1.2.0) validates work and explanations against `go doc` and an allow-list of trusted Go sites before anything is called done.

**Go set vs provider packs.** Everything not named `shp-<provider>-*` is cloud-agnostic Go and belongs to `shp-go-expert`. Each cloud provider is its own pack, named `shp-<provider>-*` with its own agent (AWS: `shp-aws-conventions`, `shp-aws-sdk`, `shp-aws-lambda`, `shp-aws-resilience`, `shp-aws-observability`, agent `shp-aws-builder`). Skills live in one flat folder, so packs are separated by name prefix. A future `shp-gcp-*` or `shp-azure-*` pack adds files without changing the Go set. `shp-go-mentor` and `shp-go-reviewer` are cloud-agnostic and load a pack's skills only when the code uses that provider.

### Agents

| Agent | Can edit? | Purpose |
|---|---|---|
| `shp-go-expert` | Yes | **Cloud-agnostic Go expert.** Builds test-first in thin slices, then validates its work against `go doc` and trusted sites (go.dev, pkg.go.dev, golang GitHub, Google/Uber style guides) with `shp-go-verify`. Loads no provider skills; destructive commands are denied. |
| `shp-go-mentor` | No | Teaches with `shp-teach`; validates every claim against trusted docs before stating it; may run `go doc`, `git log/blame` and use the web. |
| `shp-go-reviewer` | No | Reviews with `shp-go-review` (and `shp-doubt-check` on risky changes); validates each finding against trusted docs (unverifiable findings are marked as such); may run `go vet/test/build`, `gofmt -l`, linters, `govulncheck`, `gosec`, `git diff`. |
| `shp-aws-builder` | Yes | **AWS pack agent**: SDK v2, Lambda, event sources, IAM, IaC. Validates against `docs.aws.amazon.com`. Delegates general Go quality to the Go expert's rules. Go tooling allowed; `aws`, `sam`, `cdk`, `terraform`, `git commit/push` ask first; destructive commands denied. |

All agents deny reading credential files (`.env`, `*.pem`, `*.key`, `credentials*`, ...).

### Steering

| File | Inclusion | Scope |
|---|---|---|
| `product.md`, `tech.md`, `structure.md` | always | project only |
| `shp-security.md` | always | project and global |
| `shp-go-style.md` | `**/*.go`, `**/go.mod` | project and global |
| `shp-go-testing.md` | `**/*_test.go` | project and global |

Steering is Kiro-format. For other harnesses the same rules ship as `AGENTS.md` (condensed, always on) and, in the bundle zip, as Claude Code `.claude/rules` and Antigravity `.agents/rules`.

### Hooks (`.kiro/hooks/shp-go-quality.json`, Kiro hooks v1 format)

| Hook | Trigger | Default |
|---|---|---|
| `shp-gofmt-on-save` | `PostFileSave` on `*.go` | on |
| `shp-go-vet-on-stop` | `Stop` | on |
| `shp-go-test-on-stop` (`-short`) | `Stop` | on |
| `shp-golangci-lint-on-stop` | `Stop` | off (needs golangci-lint v2) |
| `shp-go-test-race-on-stop` | `Stop` | off (needs cgo / C toolchain) |
| `shp-govulncheck-on-stop` | `Stop` | off (needs govulncheck + network) |
| `shp-review-after-spec-task` | `PostTaskExec` (agent action) | off (uses extra credits) |

Turn hooks on or off by editing `"enabled"` in the JSON file.

### MCP servers (`.kiro/settings/mcp.json`)

All are **disabled by default** so nothing fails in a locked-down environment. Set `"disabled": false` for the ones you can run.

| Server | Requires | Notes |
|---|---|---|
| `gopls` | `go install golang.org/x/tools/gopls@latest` (v0.20+) | Official Go language server in MCP mode (`gopls mcp`) |

Provider servers are kept out of this file. For AWS, merge the entries of `.kiro/providers/aws/mcp.aws.json` into `mcpServers` (also all disabled by default):

| Server | Requires | Notes |
|---|---|---|
| `aws-mcp` | `uv`, AWS credentials | AWS MCP Server via `mcp-proxy-for-aws-cli`; change `AWS_REGION` to your Region |
| `aws-serverless` | `uv`, AWS profile | awslabs Serverless MCP server |
| `aws-documentation` | `uv` | Search AWS documentation |

## Naming convention

Every kit asset (skill, agent, generic steering file, hook) starts with **`shp-`** (short for shuppatsu). This guarantees that:

- no two kit skills share a name, and every skill's `name` matches its folder;
- kit skills never collide with popular complementary sets (`golang-*` from samber, `go-*` from cxuu, `aws-*` from the Agent Toolkit for AWS, `aidlc*`, and the unprefixed names used by Addy Osmani's, Superpowers' and Matt Pocock's sets such as `test-driven-development`), so Kiro's "workspace overrides global" rule never silently shadows one with the other.

Cloud-provider assets add the provider after the prefix: `shp-<provider>-<topic>` (for example `shp-aws-lambda`, a future `shp-gcp-functions`). Names in the Go set never contain a provider name. When you add a skill, keep the prefix, use lower-case words separated by hyphens (max 64 characters), make the folder name equal to `name:`, and check that the name is not already used. See [`docs/references.md`](docs/references.md#name-map-kit-vs-complementary-skills) for overlaps in purpose with external skills.

## Requirements

- Any Agent Skills harness for the skills (Claude Code, Antigravity, Kiro, ...). Kiro IDE 1.x or Kiro CLI v3 only for hooks (v1 format with PascalCase triggers), steering and Kiro agents.
- `npx skills add` needs Node 22.20+; the offline zips need nothing. `python` 3 only if you rebuild.
- Go toolchain. The kit targets Go 1.27; the `go` directive in your `go.mod` decides which features the agents may use.
- Optional: `gopls`, `golangci-lint` v2, `govulncheck`. AWS pack only: `uv` (AWS MCP servers) and AWS credentials.

## Contributing: single source of truth

Edit only the sources:

| Change | Edit |
|---|---|
| A skill (any harness) | `skills/<name>/SKILL.md` and its `references/` |
| An agent | `.kiro/agents/<name>.md` (Kiro format; the Claude version is generated) |
| A rule | `.kiro/steering/*.md` (and `AGENTS.md` if it is an always-on essential) |
| Hooks, MCP, providers | `.kiro/hooks`, `.kiro/settings`, `.kiro/providers` |

Then regenerate and commit the results (needs only Python 3):

```bash
python scripts/build.py          # syncs .kiro/skills and agents/, rebuilds the three zips in dist/
python scripts/build.py --check  # fails if generated files are stale; use it in CI
```

Never edit `.kiro/skills/` or `agents/` by hand: the next build overwrites them. Keep skill text harness-neutral (say "your spec or ticket", not `.kiro/specs`), and bump the version in `.claude-plugin/plugin.json` and `scripts/build.py` when you release.

## References and complementary materials

[`docs/references.md`](docs/references.md) lists the research behind this kit: Kiro documentation (powers, skills, steering, hooks, custom agents, MCP), official AWS assets (Agent Toolkit for AWS, Kiro powers, awslabs MCP servers, AI-DLC), Go skill collections, the gopls MCP server, and the primary Go and AWS documentation used to write the skills.

## License

[MIT](LICENSE)
