"""Сведение выгрузки публикаций со справочником изданий."""

import logging
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
from pandera.typing import Series

logger = logging.getLogger("publications")

ISSN = r"[0-9]{7}[0-9X]"


def normalize_issn_column(issn: pd.Series) -> pd.Series:
    """Нормализует весь столбец ISSN одной цепочкой операций."""
    values = issn.astype("string").str.upper().str.replace(r"[^\w]|_", "", regex=True)
    return values.where(values.str.fullmatch(ISSN))


def read_registry(path: Path) -> pd.DataFrame:
    """Читает справочник изданий; ISSN читаются как строки."""
    registry = pd.read_csv(path, dtype={"issn_print": str, "issn_online": str})
    for column in ("issn_print", "issn_online"):
        registry[column] = normalize_issn_column(registry[column])
    logger.info("строк справочника: %d", len(registry))
    return registry


def issn_keys(registry: pd.DataFrame) -> pd.DataFrame:
    """Таблица «ISSN → издание»: по строке на каждый ISSN издания."""
    # Для поиска складываем печатные и электронные ISSN в один столбец.
    keys = (
        registry.melt(
            id_vars="journal_id",
            value_vars=["issn_print", "issn_online"],
            value_name="issn",
        )[["issn", "journal_id"]]
        .dropna()
        .drop_duplicates()
    )
    if keys.issn.duplicated().any():
        raise ValueError("ISSN принадлежит разным изданиям")
    return keys


def journal_levels(registry: pd.DataFrame) -> pd.DataFrame:
    """Таблица уровней: по одной строке на издание."""
    return registry.drop_duplicates("journal_id")[["journal_id", "level"]]


def merge_registry(
    publications: pd.DataFrame, registry: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Сводит публикации со справочником: сопоставленные и без пары."""
    joined = publications.merge(
        issn_keys(registry), on="issn", how="left", validate="m:1"
    )
    # После левого соединения пустой journal_id означает, что пары нет.
    found = joined.journal_id.notna()
    return joined[found].merge(
        journal_levels(registry), on="journal_id", validate="m:1"
    ), joined.loc[~found, publications.columns].copy()


def check_share(n_matched: int, total: int, limit: float) -> float:
    """Доля сопоставленных публикаций с проверкой порога."""
    if total <= 0:
        raise ValueError("пустая выгрузка")
    share = n_matched / total
    if share < limit:
        raise ValueError(f"доля {share:.4f} ниже порога {limit}")
    return share


class MatchedPublications(pa.DataFrameModel):
    """Требования к сведённой таблице публикаций."""

    doi: Series[str] = pa.Field(unique=True)
    issn: Series[str] = pa.Field(str_matches=rf"^{ISSN}$")
    journal_id: Series[str]
    level: Series[int] = pa.Field(ge=1, le=4)
    year: Series[int] = pa.Field(ge=1900, le=2100)
