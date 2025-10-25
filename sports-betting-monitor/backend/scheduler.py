"""
Scheduler for periodic parsing and monitoring
"""
import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
import os
from dotenv import load_dotenv

from parser import FonbetParser
from monitor import BettingMonitor
from models import SessionLocal

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BettingScheduler:
    """Scheduler for automated betting monitoring"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.parse_interval = int(os.getenv("PARSE_INTERVAL_SECONDS", "30"))
        self.is_running = False

    async def parse_and_monitor(self):
        """Main task: parse odds and find opportunities"""
        logger.info("Starting parse and monitor cycle...")

        try:
            # Создаем сессию БД
            db = SessionLocal()

            # Парсим данные
            async with FonbetParser() as parser:
                data = await parser.parse_all_live_odds()

            # Сохраняем в БД и ищем возможности
            monitor = BettingMonitor(db)

            # Сохраняем матчи
            if data["matches"]:
                monitor.save_matches(data["matches"])
                logger.info(f"Saved {len(data['matches'])} matches")

            # Сохраняем коэффициенты
            if data["odds"]:
                monitor.save_odds(data["odds"])
                logger.info(f"Saved {len(data['odds'])} odds")

            # Ищем возможности для начальных ставок
            initial_opps = monitor.find_initial_opportunities()
            if initial_opps:
                logger.info(f"🎯 Found {len(initial_opps)} initial betting opportunities!")

            # Ищем возможности для хеджирования
            hedge_opps = monitor.find_hedge_opportunities()
            if hedge_opps:
                logger.info(f"💰 Found {len(hedge_opps)} hedge opportunities!")
                for opp in hedge_opps:
                    logger.info(
                        f"  - Match {opp.match_external_id}: "
                        f"{opp.market_type} @ {opp.current_odd} "
                        f"(stake: {opp.suggested_stake}, profit: {opp.profit_potential})"
                    )

            # Очищаем старые возможности
            monitor.cleanup_old_opportunities()

            db.close()

            logger.info("Parse and monitor cycle completed successfully")

        except Exception as e:
            logger.error(f"Error in parse_and_monitor: {e}", exc_info=True)

    def start(self):
        """Start the scheduler"""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return

        logger.info(f"Starting scheduler with {self.parse_interval}s interval")

        # Добавляем задачу парсинга
        self.scheduler.add_job(
            self.parse_and_monitor,
            trigger=IntervalTrigger(seconds=self.parse_interval),
            id="parse_and_monitor",
            name="Parse odds and monitor opportunities",
            replace_existing=True
        )

        self.scheduler.start()
        self.is_running = True

        logger.info("Scheduler started successfully")

    def stop(self):
        """Stop the scheduler"""
        if not self.is_running:
            return

        logger.info("Stopping scheduler...")
        self.scheduler.shutdown()
        self.is_running = False
        logger.info("Scheduler stopped")


async def main():
    """Run scheduler standalone"""
    from models import init_db

    # Инициализируем БД
    init_db()
    logger.info("Database initialized")

    # Создаем и запускаем scheduler
    scheduler = BettingScheduler()
    scheduler.start()

    try:
        # Держим программу запущенной
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
        scheduler.stop()


if __name__ == "__main__":
    asyncio.run(main())
