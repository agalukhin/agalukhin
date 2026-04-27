# Handoff: Pyaterochka Delivery Parser

Документ для рестарта работы в новой сессии Claude Code. Содержит план проекта, важные технические находки и готовый промт для вставки в новый чат.

---

## 1. Задача (одной фразой)

CLI-парсер на Python, который для списка адресов из YAML заходит на `5ka.ru`, выставляет каждый адрес как адрес доставки, кладёт в корзину тестовый товар (по PLU из `.env`) и снимает **стоимость доставки и время/слот доставки**, после чего пишет CSV+JSON.

## 2. Репо и ветка

- Репозиторий: **`agalukhin/parsing`** (https://github.com/agalukhin/parsing) — пользователь создал его сам.
- Рабочая ветка: **`claude/pyaterochka-delivery-parser-F6cAR`**.
- ⚠️ **Важно перед стартом сессии**: harness-прокси, через который Claude Code ходит в git (`http://local_proxy@127.0.0.1:.../git/<owner>/<repo>`), по умолчанию авторизован только на `agalukhin/agalukhin`. Попытка клонировать `agalukhin/parsing` возвращает 502 «repository not authorized». В новой сессии нужно либо:
  - заранее добавить `agalukhin/parsing` в список разрешённых репо в настройках проекта/harness'а,
  - либо запустить сессию уже с этим репо как primary working dir.

  Если этого не сделать — клон/пуш в новый репо не пройдёт. Запасной план — положить проект подпапкой в `agalukhin/agalukhin` и потом руками перенести.

## 3. Зафиксированные решения

| Аспект | Решение | Почему |
|---|---|---|
| Язык | Python 3.11+, asyncio | Совместимо с `pyaterochka_api` и Playwright Python |
| Драйвер сайта | **Playwright (Chromium, headless)** | У 5ka.ru есть warmup-заголовки `x-app-version`, `x-device-id`, `x-platform` и опциональная капча. Через чистый HTTP это нестабильно. Браузерный путь — то же, что использует библиотека `Open-Inflation/pyaterochka_api` |
| Геокодинг | Использовать `pyaterochka-api` (PyPI) — `Geolocation.suggest()` / `Geolocation.geocode()` | Уже сделано до нас, не дублируем |
| Корзина и доставка | **Реализуем сами через Playwright** | Библиотека `pyaterochka_api` НЕ покрывает корзину/доставку, только каталог + геолокацию |
| Форм-фактор | CLI с CSV/JSON выводом, **без backend и UI** | Решение пользователя |
| Вход | `addresses.yaml` (список адресов) + `.env` (PLU и настройки) | Решение пользователя |
| Параллельность | `asyncio.Semaphore`, по умолчанию 2 контекста | Чтобы не выглядеть как бот |

## 4. Технические находки из ресёрча (можно не переделывать)

- Хосты эндпоинтов 5ka.ru: `https://5d.5ka.ru/api` (каталог), `https://api.5ka.ru/api` (общие данные), `https://5ka.ru` (сайт).
- Библиотека `pyaterochka_api` есть в PyPI: `pip install pyaterochka-api`. Реализована как async, открывает реальный браузер и делает warmup для получения `x-device-id` / `x-platform` / `x-app-version` заголовков.
- Метод `delivery_panel_store()` библиотеки читает выбранный магазин из localStorage `DeliveryPanelStore` — НЕ устанавливает его. Установку адреса доставки и сценарий корзины придётся снимать самим (см. Шаг 0 ниже).
- Адресные suggest/geocode endpoint'ы доступны через тот же клиент. Из адресной строки можно получить `{lat, lon, sap_code}` ближайшего магазина.
- В каталоге используются параметры: `sap_code` (магазин) и `plu_id` (товар). PLU — это и есть «штрих-марка» товара, по которой его кладут в корзину.

## 5. Шаг 0 — обязательная разведка перед кодингом probe-логики

До написания основного `probe.py` нужно вручную (или скриптом `scripts/capture_har.py`) пройти сценарий в headed-Chromium и сохранить HAR. Из HAR извлекаем:
1. Точный URL+тело запроса установки адреса доставки.
2. URL+тело запроса добавления товара в корзину (PLU, store_id/sap_code, qty).
3. URL+формат ответа со стоимостью и слотом доставки (поля стоимости, ETA, бесплатного порога).
4. Набор обязательных заголовков и cookies.

Без этих констант невозможно выбрать между «прямой XHR» и «UI-сценарий» путями. Зафиксировать в `network.py` (matchers) и в `README.md` репо.

## 6. Структура проекта

```
parsing/                          # = agalukhin/parsing, корень репо
├── README.md                     # стиль повторяет sports-betting-monitor (русский, секции Архитектура/Установка/Запуск/Troubleshooting)
├── .gitignore                    # __pycache__, .env, out/, .venv, *.har
├── .env.example                  # PLU=, HEADLESS=true, CONCURRENCY=2, TIMEOUT_S=60
├── pyproject.toml                # playwright, pydantic, pyyaml, python-dotenv, pyaterochka-api, click, rich, pytest
├── addresses.example.yaml
├── src/pyaterochka_delivery/
│   ├── __init__.py
│   ├── cli.py                    # click: команды run, capture, validate
│   ├── config.py                 # pydantic-настройки + загрузка addresses.yaml
│   ├── models.py                 # pydantic: Address, ProbeResult, DeliveryQuote
│   ├── geocoder.py               # обёртка над pyaterochka_api.Geolocation
│   ├── browser.py                # Playwright async-context, persistent storage
│   ├── probe.py                  # ОСНОВНОЕ: для адреса — set address, add to cart, read delivery
│   ├── network.py                # перехват XHR через page.on("response"), фильтр по host/path
│   ├── exporter.py               # запись CSV и JSON
│   └── logging_setup.py          # rich-логи
├── scripts/
│   └── capture_har.py            # headed Chromium, дамп HAR — для разведки
└── tests/
    ├── test_config.py
    ├── test_exporter.py
    └── fixtures/sample_response.json
```

## 7. Последовательность реализации

1. `git clone http://local_proxy@127.0.0.1:<PORT>/git/agalukhin/parsing /home/user/agalukhin/parsing` (порт берётся из `git -C /home/user/agalukhin remote -v`), переключиться на ветку `claude/pyaterochka-delivery-parser-F6cAR`.
2. Скаффолд: `pyproject.toml`, `.gitignore`, `.env.example`, `addresses.example.yaml`, `README.md`.
3. `config.py`, `models.py`, `exporter.py` + юнит-тесты — это часть, не зависящая от сайта.
4. `geocoder.py` поверх `pyaterochka_api`, добавить CLI-команду `validate` (только проверка адресов, без браузера).
5. `scripts/capture_har.py` — headed запуск, сохранение HAR. **Здесь должна быть итерация с пользователем**: он проходит сценарий руками, скрипт сохраняет HAR, после этого нужно зафиксировать найденные эндпоинты.
6. `browser.py` + `probe.py`: сначала надёжный UI-сценарий как baseline (открыть сайт, найти панель адреса, ввести, выбрать suggestion, открыть карточку товара или корзину, прочитать DOM/перехваченный XHR), затем XHR-fast-path как ускорение.
7. `cli.py` (click) объединяет `run` / `capture` / `validate`.
8. Прогон на 3 адресах, спот-проверка значений руками на сайте, правка парсинга.
9. Коммит + `git push -u origin claude/pyaterochka-delivery-parser-F6cAR`.

## 8. Критерии готовности (verification)

- `pip install -e .` + `playwright install chromium` без ошибок.
- `pyaterochka-parser validate --addresses addresses.example.yaml` для 3 разных городов возвращает координаты.
- `pyaterochka-parser capture --address "..."` создаёт HAR, в нём виден запрос с расчётом доставки.
- `pyaterochka-parser run --addresses addresses.example.yaml --plu <реальный PLU>` выдаёт `out/results.csv` + `.json` со заполненными `delivery_cost_rub` и `delivery_eta_*` для строк со `status=ok`. Спот-проверка против ручного захода на сайт.
- Адрес без зоны доставки → строка со `status=no_delivery_zone`, не падение.
- `pytest` зелёный.

## 9. CLI-интерфейс

```
pyaterochka-parser run \
  --addresses addresses.yaml \
  --plu 12345 \
  --out out/results \
  --format both          # csv | json | both
  --concurrency 2 \
  --headless

pyaterochka-parser capture --address "Москва, Ленина 1" --out out/session.har
pyaterochka-parser validate --addresses addresses.yaml
```

## 10. Формат данных

`addresses.yaml`:
```yaml
- label: home
  address: "Москва, Ленинский проспект, 1"
- label: office
  address: "Санкт-Петербург, Невский проспект, 28"
```

`results.csv` колонки: `label, address, normalized_address, lat, lon, sap_code, delivery_cost_rub, delivery_eta_min, delivery_eta_max, slot_label, status, error, captured_at`.

`results.json` — список объектов `ProbeResult` (все поля + сырой ответ доставки в `raw`).

## 11. Полезные ссылки

- Библиотека: https://github.com/Open-Inflation/pyaterochka_api
- PyPI: https://pypi.org/project/pyaterochka-api/
- Сайт: https://5ka.ru/

---

## 12. Готовый промт для новой сессии

Скопируй текст ниже целиком в первое сообщение новой сессии Claude Code (после того, как удостоверишься, что harness авторизован на `agalukhin/parsing`).

````
Продолжаем работу над проектом Pyaterochka Delivery Parser. Полный контекст лежит в /home/user/agalukhin/HANDOFF_pyaterochka_parser.md — прочитай его перед началом, там зафиксированы все решения и план.

Кратко:
- Цель: CLI на Python, который для списка адресов из YAML снимает с 5ka.ru стоимость и время доставки. Для этого по каждому адресу: выставить адрес доставки → добавить тестовый товар (PLU из .env) в корзину → прочитать данные о доставке. Вывод — CSV + JSON. Без backend и без UI.
- Репо: https://github.com/agalukhin/parsing, ветка claude/pyaterochka-delivery-parser-F6cAR.
- Стек: Python 3.11+, asyncio, Playwright (Chromium headless), pyaterochka-api (только геокодинг), click, pydantic, pyyaml, rich.
- Структура и порядок реализации описаны в HANDOFF, шаги 1–9.

Что сделать прямо сейчас:
1. Проверь, что harness-прокси пускает git на agalukhin/parsing: `git ls-remote http://local_proxy@127.0.0.1:<PORT>/git/agalukhin/parsing` (порт возьми из `git -C /home/user/agalukhin remote -v`). Если 502 «repository not authorized» — остановись и скажи мне, без авторизации новый репо недоступен.
2. Если ОК — клонируй репо в /home/user/agalukhin/parsing, создай и переключись на ветку claude/pyaterochka-delivery-parser-F6cAR.
3. Сделай скаффолд по структуре из HANDOFF (раздел «Структура проекта»): pyproject.toml, .gitignore, .env.example, addresses.example.yaml, README.md, пустые модули в src/pyaterochka_delivery/, тесты, scripts/capture_har.py.
4. Реализуй config.py, models.py, exporter.py + юнит-тесты (test_config, test_exporter). Прогони pytest, должно быть зелёным.
5. Реализуй geocoder.py поверх pyaterochka-api и команду validate в cli.py. Прогони `pyaterochka-parser validate --addresses addresses.example.yaml` хотя бы на 2 адресах, покажи мне результат.
6. Дальше остановись и спроси меня — я пройду capture_har.py руками, после этого мы зафиксируем точные эндпоинты установки адреса/добавления в корзину/чтения доставки и продолжим с probe.py.

Не пиши лишних абстракций «на будущее», не добавляй ненужный error-handling. Используй TodoWrite для отслеживания шагов 3–6.
````

---

## 13. Если harness так и не разрешит agalukhin/parsing

Запасной путь: положить проект подпапкой `pyaterochka-delivery-parser/` в `agalukhin/agalukhin` (рядом с `sports-betting-monitor/`). В этом случае структура из раздела 6 переезжает с уровня корня репо в подпапку, всё остальное не меняется. После завершения пользователь руками копирует подпапку в свой `agalukhin/parsing` и пушит.
