#!/usr/bin/env python3
"""Append one ruling to the end of .memory/RULINGS.md.

RULINGS.md is append-only: a ruling is never edited or removed. This script
adds one at the end and does nothing else: it opens the file in append mode and
never truncates or rewrites it. Usage:

    python3 -I .memory/TOOLING/append_ruling.py [--check] [--ledger PATH] < ruling.md

The ruling comes on stdin, as it is written:

    ## YYYY-MM-DD: <NAME, CAPITALS-JOINED-WITH-HYPHENS>
    > <the user's words, quoted>
    - <any note on the ruling>
    - Supersedes: <NAME>            (only if it replaces an earlier ruling)

--check validates the ruling and the ledger and writes nothing.

Refuses (exit 1, nothing written) unless:
  ledger
  - it opens with its header ("# Rulings") and ends in a newline
  - every dated heading in it is a well-formed ruling heading
  heading
  - it is "## YYYY-MM-DD: NAME", NAME capitals or digits joined with single hyphens
  - its date is a real date, not earlier than the last ruling's (oldest first)
  - NAME is at most 120 characters, and not already in the ledger
  description
  - at least one line; each starts "> " (a quote) or "- " (a note), then text
  - at most 500 characters together
  - a line starting "- Supersedes" reads exactly "- Supersedes: NAME",
    naming a ruling already in this ledger, other than itself
After the write, the ledger must be exactly its old bytes plus the ruling.

A second ledger (rulings of another kind, kept in their own file) needs only a
copy of this script with the constants in the block below changed.
"""

import argparse
import datetime
import os
import re
import sys

# --- this ledger ---------------------------------------------------------------
NAME = "append_ruling"
LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RULINGS.md")
HEADER_START = "# Rulings\n"  # None: the ledger has no header
# -------------------------------------------------------------------------------

HEADLINE_MAX = 120
DESCRIPTION_MAX = 500
RULING_NAME = r"[A-Z0-9]+(?:-[A-Z0-9]+)*"
DATED_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}): (.*)$")
HEAD = re.compile(rf"^## (\d{{4}}-\d{{2}}-\d{{2}}): ({RULING_NAME})$")
SUPERSEDES = re.compile(rf"^- Supersedes: ({RULING_NAME})$")


def refuse(message):
    print(f"{NAME}: refused: {message}", file=sys.stderr)
    sys.exit(1)


def read_ledger(path):
    """Return (bytes, names in order, last date) or refuse."""
    with open(path, "rb") as handle:
        data = handle.read()
    text = data.decode("utf-8")
    if HEADER_START is not None and not text.startswith(HEADER_START):
        refuse(f"{path} does not open with its header ({HEADER_START!r} ...)")
    if text and not text.endswith("\n"):
        refuse(f"{path} does not end in a newline")
    names, last_date = [], None
    for number, line in enumerate(text.split("\n"), start=1):
        if not DATED_HEAD.match(line):
            continue
        match = HEAD.match(line)
        if not match:
            refuse(f"{path} line {number} is not a well-formed ruling heading: {line!r}")
        names.append(match.group(2))
        last_date = match.group(1)
    return data, names, last_date


def parse_ruling(text, names, last_date):
    """Return (name, normalized ruling text) or refuse."""
    lines = text.replace("\r\n", "\n").strip("\n").split("\n")
    if not lines or not lines[0]:
        refuse("empty ruling")
    match = HEAD.match(lines[0])
    if not match:
        refuse(f"first line is not '## YYYY-MM-DD: <CAPITALS-JOINED-WITH-HYPHENS>': {lines[0]!r}")
    date, name = match.groups()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        refuse(f"not a real date: {date}")
    if last_date is not None and date < last_date:
        refuse(f"date {date} is earlier than the last ruling's ({last_date}); the ledger runs oldest first")
    if len(name) > HEADLINE_MAX:
        refuse(f"{name} is {len(name)} characters (max {HEADLINE_MAX})")
    if name in names:
        refuse(f"{name} is already in the ledger")

    description = lines[1:]
    if not description:
        refuse("no description lines")
    for number, line in enumerate(description, start=2):
        if not (line.startswith("> ") or line.startswith("- ")) or not line[2:].strip():
            refuse(f"ruling line {number} is not '> ' or '- ', then text: {line!r}")
        if line.startswith("- Supersedes"):
            superseded = SUPERSEDES.match(line)
            if not superseded:
                refuse(f"ruling line {number} is not '- Supersedes: <NAME>': {line!r}")
            if superseded.group(1) == name:
                refuse(f"ruling line {number}: a ruling cannot supersede itself")
            if superseded.group(1) not in names:
                refuse(f"ruling line {number}: {superseded.group(1)} is not in the ledger")
    total = sum(len(line) for line in description)
    if total > DESCRIPTION_MAX:
        refuse(f"description is {total} characters (max {DESCRIPTION_MAX})")
    return name, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Append one ruling to its ledger.")
    parser.add_argument("--ledger", default=LEDGER, help="path to the ledger")
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = parser.parse_args()
    path = os.path.normpath(args.ledger)

    before, names, last_date = read_ledger(path)
    name, ruling = parse_ruling(sys.stdin.read(), names, last_date)

    text = before.decode("utf-8")
    separator = "" if (not text or text.endswith("\n\n")) else "\n"
    addition = (separator + ruling).encode("utf-8")
    if args.check:
        print(f"{NAME}: ok (check only): would append {name} ({len(addition)} bytes) to {path}")
        return

    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, addition)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)

    with open(path, "rb") as handle:
        after = handle.read()
    if after != before + addition:
        refuse(f"{path} is not its old bytes plus the ruling; inspect it with git diff now")
    print(f"{NAME}: appended {name} ({len(addition)} bytes) to {path}")


if __name__ == "__main__":
    main()
