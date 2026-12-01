"""Сопоставление авторов без ORCID со справочником сотрудников."""

import re

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from src.criteria import Matching
from src.matching import AUTO, REVIEW, assign

# транслитерация, использованная в выгрузке публикаций
ONE_LETTER = dict(zip("абвгдезийклмнопрстуфыэ", "abvgdeziyklmnoprstufye"))
TRANSLIT = str.maketrans(
    ONE_LETTER
    | {"ё": "e", "ж": "zh", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh"}
    | {"щ": "shch", "ъ": "", "ь": "", "ю": "yu", "я": "ya"}
)


def translit(text: str) -> str:
    """Записывает русский текст латиницей."""
    return text.lower().translate(TRANSLIT)


def author_key(author: str) -> str:
    """Запись автора «Фамилия И. О.» -> «фамилия ио»."""
    parts = re.findall(r"[^\W_]+", author.lower().replace("ё", "е"))
    if not parts:
        return ""
    surname, *initials = parts
    return f"{surname} {''.join(initials)}"


def staff_keys(full_name: str) -> tuple[str, str]:
    """ФИО сотрудника -> запись кириллицей и латиницей."""
    surname, name, patronymic = full_name.lower().replace("ё", "е").split()
    cyrillic = f"{surname} {name[0]}{patronymic[0]}"
    initials = translit(name)[0] + translit(patronymic)[0]
    return cyrillic, f"{translit(surname)} {initials}"


def name_scores(authors: list[str], staff: pd.DataFrame) -> np.ndarray:
    """Сходство каждого автора с каждым сотрудником, %."""
    keys = [staff_keys(name) for name in staff["full_name"]]
    query = [author_key(name) for name in authors]
    # Сравниваем и русское, и латинское написание одной фамилии.
    cyrillic = process.cdist(query, [key[0] for key in keys], scorer=fuzz.ratio)
    latin = process.cdist(query, [key[1] for key in keys], scorer=fuzz.ratio)
    return np.maximum(cyrillic, latin)


def match_authors(
    candidates: pd.DataFrame,
    found: pd.DataFrame,
    staff: pd.DataFrame,
    rules: Matching,
) -> pd.DataFrame:
    """Авторы без ORCID -> сотрудники кафедры внутри каждой публикации.

    candidates — авторы без ORCID (doi, author); found — сотрудники,
    уже найденные по ORCID (doi, staff_id): им пара не назначается.
    """
    records = []
    occupied = found.groupby("doi").staff_id.agg(set).to_dict()
    for doi, group in candidates.groupby("doi"):
        people = staff[~staff.staff_id.isin(occupied.get(doi, set()))]
        if people.empty:
            continue
        names = group.author.tolist()
        scores = name_scores(names, people)
        for i, j in assign(scores):
            score = scores[i, j]
            if score >= rules.author_review:
                person = people.iloc[j]
                status = AUTO if score >= rules.author_accept else REVIEW
                records.append(
                    (doi, names[i], person.staff_id, person.full_name, score, status)
                )
    return pd.DataFrame(
        records, columns=["doi", "author", "staff_id", "full_name", "score", "status"]
    )


def name_rows(
    accepted: pd.DataFrame, authorships: pd.DataFrame, names: pd.DataFrame
) -> pd.DataFrame:
    """Строки «публикация — сотрудник — сумма» для найденных по ФИО."""
    rows = names.merge(accepted, on="doi", validate="m:1").join(
        authorships.groupby("doi").size().rename("n_authors"), on="doi"
    )
    rows["amount"] = rows.pub_amount // rows.n_authors
    return rows[
        ["doi", "year", "level", "n_authors", "staff_id", "full_name", "amount"]
    ]
