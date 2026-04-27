# DataLens SQL extractor

Простой Python-скрипт: по ссылке на чарт в Yandex Cloud DataLens возвращает SQL-запрос, который выполняется под капотом.

Поддерживает:
- **QL / SQL-чарты** — SQL читается прямо из конфига чарта (US, United Storage).
- **Wizard / чарты на датасете** — SQL извлекается из отладочного трейса `/api/run`.

Публичные короткие ссылки `https://datalens.yandex/<id>` не поддерживаются: SQL там скрыт по дизайну.

## Установка

```bash
pip install -r requirements.txt
```

## Запуск

```bash
export DATALENS_TOKEN="t1.9eu..."          # IAM-токен (Bearer) или OAuth (AQAA.../y0_...)
# опционально:
export DATALENS_FOLDER_ID="b1g..."
export DATALENS_HOST="https://datalens.yandex.cloud"

python extract_sql.py "https://datalens.yandex.cloud/wizard/abcd1234efgh"
```

Получить IAM-токен: <https://yandex.cloud/ru/docs/iam/operations/iam-token/create>.

### Флаги

- `--host URL` — другой инстанс DataLens (по умолчанию `https://datalens.yandex.cloud`).
- `--folder-id ID` — значение заголовка `x-folder-id`.
- `--raw` — напечатать сырой JSON ответа API (для отладки, если SQL не нашёлся).

### Коды возврата

| Код | Значение |
|-----|----------|
| 0   | Успех    |
| 1   | Не удалось распарсить URL |
| 2   | Ошибка API / аутентификации |
| 3   | SQL не найден в ответе (попробуйте `--raw`) |

## Поддерживаемые форматы URL

- `https://datalens.yandex.cloud/wizard/{entryId}`
- `https://datalens.yandex.cloud/ql/{entryId}`
- `https://datalens.yandex.cloud/preview/{entryId}`
- `https://datalens.yandex.cloud/editor/{entryId}`
- `https://datalens.yandex.cloud/navigation/{workbookId}/chart/{entryId}`
