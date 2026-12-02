"""Сверка премируемых публикаций со сведениями сервиса метаданных."""

import pandas as pd

from src.client import FOUND, NOT_FOUND, WorkResult
from src.criteria import Bonus
from src.fund import best_share, payments, person_totals
from src.loaders import CrossrefWork, get_year

CONFIRMED = "подтверждена"
NOT_IN_SERVICE = "не найдена в сервисе"
NO_ANSWER = "сервис недоступен"
YEAR_MISMATCH = "расхождение года"


def decide(result: WorkResult, year: int) -> tuple[str, str]:
    """Решение по публикации и его причина."""
    if result.status == NOT_FOUND:
        return NOT_IN_SERVICE, "Ответ 404"
    if result.status != FOUND or not result.work:
        return NO_ANSWER, "Попытки исчерпаны"
    # Год извлекаем по той же схеме Crossref, что и при загрузке статей.
    work = CrossrefWork.model_validate(result.work)
    actual = get_year(work)
    if actual != year:
        return YEAR_MISMATCH, f"В выгрузке {year}, в сервисе {actual}"
    return CONFIRMED, ""


def verify_rows(rows: pd.DataFrame, results: list[WorkResult]) -> pd.DataFrame:
    """Решения по публикациям: столбцы doi, decision, reason."""
    years = rows.drop_duplicates("doi").set_index("doi")["year"]
    records = [(r.doi, *decide(r, int(years[r.doi]))) for r in results]
    return pd.DataFrame(records, columns=["doi", "decision", "reason"])


def confirmed_rows(rows: pd.DataFrame, decisions: pd.DataFrame) -> pd.DataFrame:
    """Строки «публикация — сотрудник» подтверждённых публикаций."""
    return rows[
        rows.doi.isin(decisions.loc[decisions.decision == CONFIRMED, "doi"])
    ].reset_index(drop=True)


def review_rows(rows: pd.DataFrame, decisions: pd.DataFrame) -> pd.DataFrame:
    """Строки неподтверждённых публикаций — для ручной проверки."""
    review = decisions[decisions["decision"] != CONFIRMED]
    return review.merge(rows, on="doi", validate="one_to_many")


def distribute(rows: pd.DataFrame, bonus: Bonus) -> pd.DataFrame:
    """Распределение фонда (функции работы 5) и число публикаций."""
    totals = person_totals(rows, bonus.person_cap)
    share = best_share(totals.capped.to_numpy(), bonus.fund)
    return payments(totals, share, bonus.fund).join(
        rows.groupby("staff_id").doi.nunique().rename("publications"), on="staff_id"
    )
