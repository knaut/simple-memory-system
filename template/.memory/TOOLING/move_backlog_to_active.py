#!/usr/bin/env python3
"""Move one item, by line numbers, from .memory/BACKLOG.md to the end of .memory/ACTIVE.md.

    python3 -I .memory/TOOLING/move_backlog_to_active.py [--check] START END

START and END are the 1-based line numbers of the item in BACKLOG.md: its
"## YYYY-MM-DD: headline" line and its last description line. The item moves as
it is, unchanged.

Order of writes:
  1. ACTIVE.md is appended to (append mode, never truncated): one blank line
     between its last item and the moved one (none added if it already ends in
     a blank line), then the item, then a newline.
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
  - the item's headline is already in ACTIVE.md
And after each write: ACTIVE.md must be its old bytes plus the addition;
BACKLOG.md must be its old bytes with exactly the spliced lines gone.
"""

import argparse
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BACKLOG = os.path.normpath(os.path.join(HERE, "..", "BACKLOG.md"))
ACTIVE = os.path.normpath(os.path.join(HERE, "..", "ACTIVE.md"))
BACKLOG_HEADER = "# Backlog\n"
ACTIVE_HEADER = "# Active\n"
ITEM_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}): (.+)$")
HEADING = re.compile(r"^ {0,3}#{1,6}(\s|$)")


def refuse(message):
    print(f"move_backlog_to_active: refused: {message}", file=sys.stderr)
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
    parser = argparse.ArgumentParser(description="Move one BACKLOG item to the end of ACTIVE.")
    parser.add_argument("start", type=int, help="line number of the item's head line")
    parser.add_argument("end", type=int, help="line number of the item's last line")
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = parser.parse_args()

    backlog_bytes, backlog_text = read(BACKLOG, BACKLOG_HEADER)
    active_bytes, active_text = read(ACTIVE, ACTIVE_HEADER)

    lines = backlog_text.split("\n")[:-1]  # file ends in "\n"; drop the empty tail
    start, end = args.start, args.end
    if not (1 <= start <= end <= len(lines)):
        refuse(f"lines {start}-{end} are not within BACKLOG.md (1-{len(lines)})")
    match = ITEM_HEAD.match(lines[start - 1])
    if not match:
        refuse(f"line {start} is not an item heading line: {lines[start - 1]!r}")
    headline = match.group(2)
    for number in range(start + 1, end + 1):
        line = lines[number - 1]
        if not line.strip() or HEADING.match(line):
            refuse(f"line {number} is not a description line (it is blank or a Markdown heading): {line!r}")
    if end < len(lines) and lines[end].strip():
        refuse(f"line {end + 1} is not blank: the item would be cut ({lines[end]!r})")
    if start < 2 or lines[start - 2].strip():
        refuse(f"line {start - 1} is not blank")
    active_heads = {m.group(2) for l in active_text.split("\n") if (m := ITEM_HEAD.match(l))}
    if headline in active_heads:
        refuse(f"headline already in ACTIVE.md: {headline!r}")

    item = "\n".join(lines[start - 1 : end]) + "\n"
    remaining = lines[: start - 2] + lines[end:]  # drop the blank line before + the item
    new_backlog = ("\n".join(remaining) + "\n").encode("utf-8")
    separator = "" if active_text.endswith("\n\n") else "\n"
    addition = (separator + item).encode("utf-8")

    # The splice must remove exactly the blank line before and the item, nothing else.
    cut = ("\n" + item).encode("utf-8")
    offset = len(("\n".join(lines[: start - 2]) + "\n").encode("utf-8")) if start > 2 else 0
    if backlog_bytes[:offset] + backlog_bytes[offset + len(cut):] != new_backlog \
            or backlog_bytes[offset : offset + len(cut)] != cut:
        refuse("internal: splice does not reconstruct BACKLOG.md; nothing written")

    if args.check:
        print(f"move_backlog_to_active: ok (check only): would move lines {start}-{end}: {headline}")
        return

    descriptor = os.open(ACTIVE, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, addition)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    with open(ACTIVE, "rb") as handle:
        if handle.read() != active_bytes + addition:
            refuse("ACTIVE.md is not its old bytes plus the item; BACKLOG.md not touched; inspect git diff now")

    mode = os.stat(BACKLOG).st_mode & 0o777
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(BACKLOG), prefix=".BACKLOG.", suffix=".tmp")
    try:
        os.write(descriptor, new_backlog)
        os.fsync(descriptor)
        os.close(descriptor)
        os.chmod(temporary, mode)
        with open(temporary, "rb") as handle:
            if handle.read() != new_backlog:
                refuse("temporary BACKLOG copy does not match; item is now in both files; inspect git diff now")
        os.replace(temporary, BACKLOG)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    with open(BACKLOG, "rb") as handle:
        if handle.read() != new_backlog:
            refuse("BACKLOG.md is not as expected after the splice; inspect git diff now")

    print(f"move_backlog_to_active: moved BACKLOG lines {start}-{end} to the end of ACTIVE.md: {headline}")


if __name__ == "__main__":
    main()
