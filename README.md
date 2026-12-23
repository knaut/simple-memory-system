**This project grew out of my [Bruno agent project](https://smallinvisibletext.substack.com/p/bruno-an-ai-agent-based-on-a-mnemonic) (link to substack blog post), which constructs memory wheels from any text-based source, in the style of mnemonic techniques from the 16th century.**

**This "simple memory system" is the deterministic on-disk memory system I used to manage the project. It includes the workflow, which is a simplified Kanban-style, with Python scripts and a Claude Code skill. It is designed to be a drop-in solution for any agent-driven project which deserves a memory system.**

**I encourage you to [read the blog post](https://smallinvisibletext.substack.com/p/bruno-an-ai-agent-based-on-a-mnemonic) to understand the broader context of this project, and why it became necessary.** Enjoy!

# simple-memory-system: a durable, on-disk working record for coding agents

An agent's context ends with the session. This gives a project a memory that doesn't: four
Markdown files in a `.memory/` folder at the project root. They hold what is waiting, what is
in hand, what is finished, and what the human has decided. A set of small Python scripts are
the only way those files change. The scripts append, or move an item between files, and they
refuse any write that would lose or alter existing text.

It is built for Claude Code. It ships with a skill that teaches an agent the pattern. Any
agent that can run a shell command can use it, and so can a human.

## Why scripts and not just files

Agents are good at keeping a to-do file and bad at keeping it intact. The common failures:

- an "append" that rewrites the whole file and drops its header or older entries
- a move from one list to another that rewrites the item along the way
- a history that quietly gets edited after the fact

Every script here guards against those. It checks that the file still opens with its header
and ends in a newline. It refuses duplicates and malformed or over-long items. Appends open
the file in append mode only. Moves append to the target first, then rewrite the source
through a verified temp file and an atomic replace. After each write it checks the result byte
for byte. If a move fails partway, the item ends up in both files, never in neither. Every
script has a `--check` mode that validates and writes nothing.

## What's in this folder

```
simple-memory-system/
├── README.md                          this file
├── template/
│   └── .memory/                       copy this into your project root
│       ├── BACKLOG.md                 tasks agreed, not started (oldest first)
│       ├── ACTIVE.md                  the task in hand, kept current
│       ├── DONE.md                    finished or cancelled tasks (append-only)
│       ├── RULINGS.md                 the human's final decisions (append-only)
│       └── tools/
│           ├── WORKFLOWS.md           the scripts' manual, case by case
│           ├── append_backlog.py      add a task
│           ├── append_active.py       add a task straight to ACTIVE
│           ├── move_backlog_to_active.py    start a task
│           ├── move_active_to_done.py       finish a task
│           ├── set_aside_active_to_backlog.py  pause a task
│           ├── cancel_backlog_to_done.py    cancel a waiting task
│           ├── append_done.py         record a finished item directly
│           └── append_ruling.py       record a ruling
└── skill/
    └── working-record/
        └── SKILL.md                   Claude Code skill: the pattern + when to use each script
```

The record files ship empty: each holds only its title, a short explanation, and an example of
its format.

## Requirements

- Python 3.8 or later, standard library only. Nothing to install.
- Any OS with a POSIX-ish shell for the heredoc examples. The scripts themselves are
  plain Python.

## Install

From the root of the project you want to give a memory (adjust the path to wherever this
folder lives):

```sh
# 1. the record and its tooling
cp -R /path/to/simple-memory-system/template/.memory ./.memory

# 2. the skill, for this project only ...
mkdir -p .claude/skills
cp -R /path/to/simple-memory-system/skill/working-record .claude/skills/

#    ... or for every project on this machine
mkdir -p ~/.claude/skills
cp -R /path/to/simple-memory-system/skill/working-record ~/.claude/skills/
```

If `.memory/` already exists in the project, don't overwrite it. Merge by hand, or choose
another location (see "Customizing").

3. **Tell your agent.** A skill is loaded when its description matches the task, but the
   record works best when the agent is told about it up front. Add something like this to the
   project's `CLAUDE.md` (or to your agent's system prompt):

   ```markdown
   ## Working record
   This project keeps its durable task memory in `.memory/` (BACKLOG, ACTIVE, DONE, RULINGS).
   At the start of every session, load the `working-record` skill and read the four
   files. Change them only through the scripts in `.memory/tools/`; never edit them by hand
   without asking me first.
   ```

4. **Decide whether to commit `.memory/`.** Committing it is recommended: git history becomes
   a second safety net for the record, and the record travels with the code. If you don't want
   to commit it, add `.memory/` to `.gitignore`.

5. **Check the install:**

```sh
python3 -I .memory/tools/append_backlog.py --check <<'ITEM'
## 2026-01-12: Try the memory system
- A dry run; nothing is written.
ITEM
```

It should print `append_backlog: ok (check only): would append ...`.

## How it works

### The four files

| File | Holds | Rule |
| --- | --- | --- |
| `BACKLOG.md` | tasks agreed, not started | oldest first |
| `ACTIVE.md` | the task in hand, usually one | its description is kept current as work goes on |
| `DONE.md` | finished or cancelled tasks | only appended, never edited |
| `RULINGS.md` | the human's final decisions | only appended; a newer ruling supersedes an older one by naming it |

### The flow

```
BACKLOG -> ACTIVE (work starts) -> DONE (finished, or cancelled)
             |
             +-> BACKLOG (set aside)
```

After any move, the item is in exactly one of the three task files. `RULINGS.md` sits
outside the flow.

### Formats

A task item is a level-2 heading with its date and a headline of at most 120 characters,
followed directly by description lines of at most 500 characters together. The description
can be any Markdown except headings and blank lines; a short bullet list is typical. Items are
separated by a blank line.

```markdown
## 2026-01-12: Add rate limiting to the public API
- Per-key token bucket, stored in Redis.
- 100 requests/minute by default, with a per-plan override.
- Return 429 with a `Retry-After` header when a bucket is empty.
- Open question: should burst allowance be per-plan or global?
```

A ruling is the human's decision, in their words, under a name they choose. The name is
capitals joined with hyphens, so it can be referred to unambiguously. Lines start with `> `
(the human's words) or `- ` (notes). A ruling that replaces an earlier one says so:

```markdown
## 2026-01-12: ANONYMOUS-CLIENTS-SHARE-ONE-BUCKET
> Keyless clients share a single bucket; don't give them their own.
- Supersedes: ANONYMOUS-CLIENTS-UNLIMITED
```

### The scripts

Run them from the project root as `python3 -I .memory/tools/<script>.py`. Each one finds the
record files relative to its own location. `-I` runs Python in isolated mode, so nothing in
the current directory can shadow the standard library.

| Event | Command |
| --- | --- |
| add a task | `append_backlog.py < item` |
| add a task straight to ACTIVE | `append_active.py < item` |
| start a task | `move_backlog_to_active.py START END` |
| finish a task | `move_active_to_done.py START END` |
| set a task aside | `set_aside_active_to_backlog.py [--date YYYY-MM-DD] START END` |
| cancel a waiting task | `cancel_backlog_to_done.py [--date YYYY-MM-DD] START END` |
| add a finished item directly | `append_done.py < item` |
| record a ruling | `append_ruling.py < ruling` |

- Items and rulings go on stdin. Use a heredoc with a quoted delimiter (`<<'ITEM'`) so
  quotes and special characters stay literal.
- `START END` are the line numbers of the whole item, from its heading line to its last
  description line. Get them with `grep -n '' .memory/BACKLOG.md`, and look them up again
  before every run.
- Run with `--check` first. It prints the headline it would act on; make sure it's the right
  one.
- A refusal exits 1, prints the reason on stderr, and writes nothing.
- A move keeps the item's date. A set-aside or cancel re-dates it to that day (local clock,
  or `--date`). A cancel also appends ` [cancelled]` to the headline.

`.memory/tools/WORKFLOWS.md` covers each case in detail, including what each script refuses.

### What has no script

Some changes are hand edits. The skill tells the agent to ask the human before making any of
them:

- keeping the ACTIVE task's description current as work moves
- rewording a BACKLOG item in place
- cancelling a task that is already in ACTIVE

A hand edit changes only the lines it means to. The title, explanation and format example at
the top of each file belong to the human.

## Using it without the skill

You don't need the skill. A human can run the scripts directly. Any other agent can be
pointed at `.memory/tools/WORKFLOWS.md` and the file headers, which together describe the
whole pattern. The skill adds the judgment: when to record what, when to stop and ask, and how
to treat rulings.

## Customizing

- **Limits** (120 / 500 characters) are constants at the top of each script (`HEADLINE_MAX`,
  `DESCRIPTION_MAX`). Change them in every script together, and in the files' headers.
- **Headers** can be reworded freely, except for their first line. The scripts check that each
  file opens with its title: `# Backlog`, `# Active`, `# Done`, `# Rulings`. Keep any example
  of the format inside a fenced code block, so it isn't mistaken for an item.
- **A second ruling ledger** (say, product decisions kept apart from engineering ones): copy
  `append_ruling.py` and change the constants block at its top: `NAME`, `LEDGER` (the
  file), and `HEADER_START` (`None` if that file has no header).
- **Another location:** the scripts expect the four files in the folder above `tools/`.
  If you rename `.memory/`, also update the paths in the headers, `WORKFLOWS.md` and the skill.
- **Your own folders** (specs, reports, archives) can live in `.memory/` alongside the record.
  The skill tells the agent not to write in them.
