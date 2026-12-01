"""Единая запись номеров статей и журналов."""

import re


def normalize_doi(value: str | None) -> str | None:
    if not value:
        return None

    doi = value.strip().lower()
    # В выгрузке DOI бывает ссылкой или строкой с подписью «doi:».
    prefixes = (
        "https://doi.org/",
        "http://doi.org/",
        "https://dx.doi.org/",
        "http://dx.doi.org/",
        "doi:",
    )
    for prefix in prefixes:
        if doi.startswith(prefix):
            doi = doi[len(prefix) :].strip()
            break

    # После «10.» ожидаем 4–9 цифр, затем косую черту и непустую часть без пробелов.
    if re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
        return doi
    return None


def normalize_issn(value: str | None) -> str | None:
    if not value:
        return None

    number = ""
    for symbol in value.upper():
        if symbol.isalnum():
            number += symbol

    # Первые семь знаков — цифры. Последним также может быть X.
    if re.fullmatch(r"[0-9]{7}[0-9X]", number):
        return number
    return None
