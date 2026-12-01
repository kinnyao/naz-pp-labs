"""Тесты сопоставления по названию издания (заготовка)."""

import numpy as np
import pandas as pd
import pytest

from src.criteria import Matching
from src.matching import (
    AUTO,
    NOT_FOUND,
    REVIEW,
    assign,
    classify,
    match_publications,
    match_titles,
    normalize_title,
    numbers,
    quality,
)
from src.models import Journal, Publication

RULES = Matching(
    auto_accept=95,
    manual_review=85,
    author_accept=100,
    author_review=95,
    abbreviations={"j": "journal", "вестн": "вестник"},
)


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Вестник прикладной информатики", "вестник прикладной информатики"),
        ("ВЕСТНИК  Прикладной информатики.", "вестник прикладной информатики"),
        ("Учёные записки", "ученые записки"),
        ("Food & Nutrition", "food and nutrition"),
        ("Food Science: Theory, Practice", "food science theory practice"),
        ("J. of Food Science", "journal of food science"),
        ("Вестн. ун-та", "вестник ун та"),
        (None, ""),
    ],
)
def test_normalize_title(title: str | None, expected: str) -> None:
    assert normalize_title(title, RULES.abbreviations) == expected


@pytest.mark.parametrize(
    ("score", "same", "expected"),
    [
        (100, True, AUTO),
        (95, True, AUTO),
        (94, True, REVIEW),
        (85, True, REVIEW),
        (84, True, NOT_FOUND),
        (99, False, NOT_FOUND),
    ],
)
def test_classify(score: int, same: bool, expected: str) -> None:
    assert classify(score, same, RULES) == expected


def test_numbers() -> None:
    assert numbers("вестник серия 2 экономика") == ["2"]
    assert numbers("proceedings of the 21st conference") == ["21"]
    assert numbers("journal of food science") == []


def test_candidates() -> None:
    journals = pd.DataFrame(
        {
            "journal_id": ["J1", "J2", "J3"],
            "title": [
                "Journal of Food Engineering",
                "Вестник Тихокамского центра. Серия 2. Экономика",
                "Труды Малозаводского аграрного университета",
            ],
        }
    )
    titles = [
        "J. of Food Engineering",
        "Вестник Тихокамского центра. Серия 3. Экономика",
        "Труды Малозаводского государственного университета",
        "Proceedings of the 5th Workshop on Robotics",
    ]
    result = match_titles(titles, journals, RULES)
    assert result.status.tolist() == [AUTO, NOT_FOUND, REVIEW, NOT_FOUND]
    assert result.journal_id.iloc[0] == "J1"


def test_threshold_quality() -> None:
    labels = pd.DataFrame(
        {"container_title": list("abcd"), "journal_id": ["1", "2", "3", None]}
    )
    found = labels.assign(
        journal_id=["1", "1", "3", "4"],
        score=[100, 96, 90, 97],
        same_numbers=[True, True, True, False],
    )
    assert quality(found, labels, 95) == pytest.approx((0.5, 1 / 3))
    assert quality(found, labels, 90) == pytest.approx((2 / 3, 2 / 3))


def test_publication_matches() -> None:
    journal = Journal("Вестник прикладной информатики", "20712456", None, 1)
    papers = [
        Publication("А", issns=["20712456"], journal_title="Другое"),
        Publication("Б", journal_title="Вестн. прикладной информатики"),
        Publication("В"),
    ]
    result = match_publications(papers, {"20712456": journal}, RULES)
    assert [item[1] for item in result] == [journal, journal, None]
    assert [item[2] for item in result] == [1, 1, 0]


def test_best_assignment() -> None:
    assert assign(np.array([[85.1, 90], [76.7, 88.6]])) == [(0, 0), (1, 1)]
