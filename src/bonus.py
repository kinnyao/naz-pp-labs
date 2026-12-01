"""Предварительный расчёт премирования авторов-сотрудников кафедры."""

import duckdb
import pandas as pd

from src.criteria import Bonus, Criteria

ORCID = r"[0-9]{15}[0-9X]"


def normalize_orcid_column(orcid: pd.Series) -> pd.Series:
    """Приводит ORCID к 16 символам без дефисов и адреса сайта.

    Пример: "https://orcid.org/0000-0002-1694-233x" -> "000000021694233X".
    Недопустимое значение становится пропуском.
    """
    values = (
        orcid.astype("string")
        .str.strip()
        .str.lower()
        .str.replace(r"^https?://orcid\.org/", "", regex=True)
        .str.replace("-", "")
        .str.upper()
    )
    return values.where(values.str.fullmatch(ORCID))


def department_staff(staff: pd.DataFrame, department: str) -> pd.DataFrame:
    """Сотрудники кафедры с ORCID: по одной строке на ORCID.

    Столбцы результата: orcid (нормализованный), staff_id, full_name.
    Повтор ORCID среди сотрудников кафедры — ошибка (ValueError).
    """
    people = staff.loc[
        staff.department == department, ["orcid", "staff_id", "full_name"]
    ].copy()
    people["orcid"] = normalize_orcid_column(people.orcid)
    people = people.dropna(subset=["orcid"])
    if people.orcid.duplicated().any():
        raise ValueError("повтор ORCID")
    return people


def accepted_publications(
    matched: pd.DataFrame, criteria: Criteria, bonus: Bonus
) -> pd.DataFrame:
    """Засчитанные публикации с суммой премирования за публикацию.

    Публикация засчитывается, если год входит в отчётный период, а уровень
    издания не ниже порогового (правило функции decide из работы 3).
    Добавляется столбец pub_amount: сумма за публикацию по её уровню.
    """
    selected = matched[
        matched.year.between(criteria.year_from, criteria.year_to)
        & matched.level.le(criteria.max_level)
    ].copy()
    selected["pub_amount"] = selected.level.map({1: bonus.level_1, 2: bonus.level_2})
    if selected["pub_amount"].isna().any():
        raise ValueError("Для уровня издания не задана ставка")
    return selected


def bonus_table(
    matched: pd.DataFrame,
    authorships: pd.DataFrame,
    staff: pd.DataFrame,
    criteria: Criteria,
    bonus: Bonus,
) -> pd.DataFrame:
    """Строки «публикация — сотрудник кафедры — сумма».

    Столбцы результата: doi, year, level, n_authors, staff_id, full_name,
    amount. Строки упорядочены по full_name, затем по doi.
    """
    accepted = accepted_publications(matched, criteria, bonus)
    authors = authorships.assign(orcid=normalize_orcid_column(authorships.orcid))
    # Считаем всех соавторов, включая тех, у кого не указан ORCID.
    counts = authors.groupby("doi").size().rename("n_authors")
    rows = accepted.merge(counts, on="doi", validate="one_to_one")
    known_authors = authors.dropna(subset=["orcid"])
    rows = rows.merge(known_authors, on="doi", validate="one_to_many")
    people = department_staff(staff, bonus.department)
    rows = rows.merge(people, on="orcid", validate="many_to_one")

    # Целочисленное деление оставляет только полные рубли.
    rows["amount"] = rows["pub_amount"] // rows["n_authors"]
    return rows[
        ["doi", "year", "level", "n_authors", "staff_id", "full_name", "amount"]
    ].sort_values(["full_name", "doi"])


def summary_by_person(bonus_rows: pd.DataFrame) -> pd.DataFrame:
    """Итоги по сотрудникам: число публикаций и сумма."""
    relation = duckdb.sql("""
        SELECT full_name,
               count(*) AS publications,
               CAST(sum(amount) AS BIGINT) AS amount
        FROM bonus_rows
        GROUP BY full_name
        ORDER BY amount DESC, full_name
    """)
    if relation is None:  # запрос не вернул таблицу
        raise ValueError("пустой результат запроса")
    return relation.df()
