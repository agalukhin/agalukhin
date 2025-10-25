# Руководство по внедрению реального парсера fon.bet

## Стратегия внедрения

### Шаг 1: Исследование fon.bet

1. **Откройте сайт fon.bet в режиме разработчика** (F12)
2. Перейдите на вкладку **Network** → **XHR**
3. Обновите страницу с live-ставками
4. Найдите запросы к API которые возвращают:
   - Список live матчей
   - Коэффициенты
   - Информацию о событиях

### Пример структуры которую нужно найти:

```
Запрос: GET https://fon.bet/api/events/list
Ответ:
{
  "events": [
    {
      "id": "12345",
      "sport": "football",
      "league": "Premier League",
      "home": "Manchester United",
      "away": "Liverpool",
      "markets": {
        "total": {
          "2.5": {
            "over": 2.75,
            "under": 1.52
          }
        }
      }
    }
  ]
}
```

### Шаг 2: Обновите parser.py

Замените mock методы на реальные запросы:

```python
async def get_live_matches(self, sport: str = "football") -> List[Dict]:
    """Получить live матчи с fon.bet API"""
    try:
        # Пример URL (найдите реальный в Network DevTools)
        url = f"{self.BASE_URL}/api/events/list?sport={sport}&live=true"

        async with self.session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                return self._parse_matches(data)
            else:
                logger.error(f"Failed to fetch matches: {response.status}")
                return []

    except Exception as e:
        logger.error(f"Error fetching live matches: {e}")
        return []

def _parse_matches(self, api_data: dict) -> List[Dict]:
    """Парсинг данных матчей из API ответа"""
    matches = []

    # Адаптируйте под реальную структуру API
    for event in api_data.get('events', []):
        match = {
            "external_id": str(event['id']),
            "sport": event.get('sport', 'football'),
            "league": event.get('league', ''),
            "home_team": event.get('home', ''),
            "away_team": event.get('away', ''),
            "start_time": datetime.fromisoformat(event['start_time']),
            "status": "live" if event.get('is_live') else "scheduled",
        }
        matches.append(match)

    return matches
```

### Шаг 3: Парсинг коэффициентов

```python
async def get_match_odds(self, match_external_id: str) -> List[Dict]:
    """Получить коэффициенты для матча"""
    try:
        # Найдите endpoint для коэффициентов
        url = f"{self.BASE_URL}/api/events/{match_external_id}/odds"

        async with self.session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                return self._parse_odds(match_external_id, data)
            else:
                return []

    except Exception as e:
        logger.error(f"Error fetching odds: {e}")
        return []

def _parse_odds(self, match_id: str, api_data: dict) -> List[Dict]:
    """Парсинг коэффициентов"""
    odds = []

    # Адаптируйте под структуру API
    markets = api_data.get('markets', {})

    # Тоталы
    if 'total' in markets:
        for total_value, values in markets['total'].items():
            odds.append({
                "match_external_id": match_id,
                "market_type": "total_over",
                "market_value": float(total_value),
                "odd_value": float(values.get('over', 0)),
                "timestamp": datetime.utcnow()
            })
            odds.append({
                "match_external_id": match_id,
                "market_type": "total_under",
                "market_value": float(total_value),
                "odd_value": float(values.get('under', 0)),
                "timestamp": datetime.utcnow()
            })

    return odds
```

## Вариант с Selenium (если нет JSON API)

### Установка

```bash
pip install selenium webdriver-manager
```

### Реализация

```python
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

class SeleniumFonbetParser:
    def __init__(self):
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')  # Без GUI
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')

        self.driver = webdriver.Chrome(
            ChromeDriverManager().install(),
            options=options
        )

    def get_live_matches(self):
        self.driver.get('https://fon.bet/live/football')

        # Ждем загрузки матчей
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "match-item"))
        )

        matches = []
        match_elements = self.driver.find_elements(By.CLASS_NAME, "match-item")

        for elem in match_elements:
            try:
                match = {
                    "external_id": elem.get_attribute("data-id"),
                    "home_team": elem.find_element(By.CLASS_NAME, "home-team").text,
                    "away_team": elem.find_element(By.CLASS_NAME, "away-team").text,
                    # ... другие поля
                }
                matches.append(match)
            except:
                continue

        return matches

    def close(self):
        self.driver.quit()
```

## Использование прокси (если требуется)

```python
# В parser.py
import aiohttp_socks

async def __aenter__(self):
    connector = aiohttp_socks.ProxyConnector.from_url('socks5://user:pass@host:port')
    self.session = aiohttp.ClientSession(
        connector=connector,
        headers={'User-Agent': 'Mozilla/5.0...'}
    )
    return self
```

## Обработка rate limiting

```python
import asyncio
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, calls_per_minute=10):
        self.calls_per_minute = calls_per_minute
        self.calls = []

    async def wait_if_needed(self):
        now = datetime.now()
        # Удаляем старые вызовы
        self.calls = [c for c in self.calls if now - c < timedelta(minutes=1)]

        if len(self.calls) >= self.calls_per_minute:
            # Ждем до следующей минуты
            sleep_time = 60 - (now - self.calls[0]).seconds
            await asyncio.sleep(sleep_time)
            self.calls = []

        self.calls.append(now)

# В parser.py
self.rate_limiter = RateLimiter(calls_per_minute=20)

async def get_live_matches(self):
    await self.rate_limiter.wait_if_needed()
    # ... остальной код
```

## Логирование запросов

```python
import logging

# Настройка подробного логирования
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('parser.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# В методах парсера
logger.debug(f"Request URL: {url}")
logger.debug(f"Response status: {response.status}")
logger.debug(f"Response data: {data}")
```

## Тестирование парсера

```python
# test_parser.py
import asyncio
from parser import FonbetParser

async def test_parser():
    async with FonbetParser() as parser:
        # Тест получения матчей
        matches = await parser.get_live_matches()
        print(f"Found {len(matches)} matches")
        for match in matches:
            print(f"  - {match['home_team']} vs {match['away_team']}")

        # Тест получения коэффициентов
        if matches:
            odds = await parser.get_match_odds(matches[0]['external_id'])
            print(f"Found {len(odds)} odds for first match")
            for odd in odds[:5]:  # Первые 5
                print(f"  - {odd['market_type']} {odd['market_value']}: {odd['odd_value']}")

asyncio.run(test_parser())
```

## Следующие шаги

1. Исследуйте API fon.bet через DevTools
2. Обновите `parser.py` с реальными endpoints
3. Протестируйте парсер: `python test_parser.py`
4. Запустите полную систему: `python main.py`
5. Проверьте что данные сохраняются в БД
6. Откройте веб-интерфейс и проверьте отображение

## Важные замечания

⚠️ **Соблюдайте правила fon.bet**
- Не перегружайте сервер частыми запросами
- Используйте разумные интервалы парсинга (30-60 сек)
- Рассмотрите использование официального API

⚠️ **Безопасность**
- Не храните пароли в коде
- Используйте переменные окружения
- Будьте осторожны с логированием чувствительных данных
