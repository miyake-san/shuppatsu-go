# AGENTS.md

Always-on instructions for Go work in this repository, for any coding agent (Claude Code, Antigravity, Kiro, Codex, Cursor, Gemini CLI). Detailed guidance lives in the `shp-*` skills in [`skills/`](skills/); load them on demand, starting with `shp-router`.

If your tool reads `CLAUDE.md` instead, create one containing only `@AGENTS.md`.

## Security

- Never read, print or copy credential files: `.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `secrets.*`, `credentials*`, or cloud credential files in the home directory. Reference values through environment variables or a secrets manager.
- Never write secrets, tokens or passwords into code, tests, logs, specs, commits or chat. Use placeholders such as `<YOUR_API_KEY>`.
- Validate all external input at the boundary. Use parameterised SQL. Set timeouts on every network call. Never set `InsecureSkipVerify: true` outside tests.

## Go

- Read `go.mod` first: its `go` directive limits which language and library features you may use.
- Code is `gofmt`-clean. Return errors with context (`fmt.Errorf("load order %s: %w", id, err)`), inspect them with `errors.Is`/`errors.As`, handle each error once. `panic` only for impossible states.
- `context.Context` is the first parameter of anything that does I/O. Never store it in a struct.
- Accept interfaces, return concrete types; declare small interfaces in the consumer package.
- Never start a goroutine without knowing how it stops.
- Tests are table-driven with named cases (`t.Run`), written first, and run with `go test`.
- `log/slog` with key-value attributes. Do not log secrets or personal data.

## Process

- Pick skills per phase with `shp-router`. For a non-trivial change: `shp-incremental-build` + `shp-tdd`, then `shp-go-review`.
- Before adding an interface, layer or pattern, apply `shp-patterns-select`.
- Check technical claims (API, Go version, idiom) with `go doc` and trusted sites using `shp-go-verify`.
- After changing Go code run `gofmt -l .`, `go vet ./...` and `go test -short ./...`. Do not say "done" without command output as evidence.
- Cloud-provider work uses that provider's pack (`shp-aws-*` for AWS). Skip provider skills in projects that do not use that cloud.
