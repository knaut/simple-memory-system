# Active

The task in hand now, usually one, with its description kept up to date as work goes on. When it's
finished, move it to `DONE.md` as it is; if it's set aside, move it back to the end of
`BACKLOG.md`, dated by the day it was set aside.

This file is one of four in `.memory/` that hold the project's task memory: `BACKLOG.md` (waiting),
`ACTIVE.md` (in hand), `DONE.md` (finished) and `RULINGS.md` (the user's final decisions). A task
is added to the backlog, moves to active when work starts, and moves to done when it's finished; it
is removed from one file as it's added to the next. The record is changed only through the scripts
in `.memory/TOOLING/`; their manual is `.memory/TOOLING/WORKFLOWS.md`.

Each item is a level-2 heading with its date and a headline of at most 120 characters, then one or
more description lines (usually a bullet list) of at most 500 characters together, with no blank
lines inside an item. Items are separated by one blank line.

```markdown
## YYYY-MM-DD: <headline, at most 120 characters>
- <description, at most 500 characters in all>
```
