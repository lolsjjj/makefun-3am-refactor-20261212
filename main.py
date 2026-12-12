#!/usr/bin/env python3
"""Deliver a single overnight-refactor joke to the grading folder.

The sentence itself lives beside this script in ``entry.txt``.  Keeping
the wording in a plain text file means the joke can be reviewed without
reading code, while this small program handles the mechanical part:
checking the line fits the contest limits, placing an exact copy where
the grader expects it, and confirming nothing changed in transit.

Only ``os`` and ``shutil`` are imported.  That restraint matters because
the grading machine offers a bare Python installation and mounts this
repository read-only; the sole place written to is the output folder.
"""

import os
import shutil

# Resolve paths from this file's location, never from the caller's
# working directory -- the grader launches us from the filesystem root.
SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))
BUNDLED_LINE = os.path.join(SCRIPT_FOLDER, "entry.txt")

MINIMUM_LENGTH = 1
MAXIMUM_LENGTH = 160


def read_and_check_line(path):
    """Return the raw bytes at *path* after applying the contest gate.

    The gate has three parts: the bytes must decode as UTF-8, the decoded
    text must run between one and one hundred sixty characters, and it
    must contain something besides whitespace.  Any failure aborts the
    run before a bogus output file can be produced.
    """
    with open(path, "rb") as handle:
        payload = handle.read()

    try:
        decoded = payload.decode("utf-8")
    except UnicodeDecodeError as problem:
        raise SystemExit("entry.txt is not valid UTF-8: %s" % problem)

    character_count = len(decoded)
    if character_count < MINIMUM_LENGTH or character_count > MAXIMUM_LENGTH:
        raise SystemExit(
            "entry.txt holds %d characters; the limit is %d to %d"
            % (character_count, MINIMUM_LENGTH, MAXIMUM_LENGTH)
        )
    if decoded.strip() == "":
        raise SystemExit("entry.txt contains only whitespace")

    return payload, character_count


def place_copy(payload):
    """Copy the bundled line into the output folder and verify it.

    ``MAKEFUN_OUTPUT_DIR`` names the destination when the grader sets
    it; otherwise ``/output`` is used.  After copying, the file is made
    world-readable and read back so a silent short write or truncation
    would surface as an error instead of a mysterious low score.
    """
    destination_folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(destination_folder, exist_ok=True)
    destination = os.path.join(destination_folder, "entry.txt")

    shutil.copyfile(BUNDLED_LINE, destination)
    os.chmod(destination, 0o644)

    with open(destination, "rb") as handle:
        landed = handle.read()
    if landed != payload:
        # Never leave a corrupted copy behind for the scorer to read:
        # remove the bad file first, then report what went wrong.
        try:
            os.remove(destination)
        except OSError:
            pass
        raise SystemExit(
            "copy mismatch: %d bytes sent, %d bytes found at %s"
            % (len(payload), len(landed), destination)
        )
    return destination


def run():
    payload, character_count = read_and_check_line(BUNDLED_LINE)
    destination = place_copy(payload)
    print("delivered a %d-character line to %s" % (character_count, destination))


if __name__ == "__main__":
    run()
