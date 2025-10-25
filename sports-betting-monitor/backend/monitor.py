"""
Monitoring logic for detecting betting opportunities
"""
from datetime import datetime
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from models import Match, Odd, Bet, Opportunity
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BettingMonitor:
    """Monitor for detecting betting opportunities"""

    def __init__(self, db: Session):
        self.db = db
        self.min_initial_odd = float(os.getenv("MIN_INITIAL_ODD", "2.5"))
        self.min_hedge_odd = float(os.getenv("MIN_HEDGE_ODD", "2.0"))

    def save_matches(self, matches_data: List[Dict]) -> List[Match]:
        """Save or update matches in database"""
        saved_matches = []

        for match_data in matches_data:
            # Проверяем существует ли матч
            match = self.db.query(Match).filter(
                Match.external_id == match_data["external_id"]
            ).first()

            if match:
                # Обновляем существующий
                for key, value in match_data.items():
                    setattr(match, key, value)
                match.updated_at = datetime.utcnow()
            else:
                # Создаем новый
                match = Match(**match_data)
                self.db.add(match)

            saved_matches.append(match)

        self.db.commit()
        return saved_matches

    def save_odds(self, odds_data: List[Dict]) -> List[Odd]:
        """Save odds to database"""
        saved_odds = []

        for odd_data in odds_data:
            # Получаем match_id из external_id
            match = self.db.query(Match).filter(
                Match.external_id == odd_data["match_external_id"]
            ).first()

            if match:
                odd_data["match_id"] = match.id

            odd = Odd(**odd_data)
            self.db.add(odd)
            saved_odds.append(odd)

        self.db.commit()
        return saved_odds

    def find_initial_opportunities(self) -> List[Opportunity]:
        """
        Находит возможности для начальных ставок (коэфф >= 2.5)
        """
        opportunities = []

        # Получаем все live матчи
        live_matches = self.db.query(Match).filter(
            Match.status == "live"
        ).all()

        for match in live_matches:
            # Получаем последние коэффициенты для этого матча
            latest_odds = self.db.query(Odd).filter(
                Odd.match_id == match.id
            ).order_by(Odd.timestamp.desc()).limit(20).all()

            # Группируем по market_type и market_value
            odds_by_market = {}
            for odd in latest_odds:
                key = f"{odd.market_type}_{odd.market_value}"
                if key not in odds_by_market or odd.timestamp > odds_by_market[key].timestamp:
                    odds_by_market[key] = odd

            # Ищем тоталы с высоким коэффициентом
            for key, odd in odds_by_market.items():
                if odd.odd_value >= self.min_initial_odd:
                    # Проверяем нет ли уже ставки на этот рынок
                    existing_bet = self.db.query(Bet).filter(
                        Bet.match_id == match.id,
                        Bet.market_type == odd.market_type,
                        Bet.market_value == odd.market_value,
                        Bet.status == "pending"
                    ).first()

                    if not existing_bet:
                        # Проверяем нет ли уже такой возможности
                        existing_opp = self.db.query(Opportunity).filter(
                            Opportunity.match_external_id == match.external_id,
                            Opportunity.market_type == odd.market_type,
                            Opportunity.market_value == odd.market_value,
                            Opportunity.opportunity_type == "initial_bet",
                            Opportunity.is_active == True
                        ).first()

                        if not existing_opp:
                            opp = Opportunity(
                                match_id=match.id,
                                match_external_id=match.external_id,
                                opportunity_type="initial_bet",
                                market_type=odd.market_type,
                                market_value=odd.market_value,
                                current_odd=odd.odd_value,
                                is_active=True
                            )
                            self.db.add(opp)
                            opportunities.append(opp)

        if opportunities:
            self.db.commit()
            logger.info(f"Found {len(opportunities)} initial opportunities")

        return opportunities

    def find_hedge_opportunities(self) -> List[Opportunity]:
        """
        Находит возможности для хеджирования существующих ставок
        """
        opportunities = []

        # Получаем все активные начальные ставки
        active_bets = self.db.query(Bet).filter(
            Bet.bet_type == "initial",
            Bet.status == "pending"
        ).all()

        for bet in active_bets:
            # Определяем противоположный рынок
            opposite_market = self._get_opposite_market(bet.market_type)

            if not opposite_market:
                continue

            # Получаем последний коэффициент для противоположного рынка
            latest_odd = self.db.query(Odd).filter(
                Odd.match_id == bet.match_id,
                Odd.market_type == opposite_market,
                Odd.market_value == bet.market_value
            ).order_by(Odd.timestamp.desc()).first()

            if latest_odd and latest_odd.odd_value >= self.min_hedge_odd:
                # Проверяем нет ли уже хедж ставки
                existing_hedge = self.db.query(Bet).filter(
                    Bet.match_id == bet.match_id,
                    Bet.bet_type == "hedge",
                    Bet.market_type == opposite_market,
                    Bet.market_value == bet.market_value,
                    Bet.status == "pending"
                ).first()

                if not existing_hedge:
                    # Рассчитываем оптимальную сумму хеджа и потенциальную прибыль
                    hedge_stake, profit = self._calculate_hedge(
                        bet.stake, bet.odd_value, latest_odd.odd_value
                    )

                    # Проверяем нет ли уже такой возможности
                    existing_opp = self.db.query(Opportunity).filter(
                        Opportunity.initial_bet_id == bet.id,
                        Opportunity.opportunity_type == "hedge_opportunity",
                        Opportunity.is_active == True
                    ).first()

                    if existing_opp:
                        # Обновляем существующую
                        existing_opp.current_odd = latest_odd.odd_value
                        existing_opp.suggested_stake = hedge_stake
                        existing_opp.profit_potential = profit
                        existing_opp.updated_at = datetime.utcnow()
                    else:
                        # Создаем новую
                        opp = Opportunity(
                            match_id=bet.match_id,
                            match_external_id=bet.match_external_id,
                            initial_bet_id=bet.id,
                            opportunity_type="hedge_opportunity",
                            market_type=opposite_market,
                            market_value=bet.market_value,
                            current_odd=latest_odd.odd_value,
                            suggested_stake=hedge_stake,
                            profit_potential=profit,
                            is_active=True
                        )
                        self.db.add(opp)
                        opportunities.append(opp)

        if opportunities:
            self.db.commit()
            logger.info(f"Found {len(opportunities)} hedge opportunities")

        return opportunities

    def _get_opposite_market(self, market_type: str) -> Optional[str]:
        """Определяет противоположный рынок"""
        opposites = {
            "total_over": "total_under",
            "total_under": "total_over",
            "home_win": "away_win",
            "away_win": "home_win",
        }
        return opposites.get(market_type)

    def _calculate_hedge(self, initial_stake: float, initial_odd: float,
                        hedge_odd: float) -> tuple[float, float]:
        """
        Рассчитывает оптимальную сумму хеджа и гарантированную прибыль

        Returns:
            (hedge_stake, guaranteed_profit)
        """
        # Потенциальный выигрыш с начальной ставки
        initial_win = initial_stake * initial_odd

        # Оптимальная ставка на хедж чтобы гарантировать прибыль
        hedge_stake = initial_win / hedge_odd

        # Гарантированная прибыль в обоих случаях
        profit = initial_win - initial_stake - hedge_stake

        return round(hedge_stake, 2), round(profit, 2)

    def cleanup_old_opportunities(self):
        """Деактивирует возможности для завершенных матчей"""
        finished_matches = self.db.query(Match).filter(
            Match.status == "finished"
        ).all()

        for match in finished_matches:
            self.db.query(Opportunity).filter(
                Opportunity.match_id == match.id,
                Opportunity.is_active == True
            ).update({"is_active": False})

        self.db.commit()
