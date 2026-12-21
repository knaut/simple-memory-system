#!/usr/bin/env python3
"""Set one item aside, by line numbers: move it from .memory/ACTIVE.md to the end of
.memory/BACKLOG.md, dated by the day it was set aside.

    python3 -I .memory/TOOLING/set_aside_active_to_backlog.py [--check] [--date YYYY-MM-DD] START END

START and END are the 1-based line numbers of the item in ACTIVE.md: its
"## YYYY-MM-DD: headline" line and its last description line. One change is made
to the item, and none elsewhere: the date on its head line becomes the day it
was set aside, today's date on this machine's local clock, or --date if given.
It goes at the end of BACKLOG.md, which runs oldest first: with today's
date, the end is where it belongs. The description moves as it is.
Modelled on cancel_backlog_to_done.py; same mechanism.

Order of writes:
  1. BACKLOG.md is appended to (append mode, never truncated): one blank line
     between its last item and the set-aside one (none added if it already
     ends in a blank line), then the item, then a newline.
  2. ACTIVE.md is rewritten without the item and the blank line before it,
     through a temporary file in the same folder and an atomic replace.
If step 2 fails, the item is in both files, never in neither.

--check validates and writes nothing.

Guards, each of which refuses (exit 1) before anything is written:
  - either file does not open with its header, or does not end in a newline
  - START is not an item's head line, or END is before START or past the file
  - a line from START+1 to END is not a description line (blank, or a Markdown heading)
  - the line after END is not blank or the end of the file (the item would be cut)
  - the line before START is not blank
  - the headline ends in " [cancelled]" (a cancelled task belongs in DONE.md)
  - the headline is already in BACKLOG.md
And after each write: BACKLOG.md must be its old bytes plus the addition;
ACTIVE.md must be its old bytes with exactly the spliced lines gone.
"""

import argparse
import datetime
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, "..", "ACTIVE.md"))
TARGET = os.path.normpath(os.path.join(HERE, "..", "BACKLOG.md"))
SOURCE_HEADER = "# Active\n"
TARGET_HEADER = "# Backlog\n"
NAME = "set_aside_active_to_backlog"
CANCELLED = " [cancelled]"
ITEM_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}): (.+)$")
HEADING = re.compile(r"^ {0,3}#{1,6}(\s|$)")


def refuse(message):
    print(f"{NAME}: refused: {message}", file=sys.stderr)
    sys.exit(1)


def read(path, header):
    with open(path, "rb") as handle:
        data = handle.read()
    text = data.decode("utf-8")
    if not text.startswith(header):
        refuse(f"{path} does not open with its header ({header!r} ...)")
    if not text.endswith("\n"):
        refuse(f"{path} does not end in a newline")
    return data, text


def main():
    parser = argparse.ArgumentParser(description="Set one ACTIVE item aside to the end of BACKLOG.")
    parser.add_argument("start", type=int, help="line number of the item's head line")
    parser.add_argument("end", type=int, help="line number of the item's last line")
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    parser.add_argument("--date", help="day set aside, YYYY-MM-DD (default: today, local clock)")
    args = parser.parse_args()

    if args.date is None:
        set_aside_on = datetime.date.today().isoformat()
    else:
        try:
            set_aside_on = datetime.date.fromisoformat(args.date).isoformat()
        except ValueError:
            set_aside_on = None
        if set_aside_on != args.date:
            refuse(f"--date is not a valid YYYY-MM-DD date: {args.date!r}")

    source_bytes, source_text = read(SOURCE, SOURCE_HEADER)
    target_bytes, target_text = read(TARGET, TARGET_HEADER)

    lines = source_text.split("\n")[:-1]  # file ends in "\n"; drop the empty tail
    start, end = args.start, args.end
    if not (1 <= start <= end <= len(lines)):
        refuse(f"lines {start}-{end} are not within ACTIVE.md (1-{len(lines)})")
    match = ITEM_HEAD.match(lines[start - 1])
    if not match:
        refuse(f"line {start} is not an item heading line: {lines[start - 1]!r}")
    headline = match.group(2)
    if headline.endswith(CANCELLED):
        refuse(f"headline ends in {CANCELLED.strip()!r}; a cancelled task belongs in DONE.md: {headline!r}")
    for number in range(start + 1, end + 1):
        line = lines[number - 1]
        if not line.strip() or HEADING.match(line):
            refuse(f"line {number} is not a description line (it is blank or a Markdown heading): {line!r}")
    if end < len(lines) and lines[end].strip():
        refuse(f"line {end + 1} is not blank: the item would be cut ({lines[end]!r})")
    if start < 2 or lines[start - 2].strip():
        refuse(f"line {start - 1} is not blank")
    target_heads = {m.group(2) for l in target_text.split("\n") if (m := ITEM_HEAD.match(l))}
    if headline in target_heads:
        refuse(f"headline already in BACKLOG.md: {headline!r}")

    item = "\n".join(lines[start - 1 : end]) + "\n"
    new_head = f"## {set_aside_on}: {headline}"
    moved_item = "\n".join([new_head] + lines[start:end]) + "\n"
    remaining = lines[: start - 2] + lines[end:]  # drop the blank line before + the item
    new_source = ("\n".join(remaining) + "\n").encode("utf-8")
    separator = "" if target_text.endswith("\n\n") else "\n"
    addition = (separator + moved_item).encode("utf-8")

    # The splice must remove exactly the blank line before and the item, nothing else.
    cut = ("\n" + item).encode("utf-8")
    offset = len(("\n".join(lines[: start - 2]) + "\n").encode("utf-8")) if start > 2 else 0
    if source_bytes[:offset] + source_bytes[offset + len(cut):] != new_source \
            or source_bytes[offset : offset + len(cut)] != cut:
        refuse("internal: splice does not reconstruct ACTIVE.md; nothing written")

    if args.check:
        print(f"{NAME}: ok (check only): would set aside lines {start}-{end} as: {new_head}")
        return

    descriptor = os.open(TARGET, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, addition)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    with open(TARGET, "rb") as handle:
        if handle.read() != target_bytes + addition:
            refuse("BACKLOG.md is not its old bytes plus the item; ACTIVE.md not touched; inspect git diff now")

    mode = os.stat(SOURCE).st_mode & 0o777
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(SOURCE), prefix=".ACTIVE.", suffix=".tmp")
    try:
        os.write(descriptor, new_source)
        os.fsync(descriptor)
        os.close(descriptor)
        os.chmod(temporary, mode)
        with open(temporary, "rb") as handle:
            if handle.read() != new_source:
                refuse("temporary ACTIVE copy does not match; item is now in both files; inspect git diff now")
        os.replace(temporary, SOURCE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    with open(SOURCE, "rb") as handle:
        if handle.read() != new_source:
            refuse("ACTIVE.md is not as expected after the splice; inspect git diff now")

    print(f"{NAME}: set aside ACTIVE lines {start}-{end} to the end of BACKLOG.md as: {new_head}")


if __name__ == "__main__":
    main()
