# 📊 Sports Betting Monitor

Система мониторинга ставок на спорт с автоматическим поиском возможностей для хеджирования на платформе fon.bet.

## ⚠️ ВАЖНЫЕ ПРЕДУПРЕЖДЕНИЯ

**ВНИМАНИЕ!** Этот проект создан исключительно в образовательных целях.

1. **Автоматический парсинг и размещение ставок могут нарушать правила fon.bet**
2. **Букмекерские конторы блокируют аккаунты за использование автоматизации**
3. **Используйте этот код только с разрешения платформы или для обучения**
4. **Рекомендуется использовать официальный API если он доступен**

Автор не несет ответственности за блокировку аккаунтов или другие последствия использования этого кода.

## 🎯 Возможности

- **Автоматический парсинг** коэффициентов каждые 30 секунд
- **Мониторинг возможностей** для начальных ставок (коэфф ≥ 2.5)
- **Поиск хедж-возможностей** для блокировки прибыли (коэфф ≥ 2.0)
- **Отслеживание ставок** с историей и статистикой
- **Веб-интерфейс** для удобного управления
- **Расчет оптимальных** сумм хеджирования и гарантированной прибыли

## 🏗️ Архитектура

```
sports-betting-monitor/
├── backend/                 # Python backend
│   ├── models.py           # Database models (SQLAlchemy)
│   ├── parser.py           # fon.bet parser
│   ├── monitor.py          # Opportunity detection logic
│   ├── api.py              # FastAPI REST API
│   ├── scheduler.py        # Automated parsing scheduler
│   ├── main.py             # Application entry point
│   ├── requirements.txt    # Python dependencies
│   └── .env.example        # Environment variables template
├── frontend/               # Web interface
│   ├── index.html          # Main page
│   ├── styles.css          # Styles
│   └── app.js              # JavaScript logic
└── README.md               # This file
```

## 📋 Требования

- Python 3.9+
- pip
- Современный веб-браузер

## 🚀 Установка

### 1. Клонируйте репозиторий

```bash
cd sports-betting-monitor
```

### 2. Установите Python зависимости

```bash
cd backend
pip install -r requirements.txt
```

### 3. Настройте переменные окружения

```bash
cp .env.example .env
```

Отредактируйте `.env` файл:

```env
# Database
DATABASE_URL=sqlite:///./betting_monitor.db

# Parsing settings
PARSE_INTERVAL_SECONDS=30
MIN_INITIAL_ODD=2.5
MIN_HEDGE_ODD=2.0

# API settings
API_HOST=0.0.0.0
API_PORT=8000
```

### 4. Инициализируйте базу данных

```bash
python -c "from models import init_db; init_db()"
```

## 🎮 Запуск

### Запуск полного приложения (API + Scheduler)

```bash
cd backend
python main.py
```

Это запустит:
- **API сервер** на `http://localhost:8000`
- **Автоматический парсинг** каждые 30 секунд
- **Мониторинг возможностей** в реальном времени

### Только API сервер

```bash
cd backend
python api.py
```

### Только Scheduler (парсинг)

```bash
cd backend
python scheduler.py
```

### Открыть веб-интерфейс

Откройте в браузере:
```
file:///path/to/sports-betting-monitor/frontend/index.html
```

Или используйте простой HTTP сервер:

```bash
cd frontend
python -m http.server 3000
```

Затем откройте `http://localhost:3000`

## 📖 Использование

### 1. Мониторинг возможностей

- Откройте вкладку **"Opportunities"**
- Система автоматически находит:
  - **Initial Opportunities**: Ставки с высоким коэффициентом (≥2.5)
  - **Hedge Opportunities**: Возможности застраховать существующие ставки

### 2. Размещение начальной ставки

1. Найдите подходящую возможность в разделе "Initial Opportunities"
2. Нажмите **"Place Initial Bet"**
3. Укажите сумму ставки
4. Подтвердите размещение
5. **ВАЖНО**: Фактически разместите ставку на fon.bet вручную
6. Система начнет мониторить противоположный исход

### 3. Размещение хедж-ставки

1. Когда появится возможность в "Hedge Opportunities"
2. Система покажет:
   - Рекомендуемую сумму ставки
   - Гарантированную прибыль
3. Нажмите **"Place Hedge Bet"**
4. **ВАЖНО**: Фактически разместите ставку на fon.bet вручную

### 4. Управление ставками

- Вкладка **"My Bets"** показывает все ставки
- Фильтры: All / Pending / Won / Lost
- Отметьте результаты ставок: **Won** или **Lost**

### 5. Просмотр live матчей

- Вкладка **"Live Matches"** показывает все текущие матчи
- Автоматическое обновление каждые 30 секунд

## 🔧 API Endpoints

