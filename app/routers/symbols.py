from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Symbol
from app.schemas import SymbolIn, SymbolOut
from app.security import require_api_key

router = APIRouter(prefix="/symbols", tags=["symbols"])


def get_symbol_or_404(db: Session, ticker: str) -> Symbol:
    sym = db.scalar(select(Symbol).where(Symbol.ticker == ticker.upper()))
    if not sym:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Symbol {ticker} not found")
    return sym


@router.get("", response_model=list[SymbolOut])
def list_symbols(asset_class: str | None = None, db: Session = Depends(get_db)):
    q = select(Symbol).order_by(Symbol.ticker)
    if asset_class:
        q = q.where(Symbol.asset_class == asset_class)
    return db.scalars(q).all()


@router.get("/{ticker}", response_model=SymbolOut)
def get_symbol(ticker: str, db: Session = Depends(get_db)):
    return get_symbol_or_404(db, ticker)


@router.post(
    "", response_model=SymbolOut, status_code=201, dependencies=[Depends(require_api_key)]
)
def create_symbol(body: SymbolIn, db: Session = Depends(get_db)):
    if db.scalar(select(Symbol).where(Symbol.ticker == body.ticker)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Symbol {body.ticker} already exists")
    sym = Symbol(**body.model_dump())
    db.add(sym)
    db.commit()
    return sym
