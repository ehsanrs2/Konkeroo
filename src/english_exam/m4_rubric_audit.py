"""Read-only local audit of a pinned append-only provisional rubric revision."""

import argparse
import sqlite3
import sys
from pathlib import Path

from english_exam.m4_rubrics import load_catalog, validate_extension


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("content", "previous", "expanded"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
        parser.add_argument(f"--{flag}-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        previous = load_catalog(
            args.previous, args.previous_sha256, args.content, args.content_sha256
        )
        expanded = load_catalog(
            args.expanded, args.expanded_sha256, args.content, args.content_sha256
        )
        added = validate_extension(previous, expanded)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Rubric audit failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(
        f"Append-only audit passed: previous={len(previous.records)}, "
        f"expanded={len(expanded.records)}, added={added}"
    )
    print("Structural validation only; semantic review remains provisional.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
