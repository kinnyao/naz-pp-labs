"""Тесты предварительного расчёта премирования."""

import pandas as pd
import pytest

from src.bonus import (
    accepted_publications,
    bonus_table,
    department_staff,
    normalize_orcid_column,
)
from src.criteria import Bonus, Criteria

RULES = Criteria(
    basis="тестовый пример",
    year_from=2025,
    year_to=2026,
    max_level=2,
    registry_version="тестовая версия",
)
BONUS = Bonus(
    basis="тестовое положение",
    department="АСУБП",
    level_1=60000,
    level_2=30000,
    person_cap=100000,
    fund=600000,
)
A = "0000-0002-1825-0097"  # сотрудник кафедры
B = "0000-0001-5109-3700"  # сотрудник другой кафедры
STAFF = pd.DataFrame(
    {
        "staff_id": ["S1", "S2", "S1"],
        "full_name": ["Иванов И. И.", "Петров П. П.", "Иванов И. И."],
        "orcid": [A, B, A],
        "department": ["АСУБП", "Химии", "Информатики"],  # S1 — совместитель
    }
)


def matched(*rows: tuple[str, int, int]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["doi", "year", "level"])


def authors(*rows: tuple[str, str | None]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["doi", "orcid"])


def test_share_between_all_authors() -> None:
    # три автора, из них один сотрудник кафедры и один без ORCID
    table = bonus_table(
        matched(("p1", 2025, 1)),
        authors(("p1", A), ("p1", B), ("p1", None)),
        STAFF,
        RULES,
        BONUS,
    )
    assert table["staff_id"].tolist() == ["S1"]
    assert table["amount"].tolist() == [20000]


def test_round_down() -> None:
    people = authors(("a", A), *[("a", None)] * 6)
    table = bonus_table(matched(("a", 2026, 2)), people, STAFF, RULES, BONUS)
    assert table["amount"].tolist() == [4285]


def test_year_and_level() -> None:
    rows = matched(("a", 2024, 1), ("b", 2025, 3), ("c", 2025, 2))
    selected = accepted_publications(rows, RULES, BONUS)
    assert selected["doi"].tolist() == ["c"]
    assert selected["pub_amount"].tolist() == [30000]


def test_orcid() -> None:
    values = pd.Series(
        [
            "https://orcid.org/" + A,
            "0000000218250097",
            " 0000-0002-1694-233x ",
            "0000-0002-1825-009",
            None,
        ]
    )
    result = normalize_orcid_column(values)
    assert result[:3].tolist() == [
        "0000000218250097",
        "0000000218250097",
        "000000021694233X",
    ]
    assert result[3:].isna().all()


def test_duplicate_staff() -> None:
    duplicate = STAFF.iloc[[0]].assign(staff_id="S3")
    with pytest.raises(ValueError):
        department_staff(pd.concat([STAFF, duplicate]), "АСУБП")
