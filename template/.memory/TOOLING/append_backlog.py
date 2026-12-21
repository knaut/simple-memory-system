#!/usr/bin/env python3
"""Append one task item to the end of .memory/BACKLOG.md.

BACKLOG.md runs oldest first, so a new task goes at the end. This script adds
it there and does nothing else: it opens the file in append mode and never
truncates or rewrites it. Usage:

    python3 -I .memory/TOOLING/append_backlog.py [--check] [--backlog PATH] < item.md

The item comes on stdin, as it is written in the task format:

    ## YYYY-MM-DD: <headline, at most 120 characters>
    - <description lines, at most 500 characters together>

--check validates the item and the file and writes nothing.

Guards, each of which refuses (exit 1, nothing written):
  - BACKLOG.md does not open with its header ("# Backlog\n")
  - BACKLOG.md does not end in a newline (a prior write may have been cut short)
  - the item is malformed, over a length limit, or marked [cancelled]
  - the item's headline is already in BACKLOG.md
  - after the write, the file is not exactly its old bytes plus the new item

Exactly one blank line is put between the last item and the new one: none is
added if the file already ends in a blank line.

Moving or editing an item already in BACKLOG.md (start, set aside, grooming)
is not this script's work.

Length convention (the same in every script that takes an item): the
description is the sum of each description line's characters.
"""

import argparse
import os
import re
import sys

HEADER_START = "# Backlog\n"
ITEM_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}): (.+)$")
HEADING = re.compile(r"^ {0,3}#{1,6}(\s|$)")
CANCELLED = " [cancelled]"
HEADLINE_MAX = 120
DESCRIPTION_MAX = 500
DEFAULT_BACKLOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "BACKLOG.md")


def refuse(message):
    print(f"append_backlog: refused: {message}", file=sys.stderr)
    sys.exit(1)


def parse_item(text):
    """Return (headline, normalized item text) or refuse."""
    lines = text.replace("\r\n", "\n").strip("\n").split("\n")
    if not lines or not lines[0]:
        refuse("empty item")
    match = ITEM_HEAD.match(lines[0])
    if not match:
        refuse(f"first line is not '## YYYY-MM-DD: <headline>': {lines[0]!r}")
    headline = match.group(2)
    if headline.endswith(CANCELLED):
        refuse("a [cancelled] item belongs in DONE.md, not BACKLOG.md")
    if len(headline) > HEADLINE_MAX:
        refuse(f"headline is {len(headline)} characters (max {HEADLINE_MAX})")
    description = lines[1:]
    if not description:
        refuse("no description lines")
    for number, line in enumerate(description, start=2):
        if not line.strip() or HEADING.match(line):
            refuse(f"item line {number} is not a description line (it is blank or a Markdown heading): {line!r}")
    total = sum(len(line) for line in description)
    if total > DESCRIPTION_MAX:
        refuse(f"description is {total} characters (max {DESCRIPTION_MAX})")
    return headline, "\n".join(lines) + "\n"


def existing_headlines(text):
    return {m.group(2) for line in text.split("\n") if (m := ITEM_HEAD.match(line))}


def main():
    parser = argparse.ArgumentParser(description="Append one item to .memory/BACKLOG.md.")
    parser.add_argument("--backlog", default=DEFAULT_BACKLOG, help="path to BACKLOG.md")
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = parser.parse_args()
    path = os.path.normpath(args.backlog)

    headline, item = parse_item(sys.stdin.read())

    with open(path, "rb") as handle:
        before = handle.read()
    text = before.decode("utf-8")
    if not text.startswith(HEADER_START):
        refuse(f"{path} does not open with its header ({HEADER_START!r} ...)")
    if not text.endswith("\n"):
        refuse(f"{path} does not end in a newline")
    if headline in existing_headlines(text):
        refuse(f"headline already in {path}: {headline!r}")

    separator = "" if text.endswith("\n\n") else "\n"
    addition = (separator + item).encode("utf-8")
    if args.check:
        print(f"append_backlog: ok (check only): would append {len(addition)} bytes to {path}")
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
        refuse(f"{path} is not its old bytes plus the item; inspect it with git diff now")
    print(f"append_backlog: appended {len(addition)} bytes to {path}: {headline}")


if __name__ == "__main__":
    main()
