"""Запуск проверки публикаций кафедры."""

import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.criteria import load_criteria, load_matching
from src.pipeline import Paths, run_check
from src.reporting import save_report


def main() -> None:
    Path("data/output").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        filename="data/output/check.log",
        encoding="utf-8",
    )
    criteria = load_criteria(Path("config/criteria.toml"))
    paths = Paths(
        publications=Path("data/raw/crossref_sample.json"),
        registry=Path("data/reference/registry.csv"),
    )
    today = datetime.now(ZoneInfo("Europe/Moscow")).date()
    matching = load_matching(Path("config/criteria.toml"))
    report = run_check(paths, criteria, today, matching)
    save_report(report, Path("data/output"))
    print(report.memo)


if __name__ == "__main__":
    main()
