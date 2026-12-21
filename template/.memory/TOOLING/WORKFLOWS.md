# Workflows

How the `.memory/` working record is changed, case by case, through the scripts in this folder.

## Why

The record is changed only through these scripts, never by hand. Two failure modes motivate this:

- An agent "appends" by rewriting the whole file, and the header, format block and earlier items
  are silently lost.
- An agent moves an item and rewrites its description on the way, so history changes without a
  trace.

The scripts only append, or splice through a checked temporary file. A hand edit is the failure
mode they exist to prevent. **If a case isn't covered below, if you are tempted to edit by hand, or
if the user seems to be asking you to, ask the user first.**

## Common to every script

### Running

- Run from the project root: `python3 -I .memory/TOOLING/<script>.py [--check] ...`
- `--check` validates everything, writes nothing, and prints what it would do.
- A refusal exits 1, prints the reason on stderr, and writes nothing.
- Success exits 0 and prints one line naming what was written.
- Each script finds the record files relative to itself (`.memory/TOOLING/..`), so it works from
  any working directory.

### Item input (the `append_*` scripts)

- The item goes on stdin, exactly as written. A heredoc with a quoted delimiter (`<<'ITEM'`) keeps
  quotes and special characters literal.
- A task item is a heading line `## YYYY-MM-DD: <headline>` (headline at most 120 characters),
  followed by one or more description lines, at most 500 characters together. Description lines
  can be any non-blank Markdown that isn't a heading; a bullet list is the usual choice.
- A ruling is a heading line `## YYYY-MM-DD: <NAME>`, followed by lines that start with `> ` (the
  user's words) or `- ` (notes), at most 500 characters together.
- Lengths: the headline is counted without ` [cancelled]`; the description is the sum of its
  lines' characters.

### Line numbers (the `move_*`, `cancel_*` and `set_aside_*` scripts)

- `START` is the item's heading line; `END` is its last description line. Always the whole item.
- Find them with `grep -n '' .memory/<FILE>.md`.
- **They go stale after any change to the file.** Look them up again before each run. A range that
  lands on a different whole item passes the guards, so always run `--check` first and read the
  headline it prints.

### Guards (all scripts)

- The file opens with its own header (`# Backlog`, `# Active`, `# Done`, `# Rulings`).
- The file ends in a newline.
- The headline or ruling name is not already in the target.
- After the write, the target is exactly its old bytes plus the addition.

### How a move writes

1. Append to the target (append mode, never truncated), then verify.
2. Rewrite the source without the item and the blank line before it: write a temporary file in
   `.memory/`, verify it, atomically replace the source, then verify again.

A failure partway leaves the item in both files, never in neither.

### Example: adding a task

```sh
python3 -I .memory/TOOLING/append_backlog.py --check <<'ITEM'
## 2026-01-12: Write the migration guide for v2
- Cover the config rename and the removed flags.
ITEM
```

Then run the same command without `--check`.

## Case 1: add a task to BACKLOG

A new task, agreed but not started.

- Run `append_backlog.py < item`.
- It goes at the end (BACKLOG runs oldest first).
- Refuses: a `[cancelled]` headline, a malformed item, an item over length, a duplicate headline.

## Case 2: add a task straight to ACTIVE

The user asks (or implies) that a task goes into ACTIVE without passing through BACKLOG.

- Run `append_active.py < item`.
- It goes at the end of ACTIVE.
- Refuses: the same as case 1.
- If the user only implied it, confirm with them before writing.

## Case 3: start a task (BACKLOG to ACTIVE)

Work starts on a BACKLOG task.

- Run `move_backlog_to_active.py START END`.
- The item moves as it is: date and text unchanged.
- Refuses: the headline is already in ACTIVE.

## Case 4: finish a task (ACTIVE to DONE)

A task in ACTIVE is finished.

- Run `move_active_to_done.py START END`.
- The item moves as it is: date and text unchanged.
- Refuses: the headline is already in DONE.
- If the description should record the outcome, update it first (a hand edit; see "Not covered by
  a script").

## Case 5: set a task aside (ACTIVE to BACKLOG)

A task in ACTIVE is paused and goes back to waiting.

- Run `set_aside_active_to_backlog.py [--date YYYY-MM-DD] START END`.
- Its date becomes the day it was set aside (local clock, or `--date`), and it goes at the end of
  BACKLOG, so oldest-first order holds.
- Refuses: a `[cancelled]` headline (that belongs in DONE), a headline already in BACKLOG, an
  invalid `--date`.

## Case 6: cancel a task from BACKLOG (BACKLOG to DONE)

A waiting task is decided against.

- Run `cancel_backlog_to_done.py [--date YYYY-MM-DD] START END`.
- The heading becomes `## <day cancelled>: <headline> [cancelled]`; the description is unchanged.
- The day cancelled is the local clock's date, or `--date`.
- Refuses: a headline already `[cancelled]`, a headline already in DONE with or without the label,
  an invalid `--date`.
- **Note:** the default date comes from the clock, so the same run on another day writes another
  date.

## Case 7: add a finished item straight to DONE

An item for DONE that was never in ACTIVE (for example, work done in passing and recorded after
the fact).

- Run `append_done.py < item`.
- Accepts a `[cancelled]` headline.
- Refuses: a malformed item, an item over length, a duplicate headline.
- Whether this applies is the user's call; ask first.

## Case 8: record a ruling the user has made

A decision the user has made goes into `.memory/RULINGS.md`.

- Run `append_ruling.py < ruling`.
- The user names it and gives its words. Never record a ruling they have not made.
- Heading: `## YYYY-MM-DD: NAME-IN-CAPITALS-JOINED-WITH-HYPHENS`, name at most 120 characters.
- Lines: `> ` followed by the user's words, or `- ` followed by a note.
- `- Supersedes: <NAME>` must name a ruling already in the ledger, other than itself.
- Refuses: a date earlier than the last ruling's (the ledger runs oldest first), a duplicate name,
  a malformed heading or line.
- A second ledger (another kind of ruling, in its own file): copy the script and change its
  constants block.

Example:

```sh
python3 -I .memory/TOOLING/append_ruling.py --check <<'RULING'
## 2026-01-12: ANONYMOUS-CLIENTS-SHARE-ONE-BUCKET
> Keyless clients share a single bucket; don't give them their own.
- Supersedes: ANONYMOUS-CLIENTS-UNLIMITED
RULING
```

## Not covered by a script

Each of these is a hand edit. **Ask the user before touching the file.**

- Keeping ACTIVE's description current as work moves.
- Grooming a BACKLOG item in place (rewording, adding or dropping lines).
- Cancelling a task from ACTIVE. It needs the `[cancelled]` label, and there is no ACTIVE-to-DONE
  cancel script.
- Headers and format blocks belong to the user.
