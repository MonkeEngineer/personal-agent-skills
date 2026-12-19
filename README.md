# Personal Agent Skills

A collection of personal agent skills

## Layout

Each skill lives in its own folder under `skills/`, with a `SKILL.md` file that has
`name` and `description` front matter:

```
skills/
└── <skill-name>/
    ├── SKILL.md        # required: front matter + instructions
    └── ...             # optional: scripts/, references/, assets/
```

| Skill | Description |
| --- | --- |
| [local-project-management](skills/local-project-management/SKILL.md) | Manage repository-local tasks and decisions in a versioned `planning/` folder with frontmatter validation, sequential numbering, and next-task listing |
| [project-repository-setup](skills/project-repository-setup/SKILL.md) | Full professional repository setup for a new or existing project on GitHub (full setup) or on Forgejo, Gitea and other Git hosts (files and a manual settings checklist) |

## Using the skills

### Claude Code

Install the skills as a plugin marketplace:

```
/plugin marketplace add MonkeEngineer/personal-agent-skills
/plugin install personal-agent-skills@personal-agent-skills
```

Or copy or symlink a single skill into `~/.claude/skills/` (all projects) or
`<project>/.claude/skills/` (one project):

```bash
ln -s "$PWD/skills/project-repository-setup" ~/.claude/skills/
```

Inside this repository, `.claude/skills` links to `skills/`, so Claude Code picks up
every skill automatically.

### Antigravity CLI

Install or update the plugin directly from GitHub with the Antigravity CLI (`agy`):

```bash
agy plugin install https://github.com/MonkeEngineer/personal-agent-skills
```

Or from a local clone (run `git pull` before re-running to update):

```bash
agy plugin install .
```

Verify it is installed and both skills are loaded:

```bash
agy plugin list
```

### Other agents

Any agent that supports the `SKILL.md` format can load these folders. For example,
link them into the agent's skills directory (such as `~/.agents/skills/` or
`~/.codex/skills/`), or use the [`skills`](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add MonkeEngineer/personal-agent-skills
```

## Adding a skill

1. Create `skills/<skill-name>/SKILL.md` with `name` (matching the folder) and `description`.
2. Add the folder to the `skills` list in `.claude-plugin/marketplace.json` (Antigravity auto-discovers `skills/*/SKILL.md` from `.antigravity-plugin/plugin.json`).
3. Bump `version` in both `.claude-plugin/marketplace.json` and `.antigravity-plugin/plugin.json`.
4. Add a row to the table above.

## License

This project is licensed under the [MIT License](LICENSE): you can use, copy, modify
and distribute it freely, as long as you keep the copyright and license notice.
