"""Тесты сведения выгрузки со справочником изданий."""

import pandas as pd
import pandera.pandas as pa
import pytest

from src.tables import (
    MatchedPublications,
    check_share,
    issn_keys,
    merge_registry,
    normalize_issn_column,
)

# дополнить случаями из таблицы 4.4 указаний
CASES = [
    ("0040-6090", "00406090"),  # обычная запись
    ("0012-365x", "0012365X"),
    ("0040 6090", "00406090"),
    ("0040‑6090", "00406090"),
    (" 0040-6090 ", "00406090"),
    ("1811-90266", None),
    ("АБВГДЕЖЗ", None),
    ("", None),
    (None, None),  # значение отсутствует
]


def test_normalize_issn_column() -> None:
    values = pd.Series([value for value, _ in CASES], dtype="str")
    result = normalize_issn_column(values)
    for (value, expected), got in zip(CASES, result, strict=True):
        if expected is None:
            assert pd.isna(got), value
        else:
            assert got == expected, value


def registry(*rows: tuple[str, str | None, str | None, int]) -> pd.DataFrame:
    columns = ["journal_id", "issn_print", "issn_online", "level"]
    return pd.DataFrame(list(rows), columns=columns)


def test_duplicate_issn_raises() -> None:
    table = registry(
        ("J1", "00406090", None, 1),
        ("J2", "00406090", "18792731", 2),
    )
    with pytest.raises(ValueError, match="разным изданиям"):
        issn_keys(table)


def test_electronic_issn_and_missing_number() -> None:
    journals = registry(*[("J1", "00406090", "18792731", 2)] * 3)
    publications = pd.DataFrame({"doi": ["a", "b"], "issn": ["18792731", None]})
    found, missing = merge_registry(publications, journals)
    assert found["doi"].tolist() == ["a"]
    assert found["level"].tolist() == [2]
    assert missing["doi"].tolist() == ["b"]


def test_minimum_share() -> None:
    assert check_share(9, 10, 0.9) == 0.9
    with pytest.raises(ValueError):
        check_share(8, 10, 0.9)


def test_invalid_publications() -> None:
    rows = pd.DataFrame({"doi": ["a", "a"], "level": [1, 5], "year": [2025, 2025]})
    rows["issn"] = "00406090"
    rows["journal_id"] = "J1"
    with pytest.raises(pa.errors.SchemaErrors) as error:
        MatchedPublications.validate(rows, lazy=True)
    assert {"doi", "level"} <= set(error.value.failure_cases["column"])
