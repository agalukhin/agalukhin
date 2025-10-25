"""
Main entry point for the betting monitor backend
Runs both the API server and the scheduler
"""
import asyncio
import uvicorn
from threading import Thread
import logging
import os
from dotenv import load_dotenv

from models import init_db
from scheduler import BettingScheduler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_api_server():
    """Run the FastAPI server"""
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))

    logger.info(f"Starting API server on {host}:{port}")
    uvicorn.run(
        "api:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )


async def run_scheduler():
    """Run the betting monitor scheduler"""
    scheduler = BettingScheduler()
    scheduler.start()

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping scheduler...")
        scheduler.stop()


def main():
    """Main entry point"""
    logger.info("=" * 60)
    logger.info("Sports Betting Monitor - Starting up")
    logger.info("=" * 60)

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Start API server in a separate thread
    api_thread = Thread(target=run_api_server, daemon=True)
    api_thread.start()
    logger.info("API server thread started")

    # Run scheduler in main thread
    try:
        asyncio.run(run_scheduler())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        logger.info("=" * 60)


if __name__ == "__main__":
    main()
