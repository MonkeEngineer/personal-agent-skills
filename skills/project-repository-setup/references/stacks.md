# Stack-specific settings

Per-stack details for Step 4 in SKILL.md (`.editorconfig`) and G6 in github.md (Dependabot). Apply only the
rows for stacks that were detected or chosen. A repo can match several rows (for example
Go plus Docker). In a monorepo, set `directory` to the folder that holds each manifest.

## Detection

| Marker file | Stack | Dependabot ecosystem |
| --- | --- | --- |
| `go.mod` | Go | `gomod` |
| `package.json` | JS/TS (npm, pnpm and yarn all use `npm`) | `npm` |
| `pyproject.toml`, `requirements*.txt`, `Pipfile` | Python | `pip` (use `uv` if `uv.lock` exists) |
| `Cargo.toml` | Rust | `cargo` |
| `Dockerfile`, `compose.y*ml` | Docker | `docker` |
| `.github/workflows/*.yml` or any workflow created in this setup | GitHub Actions | `github-actions` (always included) |

### Weak hints

A `.gitignore` language template (for example the Go template that GitHub's UI offers:
`*.test`, `go.work`, "Golang" in its comments) shows the intended stack before any
manifest exists. Treat it as a hint only: ask the user to confirm, and apply the stack
only if they say yes.

If nothing matches and the user does not confirm a hint, treat the stack as undecided
(see "No stack yet" below).

## `.editorconfig` overrides

Append these after the stack-independent base from Step 9. The base already sets spaces,
the global indent size, and YAML/Markdown rules.

| Stack | Block |
| --- | --- |
| Go | `[*.go]`<br>`indent_style = tab` |
| Any Makefile | `[{Makefile,*.mk}]`<br>`indent_style = tab` |
| Python | `[*.py]`<br>`indent_size = 4` |
| JS/TS | `[*.{js,jsx,ts,tsx,mjs,cjs,json}]`<br>`indent_size = 2` |

Notes:

- Makefiles need tabs whatever the stack, so add that block whenever a Makefile exists
  or the user plans one.
- Go: `gofmt` uses tabs. Leave `indent_size` unset for `*.go` so editors use their tab width.
- Rust and the other stacks follow the global indent size (4 by default).

Example for a Go + Makefile project:

```ini
[*.go]
indent_style = tab

[{Makefile,*.mk}]
indent_style = tab
```

## Dependabot ecosystems

Add one entry per detected ecosystem to `.github/dependabot.yml`, next to the
`github-actions` entry:

```yaml
  - package-ecosystem: gomod
    directory: /
    schedule:
      interval: weekly
      day: monday

  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
      day: monday

  - package-ecosystem: pip
    directory: /
    schedule:
      interval: weekly
      day: monday

  - package-ecosystem: cargo
    directory: /
    schedule:
      interval: weekly
      day: monday

  - package-ecosystem: docker
    directory: /
    schedule:
      interval: weekly
      day: monday
```

Keep only the entries that match. Use the real manifest folder for `directory`.

## No stack yet

If no stack is detected and the user has not chosen one:

- Create only the stack-independent parts: the base `.editorconfig` and a Dependabot
  config with the `github-actions` ecosystem.
- Add this to AGENTS.md under "Project":

  ```markdown
  The tech stack has not been chosen yet. Once it is, add the matching `.editorconfig`
  overrides and Dependabot ecosystem, then document the build, test and lint commands here.
  ```

- List "stack-specific `.editorconfig` and Dependabot entries" under "skipped" in the
  final report.
