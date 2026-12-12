import csv
import hashlib
import io
import json
import stat

import pytest

from english_exam import m4_nonkid_import as importer


def _csv(rows, fields=importer.FIELDS):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(fields)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


ROWS = [
    [
        "1",
        "test",
        "noun, verb",
        "A test, in context.",
        "check",
        "Try a test.",
        "https://example.org/a",
    ],
    ["2", "try", "verb", "Make an attempt.", "attempt", "Try again.", "https://example.org/b"],
]


def _parse(blob, count=2):
    return importer.candidates(blob, hashlib.sha256(blob).hexdigest(), count)


def test_preserves_fields_and_provenance():
    result = _parse(_csv(ROWS))
    assert result["rows"] == [
        dict(zip(importer.FIELDS, [int(row[0]), *row[1:]], strict=True)) for row in ROWS
    ]
    assert result["counts"] == {"rows": 2, "unique_lookup_headwords": 2}
    assert result["rights_status"] == "UNVERIFIED"
    assert result["retrieval_timestamp"] is None
    assert result["definition_provenance"]["independent_semantic_corroboration"] is False
    assert result["rank_provenance"]["version"] is None


@pytest.mark.parametrize(
    "blob",
    [
        _csv(ROWS, reversed(importer.FIELDS)),
        _csv([ROWS[0], ["3", *ROWS[1][1:]]]),
        _csv([ROWS[0], ["2", " TEST ", *ROWS[1][2:]]]),
        _csv([ROWS[0], ROWS[1][:-1]]),
        _csv([ROWS[0], [*ROWS[1][:-1], ""]]),
        _csv([ROWS[0], [*ROWS[1], "extra"]]),
        _csv([ROWS[0]]),
        _csv(ROWS) + b'\n"unterminated',
    ],
)
def test_rejects_bad_csv(blob):
    with pytest.raises((ValueError, csv.Error)):
        _parse(blob)


def test_wrong_digest():
    with pytest.raises(ValueError, match="digest"):
        importer.candidates(_csv(ROWS), "0" * 64, 2)


def test_private_output_is_deterministic_and_exclusive(tmp_path):
    tmp_path.chmod(0o700)
    result = _parse(_csv(ROWS))
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    importer.write_private(first, result)
    importer.write_private(second, result)
    assert first.read_bytes() == second.read_bytes()
    assert json.loads(first.read_bytes()) == result
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    with pytest.raises(FileExistsError):
        importer.write_private(first, {})
    assert json.loads(first.read_bytes()) == result
    assert sorted(p.name for p in tmp_path.iterdir()) == ["first.json", "second.json"]


def test_rejects_public_parent(tmp_path):
    tmp_path.chmod(0o755)
    with pytest.raises(ValueError, match="private"):
        importer.write_private(tmp_path / "data.json", {})
    assert not list(tmp_path.iterdir())
