import re

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.normalize import normalize_doi, normalize_issn


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0040-6090", "00406090"),
        ("0012-365x", "0012365X"),
        ("0040 6090", "00406090"),
        ("1811-90266", None),
        ("АБВГДЕЖЗ", None),
        ("", None),
        (None, None),
    ],
)
def test_issn(raw: str | None, expected: str | None) -> None:
    assert normalize_issn(raw) == expected


@given(st.text())
def test_normalize_properties(raw: str) -> None:
    result = normalize_issn(raw)
    if result is not None:
        assert re.fullmatch(r"[0-9]{7}[0-9X]", result)
        assert normalize_issn(result) == result


@given(st.text(st.characters(categories=["Nd"]), min_size=8, max_size=8))
def test_only_ascii_digits_accepted(raw: str) -> None:
    expected = raw if raw.isascii() else None
    assert normalize_issn(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10.5555/ABC", "10.5555/abc"),
        (" 10.5555/a ", "10.5555/a"),
        ("https://doi.org/10.5555/a", "10.5555/a"),
        ("https://example.org/10.5555/a", None),
        (None, None),
    ],
)
def test_doi(raw: str | None, expected: str | None) -> None:
    assert normalize_doi(raw) == expected


suffix = st.text("abcdefXYZ0123456789.-", min_size=1, max_size=10)
spaces = st.text(" ", max_size=3)


@given(suffix, st.booleans(), st.booleans(), spaces, spaces)
def test_doi_properties(
    tail: str, upper: bool, prefix: bool, left: str, right: str
) -> None:
    doi = "10.5555/" + tail
    raw = doi
    if prefix:
        raw = "https://doi.org/" + raw
    if upper:
        raw = raw.upper()
    assert normalize_doi(left + raw + right) == doi.lower()
