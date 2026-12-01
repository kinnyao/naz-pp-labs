"""Тесты распределения фонда премирования (заготовка)."""

import numpy as np
import pandas as pd
import pytest

from src.fund import best_share, payments, person_totals


def test_best_share_fund_short() -> None:
    share = best_share(np.array([50000, 50000]), fund=60000)
    assert share == pytest.approx(0.6)


def test_cap() -> None:
    rows = pd.DataFrame(
        {
            "staff_id": ["1", "1", "2"],
            "full_name": ["А", "А", "Б"],
            "amount": [60000, 52500, 30000],
        }
    )
    totals = person_totals(rows, 100000)
    assert totals.accrued.tolist() == [112500, 30000]
    assert totals.capped.tolist() == [100000, 30000]


def test_sufficient_fund() -> None:
    assert best_share(np.array([20000, 30000]), 60000) == pytest.approx(1)


def test_round_down() -> None:
    paid = payments(pd.DataFrame({"capped": [33333, 50000]}), 0.33333, 60000)
    assert paid.share.tolist() == [0.3333, 0.3333]
    assert paid.paid.tolist() == [11109, 16665]
