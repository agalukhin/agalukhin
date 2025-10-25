"""
FastAPI REST API for betting monitor
"""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
import logging

from models import get_db, init_db, Match, Odd, Bet, Opportunity
from monitor import BettingMonitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Sports Betting Monitor API")

# CORS middleware для frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В production указать конкретный домен
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models для API
class BetCreate(BaseModel):
    match_external_id: str
    bet_type: str  # initial или hedge
    market_type: str
    market_value: float
    odd_value: float
    stake: float
    notes: Optional[str] = None


class BetUpdate(BaseModel):
    status: Optional[str] = None
    settled_at: Optional[datetime] = None
    notes: Optional[str] = None


class MatchResponse(BaseModel):
    id: int
    external_id: str
    sport: str
    league: str
    home_team: str
    away_team: str
    start_time: datetime
    status: str

    class Config:
        from_attributes = True


class OddResponse(BaseModel):
    id: int
    match_external_id: str
    market_type: str
    market_value: float
    odd_value: float
    timestamp: datetime

    class Config:
        from_attributes = True


class BetResponse(BaseModel):
    id: int
    match_external_id: str
    bet_type: str
    market_type: str
    market_value: float
    odd_value: float
    stake: float
    potential_win: float
    status: str
    placed_at: datetime
    settled_at: Optional[datetime] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class OpportunityResponse(BaseModel):
    id: int
    match_external_id: str
    opportunity_type: str
    market_type: str
    market_value: float
    current_odd: float
    suggested_stake: Optional[float] = None
    profit_potential: Optional[float] = None
    initial_bet_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()
    logger.info("Database initialized")


# API Endpoints

@app.get("/")
async def root():
    return {"message": "Sports Betting Monitor API", "version": "1.0"}


@app.get("/api/matches", response_model=List[MatchResponse])
async def get_matches(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список матчей"""
    query = db.query(Match)

    if status:
        query = query.filter(Match.status == status)

    matches = query.order_by(Match.start_time.desc()).all()
    return matches


@app.get("/api/matches/{match_id}", response_model=MatchResponse)
async def get_match(match_id: int, db: Session = Depends(get_db)):
    """Получить информацию о конкретном матче"""
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return match


@app.get("/api/odds", response_model=List[OddResponse])
async def get_odds(
    match_external_id: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Получить коэффициенты"""
    query = db.query(Odd)

    if match_external_id:
        query = query.filter(Odd.match_external_id == match_external_id)

    odds = query.order_by(Odd.timestamp.desc()).limit(limit).all()
    return odds


@app.get("/api/bets", response_model=List[BetResponse])
async def get_bets(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить список ставок"""
    query = db.query(Bet)

    if status:
        query = query.filter(Bet.status == status)

    bets = query.order_by(Bet.placed_at.desc()).all()
    return bets


@app.post("/api/bets", response_model=BetResponse)
async def create_bet(bet_data: BetCreate, db: Session = Depends(get_db)):
    """Создать новую ставку"""
    # Находим матч
    match = db.query(Match).filter(
        Match.external_id == bet_data.match_external_id
    ).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    # Рассчитываем потенциальный выигрыш
    potential_win = bet_data.stake * bet_data.odd_value

    # Создаем ставку
    bet = Bet(
        match_id=match.id,
        match_external_id=bet_data.match_external_id,
        bet_type=bet_data.bet_type,
        market_type=bet_data.market_type,
        market_value=bet_data.market_value,
        odd_value=bet_data.odd_value,
        stake=bet_data.stake,
        potential_win=potential_win,
        status="pending",
        notes=bet_data.notes
    )

    db.add(bet)
    db.commit()
    db.refresh(bet)

    logger.info(f"Created bet: {bet.id} for match {match.external_id}")

    # Деактивируем соответствующую возможность если это была hedge ставка
    if bet_data.bet_type == "hedge":
        db.query(Opportunity).filter(
            Opportunity.match_external_id == bet_data.match_external_id,
            Opportunity.market_type == bet_data.market_type,
            Opportunity.market_value == bet_data.market_value,
            Opportunity.opportunity_type == "hedge_opportunity",
            Opportunity.is_active == True
        ).update({"is_active": False})
        db.commit()

    return bet


@app.patch("/api/bets/{bet_id}", response_model=BetResponse)
async def update_bet(
    bet_id: int,
    bet_update: BetUpdate,
    db: Session = Depends(get_db)
):
    """Обновить ставку"""
    bet = db.query(Bet).filter(Bet.id == bet_id).first()

    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")

    # Обновляем поля
    if bet_update.status:
        bet.status = bet_update.status
    if bet_update.settled_at:
        bet.settled_at = bet_update.settled_at
    if bet_update.notes:
        bet.notes = bet_update.notes

    db.commit()
    db.refresh(bet)

    return bet


@app.get("/api/opportunities", response_model=List[OpportunityResponse])
async def get_opportunities(
    opportunity_type: Optional[str] = None,
    is_active: bool = True,
    db: Session = Depends(get_db)
):
    """Получить список возможностей"""
    query = db.query(Opportunity)

    if opportunity_type:
        query = query.filter(Opportunity.opportunity_type == opportunity_type)

    query = query.filter(Opportunity.is_active == is_active)

    opportunities = query.order_by(Opportunity.created_at.desc()).all()
    return opportunities


@app.get("/api/opportunities/{opportunity_id}", response_model=OpportunityResponse)
async def get_opportunity(opportunity_id: int, db: Session = Depends(get_db)):
    """Получить конкретную возможность"""
    opportunity = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()

    if not opportunity:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    return opportunity


@app.post("/api/opportunities/scan")
async def scan_opportunities(db: Session = Depends(get_db)):
    """
    Запустить сканирование возможностей вручную
    (обычно это делается автоматически по расписанию)
    """
    monitor = BettingMonitor(db)

    initial_opps = monitor.find_initial_opportunities()
    hedge_opps = monitor.find_hedge_opportunities()
    monitor.cleanup_old_opportunities()

    return {
        "initial_opportunities": len(initial_opps),
        "hedge_opportunities": len(hedge_opps),
        "message": "Scan completed"
    }


@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Получить общую статистику"""
    total_bets = db.query(Bet).count()
    pending_bets = db.query(Bet).filter(Bet.status == "pending").count()
    won_bets = db.query(Bet).filter(Bet.status == "won").count()
    lost_bets = db.query(Bet).filter(Bet.status == "lost").count()

    total_opportunities = db.query(Opportunity).filter(
        Opportunity.is_active == True
    ).count()

    live_matches = db.query(Match).filter(Match.status == "live").count()

    return {
        "total_bets": total_bets,
        "pending_bets": pending_bets,
        "won_bets": won_bets,
        "lost_bets": lost_bets,
        "active_opportunities": total_opportunities,
        "live_matches": live_matches
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
