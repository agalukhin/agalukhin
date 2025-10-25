"""
Parser for fon.bet odds
ВНИМАНИЕ: Этот парсер предназначен только для образовательных целей.
Использование автоматического парсинга может нарушать правила fon.bet.
"""
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FonbetParser:
    """Parser for fon.bet live odds"""

    BASE_URL = "https://fon.bet"

    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()

    async def get_live_matches(self, sport: str = "football") -> List[Dict]:
        """
        Получить список live матчей

        ПРИМЕЧАНИЕ: Это упрощенная версия. В реальности нужно:
        1. Использовать официальный API если доступен
        2. Или реверс-инжинирить JSON API который использует сайт
        3. Или использовать Selenium для динамического контента
        """
        try:
            # Фиктивные данные для демонстрации структуры
            # В реальности здесь должен быть запрос к API или парсинг страницы
            logger.warning("Using mock data. Implement real parsing based on fon.bet structure")

            # Пример структуры данных которую нужно получить
            matches = [
                {
                    "external_id": "match_12345",
                    "sport": "football",
                    "league": "Premier League",
                    "home_team": "Manchester United",
                    "away_team": "Liverpool",
                    "start_time": datetime.utcnow(),
                    "status": "live",
                    "score": "1-1",
                    "minute": 45,
                }
            ]

            return matches

        except Exception as e:
            logger.error(f"Error fetching live matches: {e}")
            return []

    async def get_match_odds(self, match_external_id: str) -> List[Dict]:
        """
        Получить коэффициенты для конкретного матча

        Возвращает список коэффициентов для разных рынков:
        - total_over/total_under (тотал больше/меньше)
        - handicap
        - result (1X2)
        и т.д.
        """
        try:
            # Фиктивные данные для демонстрации
            logger.warning(f"Using mock odds for match {match_external_id}")

            odds = [
                {
                    "match_external_id": match_external_id,
                    "market_type": "total_over",
                    "market_value": 2.5,
                    "odd_value": 2.75,
                    "timestamp": datetime.utcnow()
                },
                {
                    "match_external_id": match_external_id,
                    "market_type": "total_under",
                    "market_value": 2.5,
                    "odd_value": 1.52,
                    "timestamp": datetime.utcnow()
                },
                {
                    "match_external_id": match_external_id,
                    "market_type": "total_over",
                    "market_value": 3.5,
                    "odd_value": 4.20,
                    "timestamp": datetime.utcnow()
                },
                {
                    "match_external_id": match_external_id,
                    "market_type": "total_under",
                    "market_value": 3.5,
                    "odd_value": 1.25,
                    "timestamp": datetime.utcnow()
                },
            ]

            return odds

        except Exception as e:
            logger.error(f"Error fetching odds for match {match_external_id}: {e}")
            return []

    async def parse_all_live_odds(self) -> Dict[str, List[Dict]]:
        """
        Парсинг всех live коэффициентов
        """
        result = {
            "matches": [],
            "odds": []
        }

        try:
            # Получаем все live матчи
            matches = await self.get_live_matches()
            result["matches"] = matches

            # Для каждого матча получаем коэффициенты
            for match in matches:
                odds = await self.get_match_odds(match["external_id"])
                result["odds"].extend(odds)

                # Небольшая задержка чтобы не перегружать сервер
                await asyncio.sleep(0.5)

            logger.info(f"Parsed {len(matches)} matches with {len(result['odds'])} odds")

        except Exception as e:
            logger.error(f"Error in parse_all_live_odds: {e}")

        return result


async def main():
    """Test parser"""
    async with FonbetParser() as parser:
        data = await parser.parse_all_live_odds()
        print(f"Found {len(data['matches'])} matches")
        print(f"Found {len(data['odds'])} odds")


if __name__ == "__main__":
    asyncio.run(main())
