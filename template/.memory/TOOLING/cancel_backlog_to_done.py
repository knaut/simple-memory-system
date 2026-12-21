#!/usr/bin/env python3
"""Cancel one item, by line numbers: move it from .memory/BACKLOG.md to the end of .memory/DONE.md,
with " [cancelled]" added to its headline.

    python3 -I .memory/TOOLING/cancel_backlog_to_done.py [--check] [--date YYYY-MM-DD] START END

START and END are the 1-based line numbers of the item in BACKLOG.md: its
"## YYYY-MM-DD: headline" line and its last description line. Two changes are
made to the item's head line, and none elsewhere: its date becomes the day it
was cancelled, and " [cancelled]" is added at its end. The day cancelled is
today's date on this machine's local clock, or --date if given. The description
moves as it is. Modelled on move_active_to_done.py; same mechanism.

Order of writes:
  1. DONE.md is appended to (append mode, never truncated): one blank line
     between its last item and the cancelled one (none added if it already
     ends in a blank line), then the item, then a newline.
  2. BACKLOG.md is rewritten without the item and the blank line before it,
     through a temporary file in the same folder and an atomic replace.
If step 2 fails, the item is in both files, never in neither.

--check validates and writes nothing.

Guards, each of which refuses (exit 1) before anything is written:
  - either file does not open with its header, or does not end in a newline
  - START is not an item's head line, or END is before START or past the file
  - a line from START+1 to END is not a description line (blank, or a Markdown heading)
  - the line after END is not blank or the end of the file (the item would be cut)
  - the line before START is not blank
  - the headline already ends in " [cancelled]"
  - the headline, with or without " [cancelled]", is already in DONE.md
And after each write: DONE.md must be its old bytes plus the addition;
BACKLOG.md must be its old bytes with exactly the spliced lines gone.
"""

import argparse
import datetime
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, "..", "BACKLOG.md"))
TARGET = os.path.normpath(os.path.join(HERE, "..", "DONE.md"))
SOURCE_HEADER = "# Backlog\n"
TARGET_HEADER = "# Done\n"
NAME = "cancel_backlog_to_done"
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
    parser = argparse.ArgumentParser(description="Cancel one BACKLOG item into DONE.")
    parser.add_argument("start", type=int, help="line number of the item's head line")
    parser.add_argument("end", type=int, help="line number of the item's last line")
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    parser.add_argument("--date", help="day cancelled, YYYY-MM-DD (default: today, local clock)")
    args = parser.parse_args()

    if args.date is None:
        cancelled_on = datetime.date.today().isoformat()
    else:
        try:
            cancelled_on = datetime.date.fromisoformat(args.date).isoformat()
        except ValueError:
            cancelled_on = None
        if cancelled_on != args.date:
            refuse(f"--date is not a valid YYYY-MM-DD date: {args.date!r}")

    source_bytes, source_text = read(SOURCE, SOURCE_HEADER)
    target_bytes, target_text = read(TARGET, TARGET_HEADER)

    lines = source_text.split("\n")[:-1]  # file ends in "\n"; drop the empty tail
    start, end = args.start, args.end
    if not (1 <= start <= end <= len(lines)):
        refuse(f"lines {start}-{end} are not within BACKLOG.md (1-{len(lines)})")
    match = ITEM_HEAD.match(lines[start - 1])
    if not match:
        refuse(f"line {start} is not an item heading line: {lines[start - 1]!r}")
    headline = match.group(2)
    if headline.endswith(CANCELLED):
        refuse(f"headline already ends in {CANCELLED.strip()!r}: {headline!r}")
    for number in range(start + 1, end + 1):
        line = lines[number - 1]
        if not line.strip() or HEADING.match(line):
            refuse(f"line {number} is not a description line (it is blank or a Markdown heading): {line!r}")
    if end < len(lines) and lines[end].strip():
        refuse(f"line {end + 1} is not blank: the item would be cut ({lines[end]!r})")
    if start < 2 or lines[start - 2].strip():
        refuse(f"line {start - 1} is not blank")
    target_heads = {m.group(2) for l in target_text.split("\n") if (m := ITEM_HEAD.match(l))}
    if headline in target_heads or headline + CANCELLED in target_heads:
        refuse(f"headline already in DONE.md: {headline!r}")

    item = "\n".join(lines[start - 1 : end]) + "\n"
    cancelled_head = f"## {cancelled_on}: {headline}{CANCELLED}"
    cancelled_item = "\n".join([cancelled_head] + lines[start:end]) + "\n"
    remaining = lines[: start - 2] + lines[end:]  # drop the blank line before + the item
    new_source = ("\n".join(remaining) + "\n").encode("utf-8")
    separator = "" if target_text.endswith("\n\n") else "\n"
    addition = (separator + cancelled_item).encode("utf-8")

    # The splice must remove exactly the blank line before and the item, nothing else.
    cut = ("\n" + item).encode("utf-8")
    offset = len(("\n".join(lines[: start - 2]) + "\n").encode("utf-8")) if start > 2 else 0
    if source_bytes[:offset] + source_bytes[offset + len(cut):] != new_source \
            or source_bytes[offset : offset + len(cut)] != cut:
        refuse("internal: splice does not reconstruct BACKLOG.md; nothing written")

    if args.check:
        print(f"{NAME}: ok (check only): would cancel lines {start}-{end} as: {cancelled_head}")
        return

    descriptor = os.open(TARGET, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, addition)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    with open(TARGET, "rb") as handle:
        if handle.read() != target_bytes + addition:
            refuse("DONE.md is not its old bytes plus the item; BACKLOG.md not touched; inspect git diff now")

    mode = os.stat(SOURCE).st_mode & 0o777
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(SOURCE), prefix=".BACKLOG.", suffix=".tmp")
    try:
        os.write(descriptor, new_source)
        os.fsync(descriptor)
        os.close(descriptor)
        os.chmod(temporary, mode)
        with open(temporary, "rb") as handle:
            if handle.read() != new_source:
                refuse("temporary BACKLOG copy does not match; item is now in both files; inspect git diff now")
        os.replace(temporary, SOURCE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    with open(SOURCE, "rb") as handle:
        if handle.read() != new_source:
            refuse("BACKLOG.md is not as expected after the splice; inspect git diff now")

    print(f"{NAME}: cancelled BACKLOG lines {start}-{end} into DONE.md as: {cancelled_head}")


if __name__ == "__main__":
    main()
