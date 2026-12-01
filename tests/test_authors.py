"""Тесты сопоставления авторов со справочником сотрудников (заготовка)."""

import pandas as pd

from src.authors import author_key, match_authors, name_rows, name_scores, staff_keys
from src.criteria import Matching
from src.matching import AUTO, REVIEW

RULES = Matching(auto_accept=95, manual_review=85, author_accept=100, author_review=95)
STAFF = pd.DataFrame(
    {
        "staff_id": ["S1", "S2", "S3"],
        "full_name": [
            "Веселов Виктор Андреевич",
            "Веселова Вера Александровна",
            "Воробьёв Юрий Петрович",
        ],
    }
)


def candidates(*rows: tuple[str, str]) -> pd.DataFrame:
    """Авторы без ORCID: строки (doi, запись автора)."""
    return pd.DataFrame(rows, columns=["doi", "author"])


def test_author_key() -> None:
    assert author_key("Веселов В. А.") == "веселов ва"


def test_keys_and_scores() -> None:
    assert author_key("Воробьёв  Ю.П.") == "воробьев юп"
    assert staff_keys("Воробьёв Юрий Петрович") == ("воробьев юп", "vorobev yp")
    scores = name_scores(["Vorobev Y.P.", "Веселова В. А."], STAFF)
    assert scores.shape == (2, 3)
    assert scores[0, 2] == scores[1, 1] == 100
    assert scores[1, 0] < 100


def test_author_pairs() -> None:
    authors = candidates(
        ("d1", "Veselov V.A."),
        ("d1", "Veselova V.A."),
        ("d2", "Веселов В. А."),
        ("d2", "Петров П. П."),
    )
    found = pd.DataFrame({"doi": ["d2"], "staff_id": ["S1"]})
    result = match_authors(authors, found, STAFF, RULES)
    assert list(zip(result.doi, result.staff_id, result.status)) == [
        ("d1", "S1", AUTO),
        ("d1", "S2", AUTO),
        ("d2", "S2", REVIEW),
    ]


def test_split_between_all_authors() -> None:
    papers = pd.DataFrame(
        {"doi": ["a"], "year": [2025], "level": [1], "pub_amount": [60000]}
    )
    people = pd.DataFrame({"doi": ["a"] * 3})
    names = pd.DataFrame(
        {"doi": ["a"], "staff_id": ["S1"], "full_name": ["Веселов В. А."]}
    )
    assert name_rows(papers, people, names).amount.tolist() == [20000]
