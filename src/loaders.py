"""Чтение выгрузок и входной контроль данных."""

import csv
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class CrossrefWork(BaseModel):
    # В JSON ключ называется DOI, в коде обращаемся к нему как к doi.
    doi: str = Field(alias="DOI")
    title: list[str] = Field(min_length=1)
    issn: list[str] = Field(default_factory=list, alias="ISSN")
    journal: list[str] = Field(default_factory=list, alias="container-title")


def load_items(path: Path) -> list[dict[str, Any]]:
    """Читает файл ответа Crossref и возвращает список записей."""
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    items: list[dict[str, Any]] = data["message"]["items"]
    return items


def check_records(
    records: list[dict[str, Any]],
) -> tuple[list[CrossrefWork], list[tuple[Any, str]]]:
    """Делит записи на принятые и отклонённые."""
    accepted: list[CrossrefWork] = []
    rejected: list[tuple[Any, str]] = []
    for raw in records:
        try:
            # Если запись соответствует схеме, добавляем её в список принятых.
            work = CrossrefWork.model_validate(raw)
            accepted.append(work)
        except ValidationError as error:
            # Запоминаем первую ошибку этой записи и продолжаем проверять остальные.
            first = error.errors()[0]
            field_name = ".".join(str(p) for p in first["loc"])
            rejected.append((raw.get("DOI"), f"{field_name}: {first['msg']}"))
    return accepted, rejected


def save_rejected(rejected: list[tuple[Any, str]], path: Path) -> None:
    """Записывает перечень отклонённых записей в файл CSV.

    Первая строка файла — заголовок doi,reason; далее по строке
    на каждую отклонённую запись.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["doi", "reason"])
        for doi, reason in rejected:
            writer.writerow([doi, reason])
