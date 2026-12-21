# Rulings

An append-only ledger of the user's final decisions, oldest first. A ruling is never edited or
removed. A later ruling may supersede an earlier one, and says so with a line naming it
(`- Supersedes: NAME`). Follow the newest ruling on any question.

This file is one of four in `.memory/` that hold the project's task memory: `BACKLOG.md` (waiting),
`ACTIVE.md` (in hand), `DONE.md` (finished) and `RULINGS.md` (the user's final decisions). A task
is added to the backlog, moves to active when work starts, and moves to done when it's finished; it
is removed from one file as it's added to the next. The record is changed only through the scripts
in `.memory/TOOLING/`; their manual is `.memory/TOOLING/WORKFLOWS.md`.

Each ruling is a level-2 heading with its date and a name the user chose, in capitals joined with
hyphens (at most 120 characters). Below it, the user's words as a quote (`> `) and any notes as
bullets (`- `), at most 500 characters together.

```markdown
## YYYY-MM-DD: <NAME-IN-CAPITALS-JOINED-WITH-HYPHENS>
> <the user's words>
- <notes, at most 500 characters in all>
```
