# Прикладное программирование

| Работа | Реализация | Результат |
|---|---|---|
| 1. Постановка задачи | [Требования и примеры](docs/task.md) | Правила проверки публикаций |
| 2. Модель данных | [Загрузка и проверка записей](https://github.com/kinnyao/naz-pp-labs/blob/a9f1df931303274c8391b308049379dc90da2cd8/main.py) | [Отклонённые записи](https://github.com/kinnyao/naz-pp-labs/blob/a9f1df931303274c8391b308049379dc90da2cd8/data/output/rejected.csv) |
| 3. Правила и тесты | [Правила проверки](https://github.com/kinnyao/naz-pp-labs/blob/lab-3/src/rules.py) | [Протокол](https://github.com/kinnyao/naz-pp-labs/blob/lab-3/data/output/protocol.csv) |
| 4. Соединение таблиц | [Расчёт начислений](https://github.com/kinnyao/naz-pp-labs/blob/lab-4/prepare.py) | [Предварительная ведомость](https://github.com/kinnyao/naz-pp-labs/blob/lab-4/data/output/bonus_draft.csv) |
| 5. Сопоставление и распределение фонда | [Программа](allocate.py) | [Ведомость выплат](data/output/bonus_final.csv) |
| 6. Сверка публикаций и служебная записка | [Программа](report.py) | [Подтверждённые выплаты](data/output/bonus_verified.csv) · [Служебная записка](data/output/memo.docx) |

## Запуск сверки

В первом терминале запустить учебный сервис:

```powershell
uv run python -m sandbox.mock_server
```

Во втором терминале выполнить:

```powershell
uv run python report.py verify
uv run python report.py memo --date 2026-11-20
uv run python report.py history
```
