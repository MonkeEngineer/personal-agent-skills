---
id: D-0
kind: decision
title: Use repository-local planning folder
status: accepted
created: 2026-12-19
updated: 2026-12-19
why: Keep planning readable offline and indexable alongside code
---

## Why

### Situation

Issue trackers live outside the repository and are unavailable offline.

### Options considered

- Host issue tracker only
- Repository-local markdown files

### Reason for the choice

Local markdown files with frontmatter stay versioned alongside code.

### Consequences

Contributors update task status in Git commits.