### Matches
- `GET /api/matches` - Список всех матчей
- `GET /api/matches/{id}` - Конкретный матч
- `GET /api/matches?status=live` - Только live матчи

### Odds
- `GET /api/odds` - Все коэффициенты
- `GET /api/odds?match_external_id=X` - Коэффициенты для матча

### Bets
- `GET /api/bets` - Список всех ставок
- `POST /api/bets` - Создать ставку
- `PATCH /api/bets/{id}` - Обновить ставку

### Opportunities
- `GET /api/opportunities` - Список возможностей
- `POST /api/opportunities/scan` - Запустить сканирование вручную

### Stats
- `GET /api/stats` - Общая статистика

## 🔍 Как работает хеджирование

### Пример:

1. **Начальная ставка**:
   - Рынок: Total Over 2.5
   - Коэффициент: 2.75
   - Ставка: 1000 руб
   - Потенциальный выигрыш: 2750 руб

2. **Хедж-ставка** (когда коэфф на Under вырос до 2.2):
   - Рынок: Total Under 2.5
   - Коэффициент: 2.2
   - Рекомендуемая ставка: 1250 руб
   - Потенциальный выигрыш: 2750 руб

3. **Результат**:
   - Если Over: Выигрыш 2750 - Проигрыш 1250 = **+500 руб**
   - Если Under: Выигрыш 2750 - Проигрыш 1000 = **+500 руб**
   - **Гарантированная прибыль: 500 руб вне зависимости от исхода!**

## 🛠️ Доработка парсера

Текущий парсер использует **mock данные**. Для реальной работы нужно:

### Вариант 1: Официальный API (рекомендуется)

Если fon.bet предоставляет API:
```python
# В parser.py
async def get_live_matches(self):
    response = await self.session.get(
        'https://api.fon.bet/live/matches',
        headers={'Authorization': f'Bearer {token}'}
    )
    return await response.json()
```

### Вариант 2: Реверс-инжиниринг JSON API

1. Откройте fon.bet в браузере
2. Откройте DevTools → Network
3. Найдите XHR запросы с данными о матчах
4. Используйте эти endpoints в парсере

```python
async def get_live_matches(self):
    # Пример (URL нужно найти самостоятельно)
    url = "https://fon.bet/api/v2/live/football"
    response = await self.session.get(url)
    data = await response.json()
    # Парсинг структуры данных
    return self._parse_matches(data)
```

### Вариант 3: Selenium (медленнее, но надежнее)

```python
from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get('https://fon.bet/live')
# Парсинг элементов страницы
matches = driver.find_elements(By.CLASS_NAME, 'match-card')
```

## 📊 База данных

SQLite база содержит таблицы:

- **matches**: Информация о матчах
- **odds**: История коэффициентов
- **bets**: Размещенные ставки
- **opportunities**: Найденные возможности

Файл: `backend/betting_monitor.db`

## 🐛 Troubleshooting

### API не запускается

```bash
# Проверьте установлены ли зависимости
pip install -r requirements.txt

# Проверьте порт
lsof -i :8000
```

### Frontend не подключается к API

1. Проверьте что API запущен на `localhost:8000`
2. Откройте браузер Console (F12) для ошибок
3. Проверьте CORS настройки в `api.py`

### Парсер не работает

Текущий парсер использует mock данные. Реализуйте реальный парсинг согласно разделу "Доработка парсера".

## 📝 TODO / Улучшения

- [ ] Реализовать реальный парсер fon.bet
- [ ] Добавить уведомления (email/telegram) о новых возможностях
- [ ] Улучшить расчет оптимальных ставок (учет комиссии)
- [ ] Добавить графики и аналитику прибыльности
- [ ] Экспорт истории ставок в Excel
- [ ] Мобильная версия интерфейса
- [ ] Поддержка нескольких букмекеров
- [ ] Автоматическое размещение ставок через API (если доступен)

## 🤝 Вклад в проект

1. Fork проекта
2. Создайте feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit изменения (`git commit -m 'Add AmazingFeature'`)
4. Push в branch (`git push origin feature/AmazingFeature`)
5. Откройте Pull Request

## 📄 Лицензия

Этот проект создан исключительно для образовательных целей.

**НЕ ИСПОЛЬЗУЙТЕ** для нарушения правил букмекерских контор или законов вашей страны.

## ⚖️ Disclaimer

- Автор не несет ответственности за использование этого кода
- Автоматизация ставок может привести к блокировке аккаунта
- Всегда соблюдайте правила букмекерской конторы
- Ставки могут привести к финансовым потерям
- Проект предоставляется "как есть" без гарантий

## 📞 Контакты

Для вопросов и предложений создавайте Issues в репозитории.

---

**Играйте ответственно!** 🎲
