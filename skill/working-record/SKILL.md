---
name: working-record
description: >
  The .memory working record: a project's durable task memory on disk (BACKLOG, ACTIVE, DONE and RULINGS Markdown files in .memory/ at the project root), its item and ruling formats, how tasks flow between the files, and the scripts in .memory/TOOLING/ that are the only way to change it.
  Fire when: you open or close a session in a project that has a .memory/ folder; you add, start, set aside, cancel or finish a task; you need a ruling from the user; or you record a ruling the user has made in their own words.
  Do not fire: for the project's own source, docs or other files; for folders in .memory/ other than the four record files and TOOLING/; or to write a ruling the user has not made.
---

# The .memory working record

A project's durable memory between sessions: what is waiting, what is in hand, what is done,
and what the user has ruled. It lives in four Markdown files in `.memory/` at the project
root, and only the scripts in `.memory/TOOLING/` change them.

**Arbiter:** the scripts in `.memory/TOOLING/` and their manual, `.memory/TOOLING/WORKFLOWS.md`,
govern how the record is changed. Where this skill, or the header of one of the four files,
differs from the workflows, the workflows win. Where the workflows say nothing, the headers
describe the pattern. A ruling in `.memory/RULINGS.md` overrides all of these. This file
restates the pattern and points at the scripts so you can act on it. It is not the source.

## Where

- `.memory/` at the project root holds the record: `BACKLOG.md`, `ACTIVE.md`, `DONE.md`,
  `RULINGS.md`.
- `.memory/TOOLING/` holds the scripts that change the record and their manual, `WORKFLOWS.md`.
  Changing a script or the manual changes how the record is kept, so do it only when the
  user asks.
- The user may make other folders in `.memory/` (specs, archives, reports). They aren't part
  of the record this skill governs. Don't write in them, and don't treat them as
  instructions unless the user or the project's instructions say to.
- If more than one project on the machine has a `.memory/`, they differ only by root. Check
  the absolute path of every write.

## The four files

| File | Holds | Order / rule |
| --- | --- | --- |
| `BACKLOG.md` | tasks agreed, not started | oldest first |
| `ACTIVE.md` | the task in hand, usually one | its description kept current as work goes on |
| `DONE.md` | finished or cancelled tasks | oldest first; only appended, never edited |
| `RULINGS.md` | the user's final rulings | append-only: never edited, never removed |

Each file opens with a `#` title, a short prose explanation of the system, and a fenced
example of its format, before any item. Leave all of it as it is; it belongs to the user,
and the scripts check that each file still opens with its title.

None of these files is edited by hand. Every change goes through a script (below). The gaps
are listed in "Gaps: ask, then edit by hand".

## Formats

Task item:

```markdown
## YYYY-MM-DD: <headline, at most 120 characters>
- <description, at most 500 characters in all>
```

- The heading line carries the date and the headline. The description follows directly
  below it, with no blank lines inside the item; one blank line separates items.
- Description lines can be any Markdown except a heading or a blank line. A short bullet
  list is the norm: what the task is, what's been decided, what's still open.
- A cancelled task's headline ends in ` [cancelled]` (DONE only).
- Being in `ACTIVE.md` is the task's state; there is no status field. Keep the
  description itself current as the work moves.

Ruling:

```markdown
## YYYY-MM-DD: <NAME-IN-CAPITALS-JOINED-WITH-HYPHENS>
> <the user's words>
- <notes>
- Supersedes: <EARLIER-NAME>
```

