"""Распределение фонда премирования с учётом ограничений."""

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

SCALE = 10_000  # доля записывается в десятитысячных: 0,8137 -> 8137


def person_totals(rows: pd.DataFrame, cap: int) -> pd.DataFrame:
    """Начислено каждому сотруднику и начисленное с учётом предела."""
    totals = rows.groupby(["staff_id", "full_name"], as_index=False).agg(
        accrued=("amount", "sum")
    )
    totals["capped"] = totals["accrued"].clip(upper=cap)
    return totals.sort_values("full_name").reset_index(drop=True)


def best_share(capped: np.ndarray, fund: int) -> float:
    """Наибольшая доля t: каждому не меньше t от начисленного.

    Переменные: выплаты y_1 ... y_n и доля t (последняя переменная).
    """
    if len(capped) == 0:
        return 1.0
    n = len(capped)
    # Для каждого человека: выплата >= начисление после предела * общая доля.
    constraints = np.column_stack((-np.eye(n), capped))
    # Сумма всех выплат ограничена фондом кафедры.
    budget = np.r_[np.ones(n), 0]
    result = milp(
        c=np.r_[np.zeros(n), -1],
        bounds=Bounds(np.zeros(n + 1), np.r_[capped, 1]),
        constraints=LinearConstraint(
            np.vstack((constraints, budget)), -np.inf, np.r_[np.zeros(n), fund]
        ),
    )
    if not result.success:
        raise ValueError(result.message)
    return float(result.x[-1])


def payments(totals: pd.DataFrame, share: float, fund: int) -> pd.DataFrame:
    """Выплаты: доля в десятитысячных, дробная часть рубля отбрасывается."""
    units = int(np.floor(share * SCALE + 1e-9))
    paid = totals.assign(share=units / SCALE, paid=totals.capped * units // SCALE)
    if paid.paid.sum() > fund:
        raise ValueError("превышен фонд")
    return paid
