"""Модель данных системы проверки публикаций."""

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


from src.normalize import normalize_doi


class Quartile(Enum):
    """Квартиль издания."""

    Q1 = 1
    Q2 = 2
    Q3 = 3
    Q4 = 4


class Decision(Enum):
    """Решение по публикации."""

    ACCEPTED = "засчитана"
    REJECTED = "не засчитана"
    MANUAL = "направлена на ручную проверку"


@dataclass
class Journal:
    """Издание из справочника ЕГПНИ."""

    title: str
    issn_print: str | None
    issn_online: str | None
    level: int | None  # None — уровень не указан
    quartiles: dict[str, Quartile] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.level is not None and not 1 <= self.level <= 4:
            raise ValueError(f"недопустимый уровень: {self.level}")


@dataclass
class Publication:
    """Публикация из выгрузки или внешнего источника."""

    title: str
    year: int | None = None
    doi: str | None = None
    journal_title: str | None = None
    # У каждой статьи свой список авторов, даже если он пока пуст.
    authors: list[str] = field(default_factory=list)
    issns: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Python вызывает __post_init__ сразу после создания объекта.
        if not self.title.strip():
            raise ValueError("пустое название")
        if self.year is not None and not 1900 <= self.year <= 2100:
            raise ValueError("недопустимый год")


@dataclass(frozen=True)
class CheckResult:
    """Результат проверки публикации."""

    doi: str | None
    decision: Decision
    reason: str  # обоснование решения
    registry_version: str  # версия справочника изданий
    checked_on: date  # дата проверки
    confidence: float  # степень достоверности: от 0 до 1

    def __post_init__(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"недопустимая степень: {self.confidence}")


def same_publication(first: Publication, second: Publication) -> bool:
    # Без двух корректных DOI совпадение автоматически не подтверждаем.
    first_doi = normalize_doi(first.doi)
    second_doi = normalize_doi(second.doi)
    return first_doi is not None and first_doi == second_doi
