# API Examples

Примеры использования API Sports Betting Monitor

## Базовый URL

```
http://localhost:8000/api
```

## Получение статистики

```bash
curl http://localhost:8000/api/stats
```

Ответ:
```json
{
  "total_bets": 15,
  "pending_bets": 5,
  "won_bets": 7,
  "lost_bets": 3,
  "active_opportunities": 12,
  "live_matches": 8
}
```

## Получение live матчей

```bash
curl http://localhost:8000/api/matches?status=live
```

Ответ:
```json
[
  {
    "id": 1,
    "external_id": "match_12345",
    "sport": "football",
    "league": "Premier League",
    "home_team": "Manchester United",
    "away_team": "Liverpool",
    "start_time": "2025-10-25T15:00:00",
    "status": "live"
  }
]
```

## Получение возможностей

### Все активные возможности

```bash
curl http://localhost:8000/api/opportunities?is_active=true
```

### Только начальные возможности

```bash
curl http://localhost:8000/api/opportunities?opportunity_type=initial_bet&is_active=true
```

### Только хедж-возможности

```bash
curl http://localhost:8000/api/opportunities?opportunity_type=hedge_opportunity&is_active=true
```

Ответ:
```json
[
  {
    "id": 1,
    "match_external_id": "match_12345",
    "opportunity_type": "hedge_opportunity",
    "market_type": "total_under",
    "market_value": 2.5,
    "current_odd": 2.15,
    "suggested_stake": 1200.5,
    "profit_potential": 450.25,
    "initial_bet_id": 5,
    "is_active": true,
    "created_at": "2025-10-25T15:30:00"
  }
]
```

## Размещение ставки

```bash
curl -X POST http://localhost:8000/api/bets \
  -H "Content-Type: application/json" \
  -d '{
    "match_external_id": "match_12345",
    "bet_type": "initial",
    "market_type": "total_over",
    "market_value": 2.5,
    "odd_value": 2.75,
    "stake": 1000,
    "notes": "Strong initial opportunity"
  }'
```

Ответ:
```json
{
  "id": 15,
  "match_external_id": "match_12345",
  "bet_type": "initial",
  "market_type": "total_over",
  "market_value": 2.5,
  "odd_value": 2.75,
  "stake": 1000,
  "potential_win": 2750,
  "status": "pending",
  "placed_at": "2025-10-25T15:45:00",
  "settled_at": null,
  "notes": "Strong initial opportunity"
}
```

## Получение списка ставок

### Все ставки

```bash
curl http://localhost:8000/api/bets
```

### Только активные

```bash
curl http://localhost:8000/api/bets?status=pending
```

### Только выигрышные

```bash
curl http://localhost:8000/api/bets?status=won
```

## Обновление статуса ставки

### Отметить как выигрышную

```bash
curl -X PATCH http://localhost:8000/api/bets/15 \
  -H "Content-Type: application/json" \
  -d '{
    "status": "won",
    "settled_at": "2025-10-25T17:00:00"
  }'
```

### Отметить как проигрышную

```bash
curl -X PATCH http://localhost:8000/api/bets/15 \
  -H "Content-Type: application/json" \
  -d '{
    "status": "lost",
    "settled_at": "2025-10-25T17:00:00"
  }'
```

## Ручной запуск сканирования

```bash
curl -X POST http://localhost:8000/api/opportunities/scan
```

Ответ:
```json
{
  "initial_opportunities": 5,
  "hedge_opportunities": 3,
  "message": "Scan completed"
}
```

## Получение коэффициентов

### Для конкретного матча

```bash
curl "http://localhost:8000/api/odds?match_external_id=match_12345&limit=20"
```

Ответ:
```json
[
  {
    "id": 123,
    "match_external_id": "match_12345",
    "market_type": "total_over",
    "market_value": 2.5,
    "odd_value": 2.75,
    "timestamp": "2025-10-25T15:45:00"
  },
  {
    "id": 124,
    "match_external_id": "match_12345",
    "market_type": "total_under",
    "market_value": 2.5,
    "odd_value": 1.52,
    "timestamp": "2025-10-25T15:45:00"
  }
]
```

## Python примеры

### Использование requests

```python
import requests

API_URL = "http://localhost:8000/api"

# Получить статистику
response = requests.get(f"{API_URL}/stats")
stats = response.json()
print(f"Active opportunities: {stats['active_opportunities']}")

# Разместить ставку
bet_data = {
    "match_external_id": "match_12345",
    "bet_type": "initial",
    "market_type": "total_over",
    "market_value": 2.5,
    "odd_value": 2.75,
    "stake": 1000,
    "notes": "Test bet"
}

response = requests.post(f"{API_URL}/bets", json=bet_data)
if response.ok:
    bet = response.json()
    print(f"Bet placed: ID {bet['id']}, potential win: {bet['potential_win']}")
```

### Мониторинг возможностей

```python
import requests
import time

API_URL = "http://localhost:8000/api"

def check_opportunities():
    response = requests.get(f"{API_URL}/opportunities?is_active=true")
    opportunities = response.json()

    hedge_opps = [o for o in opportunities if o['opportunity_type'] == 'hedge_opportunity']

    if hedge_opps:
        print(f"\n🚨 Found {len(hedge_opps)} hedge opportunities!")
        for opp in hedge_opps:
            print(f"  Match: {opp['match_external_id']}")
            print(f"  Market: {opp['market_type']} {opp['market_value']}")
            print(f"  Odd: {opp['current_odd']}")
            print(f"  Profit: {opp['profit_potential']}")
            print(f"  Suggested stake: {opp['suggested_stake']}")
            print()

# Проверяем каждые 10 секунд
while True:
    check_opportunities()
    time.sleep(10)
```

## JavaScript примеры

### Fetch API

```javascript
const API_URL = 'http://localhost:8000/api';

// Получить возможности
async function getOpportunities() {
  const response = await fetch(`${API_URL}/opportunities?is_active=true`);
  const opportunities = await response.json();
  return opportunities;
}

// Разместить ставку
async function placeBet(betData) {
  const response = await fetch(`${API_URL}/bets`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(betData)
  });

  if (response.ok) {
    const bet = await response.json();
    console.log('Bet placed:', bet);
    return bet;
  } else {
    throw new Error('Failed to place bet');
  }
}

// Использование
const betData = {
  match_external_id: "match_12345",
  bet_type: "hedge",
  market_type: "total_under",
  market_value: 2.5,
  odd_value: 2.2,
  stake: 1250,
  notes: "Hedge bet to lock profit"
};

placeBet(betData)
  .then(bet => console.log('Success!', bet))
  .catch(error => console.error('Error:', error));
```

## Интеграция с Telegram Bot

```python
import requests
import telebot

BOT_TOKEN = "YOUR_BOT_TOKEN"
CHAT_ID = "YOUR_CHAT_ID"
API_URL = "http://localhost:8000/api"

bot = telebot.TeleBot(BOT_TOKEN)

def notify_hedge_opportunity(opp):
    message = f"""
🚨 HEDGE OPPORTUNITY!

Match: {opp['match_external_id']}
Market: {opp['market_type']} {opp['market_value']}
Odd: {opp['current_odd']}
Suggested Stake: {opp['suggested_stake']}
Profit: +{opp['profit_potential']}
    """
    bot.send_message(CHAT_ID, message)

# Проверка каждые 30 секунд
while True:
    response = requests.get(f"{API_URL}/opportunities?opportunity_type=hedge_opportunity&is_active=true")
    opportunities = response.json()

    for opp in opportunities:
        notify_hedge_opportunity(opp)

    time.sleep(30)
```
