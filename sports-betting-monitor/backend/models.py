"""
Database models for betting monitor
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./betting_monitor.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Match(Base):
    """Match model"""
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, unique=True, index=True)  # ID from fon.bet
    sport = Column(String)
    league = Column(String)
    home_team = Column(String)
    away_team = Column(String)
    start_time = Column(DateTime)
    status = Column(String)  # live, scheduled, finished
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Odd(Base):
    """Odds for specific markets"""
    __tablename__ = "odds"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, index=True)
    match_external_id = Column(String, index=True)
    market_type = Column(String)  # total_over, total_under, etc.
    market_value = Column(Float)  # например, 2.5 для тотала
    odd_value = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)


class Bet(Base):
    """User's placed bets"""
    __tablename__ = "bets"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, index=True)
    match_external_id = Column(String, index=True)
    bet_type = Column(String)  # initial, hedge
    market_type = Column(String)  # total_over, total_under
    market_value = Column(Float)
    odd_value = Column(Float)
    stake = Column(Float)  # сумма ставки
    potential_win = Column(Float)  # потенциальный выигрыш
    status = Column(String)  # pending, won, lost, cancelled
    placed_at = Column(DateTime, default=datetime.utcnow)
    settled_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)


class Opportunity(Base):
    """Identified betting opportunities"""
    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, index=True)
    match_external_id = Column(String, index=True)
    initial_bet_id = Column(Integer, nullable=True)  # связанная начальная ставка
    opportunity_type = Column(String)  # initial_bet, hedge_opportunity
    market_type = Column(String)
    market_value = Column(Float)
    current_odd = Column(Float)
    suggested_stake = Column(Float, nullable=True)
    profit_potential = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
