"""Тесты служебной записки (заготовка)."""

from datetime import date
from pathlib import Path

import pandas as pd

from src.criteria import Bonus, Criteria, Memo
from src.memo import PUBLICATIONS, MemoInfo, plural

TEMPLATE = Path("templates/memo.docx")


def test_plural() -> None:
    forms = {
        1: "публикация",
        2: "публикации",
        5: "публикаций",
    }
    assert {n: plural(n, PUBLICATIONS) for n in forms} == forms


def info(review: int) -> MemoInfo:
    return MemoInfo(
        memo=Memo(
            recipient="Директору института ПИИТМ",
            sender="заведующего кафедрой АСУБП",
            signer="Заведующий кафедрой АСУБП",
        ),
        criteria=Criteria(
            basis="Положение (тест)",
            year_from=2025,
            year_to=2025,
            max_level=2,
            registry_version="тестовый справочник",
        ),
        bonus=Bonus(
            basis="Положение о премировании (тест)",
            department="АСУБП",
            level_1=60000,
            level_2=30000,
            person_cap=100000,
            fund=60000,
        ),
        run_id=7,
        registry_sha256="0123456789abcdef",
        review=review,
        today=date(2026, 11, 20),
    )


def paid() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "staff_id": ["S1", "S2"],
            "full_name": ["Иванов Иван Иванович", "Петров Пётр Петрович"],
            "accrued": [112500, 30000],
            "capped": [100000, 30000],
            "share": [0.4615, 0.4615],
            "paid": [46150, 13845],
            "publications": [2, 1],
        }
    )


def test_document(tmp_path: Path) -> None:
    from docx import Document

    from src.memo import amount_words, memo_context, render_memo, table_rows

    for number in [11, 12, 13, 14, 111]:
        assert plural(number, PUBLICATIONS) == "публикаций"
    assert (
        amount_words(599940) == "Пятьсот девяносто девять тысяч девятьсот сорок рублей"
    )
    assert table_rows(paid())[0]["paid"] == "46 150"
    target = tmp_path / "memo.docx"
    render_memo(TEMPLATE, memo_context(paid(), info(1)), target)
    doc = Document(str(target))
    assert doc.tables[0].rows[-1].cells[-1].text == "59 995"
    assert "1 публикация" in " ".join(p.text for p in doc.paragraphs)
