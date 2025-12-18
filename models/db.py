from sqlalchemy import create_engine, Column, String, Float, Integer, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Provided NeonDB connection
DATABASE_URL = "postgresql://neondb_owner:npg_CX0IcQSUKG3W@ep-summer-credit-ahgv05u3-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TradeRecord(Base):
    __tablename__ = "trades"
    
    id = Column(String, primary_key=True, index=True) # UUID
    strategy_id = Column(String, index=True)
    symbol = Column(String)
    side = Column(String)
    qty = Column(Float)
    price = Column(Float)
    pnl = Column(Float, default=0.0)
    role = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

class StrategyConfig(Base):
    __tablename__ = "strategies"
    
    id = Column(String, primary_key=True)
    type = Column(String) # grid, arb, etc
    config_json = Column(String) # JSON string
    active = Column(Boolean, default=False)

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(String, primary_key=True) # UUID
    strategy_id = Column(String, index=True)
    symbol = Column(String)
    side = Column(String)
    limit_price = Column(Float, nullable=True)
    status = Column(String) # OPEN, FILLED, CANCELLED
    created_at = Column(DateTime, default=datetime.utcnow)

class Fill(Base):
    __tablename__ = "fills"
    
    id = Column(String, primary_key=True) # UUID
    order_id = Column(String, index=True)
    price = Column(Float)
    qty = Column(Float)
    fee = Column(Float)
    slippage = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)

class EquitySnapshot(Base):
    __tablename__ = "equity_snapshots"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_id = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    equity = Column(Float)
    unrealized_pnl = Column(Float)

def init_db():
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables created successfully.")
    except Exception as e:
        print(f"Database setup failed: {e}")
