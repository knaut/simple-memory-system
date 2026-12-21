# Done

Finished tasks, oldest first. Entries are only added, never edited: they are the history of what
was done and what it showed. A headline ending in `[cancelled]` marks a task that was decided
against; it is moved here like a finished one, dated by when it was cancelled.

This file is one of four in `.memory/` that hold the project's task memory: `BACKLOG.md` (waiting),
`ACTIVE.md` (in hand), `DONE.md` (finished) and `RULINGS.md` (the user's final decisions). A task
is added to the backlog, moves to active when work starts, and moves to done when it's finished; it
is removed from one file as it's added to the next. The record is changed only through the scripts
in `.memory/TOOLING/`; their manual is `.memory/TOOLING/WORKFLOWS.md`.

Each item is a level-2 heading with its date and a headline of at most 120 characters, then one or
more description lines (usually a bullet list) of at most 500 characters together, with no blank
lines inside an item. Items are separated by one blank line.

```markdown
## YYYY-MM-DD: <headline, at most 120 characters>[ [cancelled]]
- <description, at most 500 characters in all>
```