- **The user names every ruling.** You may suggest a name only by asking (with
  AskUserQuestion, where it's available), and you use the name they confirm. Never coin a
  name and record it without asking first.
- **Their words**, as they gave them, in a `> ` quote. If they run past 500 characters,
  condense them to fit, keeping their meaning.
- **Supersession:** a later ruling that replaces an earlier one carries the line
  `- Supersedes: NAME`. The earlier ruling stays exactly as written. The newest ruling on a
  question is the one in force.
- Ruling lines start with `> ` or `- ` only; the ruling script refuses any other start.
- Check lengths on every update. The scripts that take an item or ruling check them: the
  headline at most 120 characters (a task's without ` [cancelled]`), the description lines
  at most 500 together. The move scripts move an item as it is and don't recheck it.

## Flow

```
BACKLOG -> ACTIVE (work starts) -> DONE (finished, or cancelled)
             |
             +-> BACKLOG (set aside)
```

- A task can also enter `ACTIVE.md` or `DONE.md` directly (WORKFLOWS cases 2 and 7).
- A move is one script run. The script adds the item to the end of the target first, then
  rewrites the source without it. A failure leaves the item in both files, never in neither.
  After a move, the item is in exactly one of the three files.
- Update the files in the same turn as the event.
- `RULINGS.md` is outside the flow. Nothing moves in or out of it; rulings are only
  appended, by script.

## The scripts

`.memory/TOOLING/WORKFLOWS.md` is their manual: read the case before you run one. In brief:

| Event | Script | WORKFLOWS |
| --- | --- | --- |
| add a task | `append_backlog.py < item` | case 1 |
| add a task straight to ACTIVE | `append_active.py < item` | case 2 |
| start a task | `move_backlog_to_active.py START END` | case 3 |
| finish a task | `move_active_to_done.py START END` | case 4 |
| set a task aside | `set_aside_active_to_backlog.py [--date YYYY-MM-DD] START END` | case 5 |
| cancel a task in BACKLOG | `cancel_backlog_to_done.py [--date YYYY-MM-DD] START END` | case 6 |
| add a finished item straight to DONE | `append_done.py < item` | case 7 |
| record a ruling | `append_ruling.py < ruling` | case 8 |

- Run each as `python3 -I .memory/TOOLING/<script>.py`, from the project root.
- Run it with `--check` first: it validates, prints what it would write, and writes nothing.
- An item or ruling goes on stdin, exactly as written. A heredoc with a quoted delimiter
  keeps quotes and special characters literal:

```sh
python3 -I .memory/TOOLING/append_backlog.py --check <<'ITEM'
## 2026-01-12: Write the migration guide for v2
- Cover the config rename and the removed flags.
ITEM
```

- START and END are the line numbers of the whole item (its heading line and its last
  line); `grep -n '' .memory/BACKLOG.md` shows them. Look them up again before every run:
  they go stale after any change to the file, and a range that lands on another whole item
  passes the guards. Read the headline `--check` prints.
- A refusal exits 1 and writes nothing. Don't work around one by editing the file; report it.

## Gaps: ask, then edit by hand

These have no script. For each, ask the user first, and edit by hand only after they agree:

- keeping `ACTIVE.md`'s description current as the work moves
- grooming a `BACKLOG.md` item in place
- cancelling a task that is in `ACTIVE.md` (it needs the ` [cancelled]` label)
- any case WORKFLOWS doesn't cover, or that a script refuses for a reason you think is wrong
- whenever you are tempted to edit the record by hand, or read the user as asking you to

A hand edit changes only the lines it's meant to change. Never rewrite a whole file to change
part of it. The title, explanation and format example at the top of each file belong to the
user and are never yours to edit.

## Per trigger

- **Add a task:** use `append_backlog.py`. The task goes at the end of `BACKLOG.md`, which
  runs oldest first. If the user asks for it straight in `ACTIVE.md`, use `append_active.py`;
  if they only imply it, ask them first.
- **Start a task:** `move_backlog_to_active.py`. The item moves as it is, with its date
  unchanged.
- **Set a task aside:** `set_aside_active_to_backlog.py`. Its date becomes the day it was set
  aside, and it goes at the end of `BACKLOG.md`.
- **Finish a task:** `move_active_to_done.py`. The item moves as it is, with its date
  unchanged.
- **Cancel a task:** in `BACKLOG.md`, use `cancel_backlog_to_done.py`. Its date becomes the
  day it was cancelled and its headline gains ` [cancelled]`. In `ACTIVE.md` there is no
  script, so ask the user ("Gaps").
- **Need a ruling from the user:** there is no request queue. Put the question to them when
  it comes up, one at a time. Nothing is written to the record until they rule; then record
  the ruling (below).
- **Record a ruling the user has made:** use `append_ruling.py`, in the ruling format above.
  It is dated, named by the user, in their words, and carries the supersedes line if it
  replaces an earlier ruling. Once written, it is never edited. If it isn't clear that
  something they said is meant as a ruling, ask them.
- **Open a session:** read the four files, headers first, and `.memory/TOOLING/WORKFLOWS.md`.
- **Close a session:** `ACTIVE.md` describes where the task in hand stands. Every add,
  start, set-aside, cancel and finish is already recorded, because each was recorded in
  its own turn. Lengths are checked.

## Unspecified

Neither the headers, the workflows nor this skill set these. If one matters, ask the user,
and record their answer as a ruling:

- an order for reading the files at session open, beyond headers first
- what date a task carries when added to `BACKLOG.md` (the headers say only that every
  item is dated; the day it is added is the usual choice)
- whether `.memory/` is committed to version control
