"""Служебная записка на премирование по шаблону DOCX."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from docxtpl import DocxTemplate
from num2words import num2words

from src.criteria import Bonus, Criteria, Memo

PUBLICATIONS = ("публикация", "публикации", "публикаций")
EMPLOYEES = ("сотрудник", "сотрудника", "сотрудников")
RUBLES = ("рубль", "рубля", "рублей")


@dataclass
class MemoInfo:
    """Сведения для записки, кроме таблицы выплат."""

    memo: Memo  # реквизиты из config/criteria.toml
    criteria: Criteria
    bonus: Bonus
    run_id: int  # номер запуска сверки
    registry_sha256: str  # контрольная сумма справочника изданий
    review: int  # число публикаций на ручной проверке
    today: date


def plural(number: int, forms: tuple[str, str, str]) -> str:
    """Форма слова для числа: 1 публикация, 2 публикации, 5 публикаций."""
    n = abs(number)
    if 11 <= n % 100 <= 14:
        return forms[2]
    if n % 10 == 1:
        return forms[0]
    return forms[1] if 2 <= n % 10 <= 4 else forms[2]


def format_amount(amount: int) -> str:
    """Сумма с разделением разрядов: 599940 -> «599 940»."""
    return f"{amount:,}".replace(",", " ")


def rubles(amount: int) -> str:
    """Сумма в рублях: «599 940 рублей», «1 рубль»."""
    return f"{format_amount(amount)} {plural(amount, RUBLES)}"


def period_text(criteria: Criteria) -> str:
    """Отчётный период: «2025 год» или «2024–2025 годы»."""
    if criteria.year_from == criteria.year_to:
        return f"{criteria.year_from} год"
    return f"{criteria.year_from}–{criteria.year_to} годы"


def table_rows(paid: pd.DataFrame) -> list[dict[str, Any]]:
    """Строки таблицы записки: №, ФИО, публикации, начислено, к выплате."""
    return [
        {
            "number": i,
            "name": r["full_name"],
            "publications": int(r["publications"]),
            "accrued": format_amount(int(r["capped"])),
            "paid": format_amount(int(r["paid"])),
        }
        for i, r in enumerate(paid.to_dict("records"), 1)
    ]


def memo_context(paid: pd.DataFrame, info: MemoInfo) -> dict[str, Any]:
    """Значения полей шаблона записки."""
    total = int(paid.paid.sum())
    n = int(paid.publications.sum())
    return {
        "recipient": info.memo.recipient,
        "sender": info.memo.sender,
        "signer": info.memo.signer,
        "date": info.today.strftime("%d.%m.%Y"),
        "basis": info.bonus.basis,
        "period": period_text(info.criteria),
        "rows": table_rows(paid),
        "count": n,
        "accrued": format_amount(int(paid.capped.sum())),
        "paid": format_amount(total),
        "people": f"{len(paid)} {plural(len(paid), EMPLOYEES)}",
        "publications": f"{n} {plural(n, PUBLICATIONS)}",
        "total": rubles(total),
        "total_words": amount_words(total),
        "fund": rubles(info.bonus.fund),
        "cap": rubles(info.bonus.person_cap),
        "share": f"{paid.share.iloc[0]:.4f}".replace(".", ",") if len(paid) else "0",
        "review": f"{info.review} {plural(info.review, PUBLICATIONS)}",
        "registry": info.criteria.registry_version,
        "sha": info.registry_sha256[:12],
        "run_id": info.run_id,
    }


def render_memo(template: Path, context: dict[str, Any], path: Path) -> None:
    """Заполняет шаблон и сохраняет записку."""
    document = DocxTemplate(str(template))
    document.render(context)
    document.save(str(path))


# Основной уровень: сумма прописью


def amount_words(amount: int) -> str:
    """Сумма прописью: 600000 -> «Шестьсот тысяч рублей»."""
    return f"{num2words(amount, lang='ru').capitalize()} {plural(amount, RUBLES)}"
