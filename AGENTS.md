# AGENTS.md

This file provides guidance to AI coding assistants when working in this repository.

## Project

personal-agent-skills: A collection of personal agent skills.

## Structure

- `skills/<skill-name>/SKILL.md`: one folder per skill. The front matter needs `name`
  (same as the folder name, kebab-case) and `description` (what the skill does and when
  to trigger it). Put supporting files in `scripts/`, `references/` or `assets/` inside
  the skill folder.
- `.claude-plugin/marketplace.json`: Claude Code plugin marketplace manifest. Every skill
  folder must be listed in `plugins[0].skills`.
- `.antigravity-plugin/plugin.json`: Antigravity plugin manifest (auto-discovers
  `skills/*/SKILL.md`). Keep `version` in sync with `.claude-plugin/marketplace.json`.
- `.claude/skills`: symlink to `skills/` so Claude Code loads the skills inside this repo.
- `README.md`: keep the skills table in sync when adding, renaming or removing a skill.
- `tests/<skill-name>/`: unit tests and fixtures for skill scripts. Run the `local-project-management` tests with `python3 -m unittest discover -s tests/local-project-management`.

## Conventional commits

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):
`<type>(<scope>): <description>`. Types: `feat`, `fix`, `docs`, `chore`, `refactor`,
`test`, `ci`. Use the skill name as the scope when a change touches one skill,
for example `feat(project-repository-setup): add dependabot step`.

## AI attribution

Follow the `Assisted-by` convention from Fedora's
[AI-Assisted Contributions Policy](https://docs.fedoraproject.org/en-US/council/policy/ai-contribution-policy/):
when an AI tool meaningfully contributed, end the commit message or PR description with
`Assisted-by: AGENT_NAME:MODEL_VERSION`. Do not add `Co-Authored-By` for AI tools.
