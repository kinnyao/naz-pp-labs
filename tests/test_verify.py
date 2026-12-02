"""Тесты сверки публикаций с ответами сервиса (заготовка)."""

import pandas as pd

from src.client import FOUND, WorkResult
from src.criteria import Bonus
from src.verify import CONFIRMED, decide

BONUS = Bonus(
    basis="Положение (тест)",
    department="АСУБП",
    level_1=60000,
    level_2=30000,
    person_cap=100000,
    fund=60000,
)


def found(year: int, doi: str = "10.1/a") -> WorkResult:
    issued = {"date-parts": [[year, 3, 1]]}
    work = {"DOI": doi, "title": ["Статья"], "issued": issued}
    return WorkResult(doi, FOUND, work, 1)


def rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "doi": ["d1", "d2", "d3"],
            "year": [2025, 2025, 2025],
            "staff_id": ["S1", "S1", "S2"],
            "full_name": ["Иванов И. И.", "Иванов И. И.", "Петров П. П."],
            "amount": [60000, 52500, 30000],
        }
    )


def test_decide_confirmed() -> None:
    assert decide(found(2025), 2025) == (CONFIRMED, "")


def test_review_and_payments() -> None:
    from src.client import NOT_FOUND, UNAVAILABLE
    from src.verify import (
        NO_ANSWER,
        NOT_IN_SERVICE,
        YEAR_MISMATCH,
        confirmed_rows,
        distribute,
        verify_rows,
    )

    assert decide(found(2024), 2025)[0] == YEAR_MISMATCH
    assert decide(WorkResult("a", NOT_FOUND), 2025)[0] == NOT_IN_SERVICE
    assert decide(WorkResult("a", UNAVAILABLE), 2025)[0] == NO_ANSWER
    data = rows()
    decisions = verify_rows(
        data, [found(2025, "d1"), found(2024, "d2"), found(2025, "d3")]
    )
    confirmed = confirmed_rows(data, decisions)
    assert confirmed.doi.tolist() == ["d1", "d3"]
    paid = distribute(confirmed, BONUS)
    assert paid.publications.tolist() == [1, 1]
    assert paid.paid.sum() <= BONUS.fund
