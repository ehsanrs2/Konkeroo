"""Import the captured Nonkid CSV as private, unreviewed lexical candidates."""

import argparse
import csv
import hashlib
import io
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

VERSION = "nonkid-private-candidates-v1"
SOURCE_ID = "nonkid-common-5000"
PIN = "a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa"
SOURCE_URL = "https://nonkid.com/data/nonkid-simple-definitions-5000.csv"
FIELDS = (
    "rank",
    "word",
    "parts_of_speech",
    "short_definition",
    "main_meaning",
    "example",
    "url",
)


def candidates(blob: bytes, pin: str, expected_rows: int) -> dict:
    """Preserve source text; do not infer POS or sense equivalence."""
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("CSV digest mismatch")
    reader = csv.reader(io.StringIO(blob.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != list(FIELDS):
        raise ValueError("Unexpected CSV header")
    rows = []
    words = set()
    for rank, values in enumerate(reader, 1):
        if len(values) != len(FIELDS) or any(not value.strip() for value in values):
            raise ValueError("Malformed or empty CSV field")
        row = dict(zip(FIELDS, values, strict=True))
        if row["rank"] != str(rank):
            raise ValueError("Expected contiguous source rank in file order")
        word = row["word"].strip().casefold()
        if word in words:
            raise ValueError("Duplicate lookup headword")
        words.add(word)
        row["rank"] = rank
        rows.append(row)
    if len(rows) != expected_rows or expected_rows <= 0:
        raise ValueError("Unexpected CSV row count")
    return {
        "version": VERSION,
        "source_id": SOURCE_ID,
        "revision": "sha256:" + pin,
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "source_url": SOURCE_URL,
        "source_page": "https://nonkid.com/open-data",
        "source_sha256": pin,
        "source_bytes": len(blob),
        "retrieval_timestamp": None,
        "http_etag": None,
        "http_last_modified": None,
        "declared_license": "CC BY 4.0",
        "attribution": "Data: Nonkid (https://nonkid.com), CC BY 4.0",
        "rights_status": "UNVERIFIED",
        "rank_provenance": {
            "upstream": "https://github.com/rspeer/wordfreq",
            "version": None,
            "configuration": None,
            "redistribution_status": "PENDING_UPSTREAM_RIGHTS_REVIEW",
        },
        "definition_provenance": {
            "ai_assisted": True,
            "grounded_on": "Open English WordNet (publisher statement)",
            "independent_semantic_corroboration": False,
        },
        "counts": {"rows": len(rows), "unique_lookup_headwords": len(words)},
        "rows": rows,
    }


def write_private(output: Path, result: dict) -> None:
    parent = output.parent.resolve(strict=True)
    if stat.S_IMODE(parent.stat().st_mode) & 0o077:
        raise ValueError("Expected private output directory")
    destination = parent / output.name
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Output already exists")
    data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    fd, name = tempfile.mkstemp(prefix=".nonkid-", dir=parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.link(name, destination)
    finally:
        Path(name).unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = candidates(args.source.read_bytes(), PIN, 5000)
        if result["source_bytes"] != 1380019:
            raise ValueError("Unexpected captured source size")
        write_private(args.output, result)
    except (OSError, ValueError, csv.Error) as exc:
        sys.stderr.write(f"Nonkid import failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print("Private Nonkid candidates: 5000 rows; unreviewed, no ranking or learning changes.")
    print("NONKID_IMPORT_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
